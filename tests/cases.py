"""Deterministic data, known SAT/UNSAT constructions and truth-table oracle."""
import random


def encode(batch):
    lines = [str(len(batch))]
    for n, clauses in batch:
        lines.append(f'{n} {len(clauses)}')
        lines.extend(f'{a} {b}' for a, b in clauses)
    return ('\n'.join(lines) + '\n').encode()


def truth(n, clauses):
    # Independently enumerate assignments; no implication graph is constructed.
    for mask in range(1 << n):
        if all(bool(mask & (1 << (abs(a)-1))) == (a > 0) or
               bool(mask & (1 << (abs(b)-1))) == (b > 0) for a, b in clauses):
            return True
    return False


def exhaustive():
    out = []
    for n in (1, 2):
        vals = [v for i in range(1, n + 1) for v in (i, -i)]
        types = [(v, w) for j, v in enumerate(vals) for w in vals[j:]]
        for mask in range(1, 1 << len(types)):
            out.append((n, [c for i, c in enumerate(types) if (mask >> i) & 1]))
    return out


def small_random():
    rng = random.Random(331100)
    out = []
    for j in range(3072):
        n = rng.randint(1, 8)
        vals = list(range(1, n + 1)) + list(range(-n, 0))
        cs = [(rng.choice(vals), rng.choice(vals)) for _ in range(rng.randint(1, 3*n+3))]
        if j % 5 == 0:
            cs.extend([(cs[0][1], cs[0][0]), (n, -n)])
        out.append((n, cs))
    return out


def literal(v, rng):
    return v if rng.getrandbits(1) else -v


def shuffle_clauses(cs, rng):
    cs = [(b, a) if rng.getrandbits(1) else (a, b) for a, b in cs]
    rng.shuffle(cs)
    return cs


def signed_chain(n, impossible, rng):
    vs = list(range(1, n+1))
    rng.shuffle(vs)
    vs = [literal(v, rng) for v in vs]
    cs = [(vs[0], vs[0])] + [(-a, b) for a, b in zip(vs, vs[1:])]
    if impossible:
        cs.append((-vs[-1], -vs[-1]))
    return n, shuffle_clauses(cs, rng)


def one_or_two_ways(n, both, rng):
    # Internal variables on the forward/reverse paths are disjoint. One path
    # forces -x; with both paths that forced value contradicts the other path.
    vs = list(range(1, n + 1)); rng.shuffle(vs)
    vs = [literal(v, rng) for v in vs]
    k = n // 2
    paths = [[vs[0]] + vs[1:k] + [-vs[0]]]
    if both:
        paths.append([-vs[0]] + vs[k:] + [vs[0]])
    cs = [(-a, b) for path in paths for a, b in zip(path, path[1:])]
    return n, shuffle_clauses(cs, rng)


def planted(n, m, impossible, rng):
    # In SAT cases the chosen signs define an explicit satisfying assignment;
    # in UNSAT cases force two directions on disjoint chains, then pad.
    assignment = [0] + [literal(v, rng) for v in range(1, n+1)]
    if impossible:
        k = min(n, max(2, m//4))
        vs = rng.sample(range(1, n+1), k)
        vs = [literal(v, rng) for v in vs]
        mid = max(1, k // 2)
        p = [[vs[0]] + vs[1:mid] + [-vs[0]], [-vs[0]] + vs[mid:] + [vs[0]]]
        cs = [(-a, b) for seq in p for a,b in zip(seq, seq[1:])]
    else:
        cs = []
    while len(cs) < m:
        a,b = assignment[rng.randint(1,n)], assignment[rng.randint(1,n)]
        flip = rng.randrange(3)
        cs.append((a if flip != 1 else -a, b if flip != 2 else -b))
    return n, shuffle_clauses(cs, rng)


def large_cases():
    rng = random.Random(0x51F71)
    def alternating(name, count, make):
        flags = [i % 2 == 0 for i in range(count)]
        return name, [make(i, not flag) for i, flag in enumerate(flags)], flags
    result = [
        alternating('max_48k', 4, lambda i,bad: planted(2000,12000,bad,rng)),
        alternating('sparse_64',64, lambda i,bad: planted(1250,180,bad,rng)),
        alternating('batch_48k',64, lambda i,bad: planted(500,750,bad,rng)),
        alternating('deep_chains',10, lambda i,bad: signed_chain(2000,bad,rng)),
        alternating('one_two_way',20, lambda i,bad: one_or_two_ways(1600,bad,rng)),
    ]
    # A single SCC spanning all 2*N literals.
    ring = list(range(1,2001)) + list(range(-1,-2001,-1))
    cs = [(-v,w) for v,w in zip(ring,ring[1:] + ring[:1])]
    result.append(('endpoints_and_scc', [
        (2000, [(2000,-2000)]),
        (2000, [(2000,2000),(-2000,-2000)]),
        (2000, [(-1999,2000),(1999,-2000)] * 6000),
        (2000, cs),
        (2000, [(v,-v) for v in range(1,2001)]),
        (1,[(-1,-1)]),
        (1,[(1,1),(1,-1),(-1,-1)]),
        (2,[(1,2),(1,-2),(-1,2),(-1,-2)]),
    ],[True,False,True,False,True,True,False,False]))

    # Many false starts share one long implication chain; the solver's bounded
    # propagation must fall back to SCC rather than revisiting it quadratically.
    pivot_count, chain_count = 50, 400
    start = pivot_count + 1
    end = start + chain_count - 1
    common = [(-v,v+1) for v in range(start,end)] + [(-end,-start)]
    pivots = [(-p,start) for p in range(1,pivot_count+1)]
    pads = [(p,end+p) for p in range(1,pivot_count+1)]
    probe = common+pivots+pads
    limit = end+pivot_count+1
    result.append(('bounded_fallback', [
        (limit,probe), (limit,probe+[(limit,limit),(-limit,-limit)])],
        [True,False]))
    return result


def threshold():
    rng = random.Random(0xF00D)
    out = []
    for i in range(64):
        n = rng.randint(300,560); m = rng.randint(n,7*n//5)
        cs = [(literal(rng.randint(1,n),rng),literal(rng.randint(1,n),rng))
              for j in range(m)]
        out.append((n,cs))
    return out
