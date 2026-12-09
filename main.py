"""Decide batches of two-literal CNF formulas; external interface: paired files."""
import os
import sys
from itertools import islice

# A chain has at most 2 * 2000 signed literals (within the contest bounds).
sys.setrecursionlimit(max(sys.getrecursionlimit(), 10000))


def consistent(n, m, pairs):
    """Bounded implication propagation, with Tarjan as a linear-time fallback."""
    if m == 1:
        next(pairs)  # consume the sole (nonempty) clause; it is satisfiable
        return True
    # Signed list indexing: +v and -v occupy distinct slots in 2*n+1 entries.
    if 2 * m < n:
        # When few variables occur, allocate adjacency lists only on first use.
        # Empty tuples support every read-only use of an empty list below.
        g = [()] * (2 * n + 1)
        for a, b in pairs:
            j = -a
            edges = g[j]
            if edges:
                edges.append(b)
            else:
                g[j] = [b]
            j = -b
            edges = g[j]
            if edges:
                edges.append(a)
            else:
                g[j] = [a]
    else:
        g = [[] for _ in range(2 * n + 1)]
        for a, b in pairs:
            g[-a].append(b)
            g[-b].append(a)

    truth = [0] * len(g)

    def closure(root):
        queue = [root]
        truth[root] = 1
        truth[-root] = -1
        for v in queue:
            for w in g[v]:
                s = truth[w]
                if s == -1:
                    # Charge every attempted variable and all its adjacency;
                    # this upper-bounds the work even on unfinished scans.
                    cost = len(queue)
                    for z in queue:
                        truth[z] = 0
                        truth[-z] = 0
                        cost += len(g[z])
                    return cost
                if s == 0:
                    truth[w] = 1
                    truth[-w] = -1
                    queue.append(w)
        return 0

    remaining = 2 * len(g)
    # A pure variable can take its only occurring polarity without conflict.
    for i in range(1, n + 1):
        if not truth[i] and g[i] and g[-i]:
            v = i if len(g[i]) <= len(g[-i]) else -i
            cost = closure(v)
            if cost:
                remaining -= cost
                if remaining < 0:
                    break
                if closure(-v):
                    return False
    else:
        return True
    return _scc_consistent(n, g)


def _scc_consistent(n, g):
    """Tarjan's algorithm; its live-stack indices can be reused after a pop."""
    state = [0] * len(g)
    path = []
    finished = 3 * n + 2  # finished+v always exceeds every live index

    def visit(v, recur):
        start = low = len(path) + 1
        path.append(v)
        state[v] = start
        for w in g[v]:
            val = state[w]
            if not val:
                val = recur(w, recur)
                if val < 0:
                    return -1
            if val < low:
                low = val
        if low == start:
            # Exactly the suffix from v is one SCC. Assign a unique completed
            # marker and test for a literal and its negation in the same suffix.
            marker = finished + v
            while True:
                w = path.pop()
                if state[-w] == marker:
                    return -1
                state[w] = marker
                if w == v:
                    break
            return marker
        return low

    for i in range(1, n + 1):
        # Without both polarities occurring, a literal has no incoming or
        # outgoing edges, so neither polarity can lie on a contradictory cycle.
        if g[i] and g[-i]:
            if not state[i] and visit(i, visit) < 0:
                return False
            if not state[-i] and visit(-i, visit) < 0:
                return False
    return True


def solve(data):
    numbers = map(int, data.split())
    count = next(numbers)
    pairs = zip(numbers, numbers)
    out = []
    for _ in range(count):
        n, m = next(pairs)
        out.append(b'SAT\n' if consistent(n, m, islice(pairs, m)) else b'UNSAT\n')
    return b''.join(out)


def run_case(input_dir='/input', output_dir='/output'):
    name = next(name for name in os.listdir(input_dir) if name.endswith('.in'))
    with open(os.path.join(input_dir, name), 'rb') as src:
        answer = solve(src.read())
    with open(os.path.join(output_dir, name[:-3] + '.out'), 'wb') as dst:
        dst.write(answer)


if __name__ == '__main__':
    # No arguments on the grader. Two optional directories let the same
    # file protocol run without root, Docker, or writes to the filesystem root.
    run_case(*sys.argv[1:])
