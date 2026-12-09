"""Linux fresh-process benchmark including Python startup plus input and output."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time

import baseline
import cases

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def timed(program, indir, outdir, expected):
    outpath = outdir/'timed.out'
    if outpath.exists():
        outpath.unlink()
    t0 = time.perf_counter_ns()
    child = subprocess.Popen([sys.executable, '-B', str(program), str(indir), str(outdir)],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
    _, status, usage = os.wait4(child.pid, 0)
    elapsed = (time.perf_counter_ns() - t0)/1e6
    child.returncode = os.waitstatus_to_exitcode(status)
    if child.returncode != 0 or outpath.read_bytes() != expected:
        raise RuntimeError(f'{program.name} failed or produced a wrong answer')
    return [round((usage.ru_utime+usage.ru_stime)*1000,3),round(elapsed,3)]


def run(examples=None, rounds=7):
    datasets = []
    if examples:
        e = Path(examples)
        for k in ('ex1-brief','p1-practice','p2-chains'):
            datasets.append((k,(e/'input'/(k+'.in')).read_bytes(),
                             (e/'reference'/(k+'.out')).read_bytes()))
    for k, batch, flags in cases.large_cases():
        datasets.append((k,cases.encode(batch),
                         b''.join(b'SAT\n' if x else b'UNSAT\n' for x in flags)))
    mixed = cases.encode(cases.threshold())
    datasets.append(('threshold',mixed,baseline.solve(mixed)))
    result = dict(python=platform.python_version(), os=platform.system(),
                  machine=platform.machine(), rounds=rounds,
                  method='Fresh Python child; one untimed warm-up per entry/case then balanced interleaving; CPU=user+system from wait4; wall includes interpreter startup and file I/O; no null-control subtraction.',
                  timings_units='[CPU ms, wall ms]', cases={})
    with tempfile.TemporaryDirectory() as tmp:
        indir = Path(tmp)/'input'; outdir = Path(tmp)/'output'
        indir.mkdir(); outdir.mkdir()
        for seq,(k,data,wanted) in enumerate(datasets):
            (indir/'timed.in').write_bytes(data)
            timing = {'candidate':[],'baseline':[]}
            named = [('candidate', ROOT/'main.py'),('baseline',HERE/'baseline.py')]
            for _,prog in named:
                timed(prog,indir,outdir,wanted)
            for r in range(rounds):
                order = named if (r+seq)%2==0 else named[::-1]
                for name,prog in order:
                    timing[name].append(timed(prog,indir,outdir,wanted))
            summary={}
            for name, values in timing.items():
                cpu,wall=zip(*values)
                summary[name]={'cpu_median_ms':round(statistics.median(cpu),3),
                               'wall_median_ms':round(statistics.median(wall),3),
                               'wall_max_ms':max(wall)}
            speed=round(summary['baseline']['cpu_median_ms']/summary['candidate']['cpu_median_ms'],2)
            result['cases'][k]=dict(instances=len(wanted.splitlines()),
                                    input_sha256=hashlib.sha256(data).hexdigest(),
                                    output_sha256=hashlib.sha256(wanted).hexdigest(),
                                    summary=summary,baseline_over_candidate_cpu=speed,samples=timing)
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('examples',nargs='?',help='official unpacked examples directory')
    parser.add_argument('--rounds',type=int,default=7)
    opts=parser.parse_args()
    if opts.rounds < 1:
        parser.error('at least one round is required')
    print(json.dumps(run(opts.examples,opts.rounds),indent=2))
