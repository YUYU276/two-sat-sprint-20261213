"""Independent iterative Kosaraju implementation for cross-checks/benchmarks."""
import os
import sys


def decide(n, clauses):
    def pos(k):
        return 2 * (abs(k) - 1) + (k < 0)

    count = 2 * n
    succ = [[] for _ in range(count)]
    pred = [[] for _ in range(count)]
    for a, b in clauses:
        a, b = pos(a), pos(b)
        succ[a ^ 1].append(b)
        pred[b].append(a ^ 1)
        succ[b ^ 1].append(a)
        pred[a].append(b ^ 1)

    seen = bytearray(count)
    order = []
    for v in range(count):
        if seen[v]:
            continue
        # A negative stack word is a post-visit action (bitwise complement).
        stack = [v]
        while stack:
            u = stack.pop()
            if u < 0:
                order.append(~u)
            elif not seen[u]:
                seen[u] = 1
                stack.append(~u)
                stack.extend(succ[u])

    label = [-1] * count
    for root in reversed(order):
        if label[root] >= 0:
            continue
        label[root] = root
        stack = [root]
        while stack:
            v = stack.pop()
            for w in pred[v]:
                if label[w] < 0:
                    label[w] = root
                    stack.append(w)
    return all(label[v] != label[v ^ 1] for v in range(0, count, 2))


def solve(data):
    tokens = iter(map(int, data.split()))
    t = next(tokens)
    answers = []
    for _ in range(t):
        n, m = next(tokens), next(tokens)
        clauses = [(next(tokens), next(tokens)) for _ in range(m)]
        answers.append(b'SAT\n' if decide(n, clauses) else b'UNSAT\n')
    return b''.join(answers)


if __name__ == '__main__':
    i, o = sys.argv[1:] if len(sys.argv) == 3 else ('/input', '/output')
    name = next(n for n in os.listdir(i) if n.endswith('.in'))
    with open(os.path.join(i, name), 'rb') as src:
        data = src.read()
    with open(os.path.join(o, name[:-3] + '.out'), 'wb') as dst:
        dst.write(solve(data))
