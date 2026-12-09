"""Use Python 3.13. Optional argument: unpacked official kit/examples directory."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import main
import baseline
import cases


def answers(flags):
    return b''.join(b'SAT\n' if x else b'UNSAT\n' for x in flags)


def check_in_memory(samples, flags):
    count = 0
    for i in range(0,len(samples),64):
        data = cases.encode(samples[i:i+64])
        wanted = answers(flags[i:i+64])
        assert main.solve(data) == wanted
        assert baseline.solve(data) == wanted
        for (n, cs), flag in zip(samples[i:i+64], flags[i:i+64]):
            graph = [[] for _ in range(2*n+1)]
            for a,b in cs:
                graph[-a].append(b)
                graph[-b].append(a)
            assert main._scc_consistent(n, graph) == flag
        count += len(samples[i:i+64])
    return count


def through_entry(key, data, expected):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        indir, outdir = root/'in', root/'out'
        indir.mkdir(); outdir.mkdir()
        (indir/(key+'.in')).write_bytes(data)
        target = outdir/(key+'.out')
        for _ in range(2):
            if target.exists():
                target.unlink()
            p = subprocess.run([sys.executable, '-B', str(ROOT/'main.py'), str(indir), str(outdir)],
                               stdin=subprocess.DEVNULL, capture_output=True, check=True, timeout=10)
            assert not p.stdout and not p.stderr
            assert list(outdir.iterdir()) == [target]
            assert target.read_bytes() == expected
        return hashlib.sha256(expected).hexdigest()


def check(official=None):
    total = 0
    for name, samples in [('exhaustive',cases.exhaustive()),('random',cases.small_random())]:
        flags = [cases.truth(n, cs) for n,cs in samples]
        total += check_in_memory(samples,flags)
        print(f'{name}: {len(samples)} formulas, {sum(flags)} SAT, truth table + independent Kosaraju + direct fallback')
    for name, batch, flags in cases.large_cases():
        data = cases.encode(batch)
        wanted = answers(flags)
        assert baseline.solve(data) == wanted
        through_entry(name, data, wanted)
        if name == 'bounded_fallback':
            from unittest.mock import patch
            with patch.object(main, '_scc_consistent', wraps=main._scc_consistent) as calls:
                assert main.solve(data) == wanted
                assert calls.call_count == len(batch)
        print(f'{name}: {len(batch)} formulas, {sum(len(cs) for n,cs in batch)} clauses, {sum(flags)} SAT; two identical file runs')
        total += len(batch)
    # Uniform random near-threshold formulas have no planted answer: only the
    # separate two-pass oracle supplies labels. This exercises both SAT and UNSAT.
    batch = cases.threshold()
    flags = [baseline.decide(n, cs) for n, cs in batch]
    assert any(flags) and not all(flags)
    through_entry('threshold', cases.encode(batch), answers(flags))
    print(f'threshold: {len(batch)} random formulas, {sum(flags)} SAT; independent oracle, two file runs')
    total += len(batch)
    if official:
        source = Path(official)
        names = ['ex1-brief', 'p1-practice','p2-chains']
        for name in names:
            data=(source/'input'/(name+'.in')).read_bytes()
            wanted=(source/'reference'/(name+'.out')).read_bytes()
            assert baseline.solve(data) == wanted
            fingerprint=through_entry(name,data,wanted)
            total+=len(wanted.splitlines())
            print(f'{name}: {len(wanted.splitlines())} official answers; two exact file runs; answer sha256={fingerprint}')
    print(f'PASS: {total} independently checked formulas.')


if __name__ == '__main__':
    check(*sys.argv[1:])
