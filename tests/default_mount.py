"""Optional Debian/Linux integration check of the no-argument /input -> /output ABI."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent


def check(examples):
    base = Path(examples)
    for f in sorted((base/'input').glob('*.in')):
        expected = (base/'reference'/(f.stem+'.out')).read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            i, o = d/'in', d/'out'
            i.mkdir(); o.mkdir()
            shutil.copyfile(f, i/f.name)
            for attempt in range(2):
                out = o/(f.stem+'.out')
                if out.exists():
                    out.unlink()
                job = subprocess.run([
                    'bwrap','--die-with-parent','--clearenv',
                    '--ro-bind','/usr','/usr','--symlink','usr/lib','/lib',
                    '--symlink','usr/lib64','/lib64','--dir','/app',
                    '--ro-bind',str(ROOT/'main.py'),'/app/main.py',
                    '--ro-bind',str(i),'/input','--bind',str(o),'/output',
                    '--chdir','/app','--','/usr/bin/python3.13','-B','/app/main.py'
                ], stdin=subprocess.DEVNULL, capture_output=True,timeout=10,check=True)
                assert not job.stdout and not job.stderr
                assert list(o.iterdir()) == [out]
                assert out.read_bytes() == expected
            print(f'{f.name}: no CLI arguments; real mounted /input and /output; both output files exact.')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python3.13 tests/default_mount.py <kit>/examples')
    check(sys.argv[1])
