"""Interleaved wall-clock measurements. Pass a regular text file."""
import csv
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time

root = Path(__file__).resolve().parent
tools = [str(root / 'bin/ratwc'), os.getenv('GNU_WC', 'gnuwc'), os.getenv('RUST_WC', 'wc')]
env = dict(os.environ, LC_ALL='C', POSIXLY_CORRECT='1')
path = Path(sys.argv[1]).resolve()
for tool, marker in zip(tools[1:], ['GNU coreutils', 'uutils']):
    version = subprocess.check_output([tool, '--version'], text=True).splitlines()[0]
    print(version, flush=True)
    if marker not in version:
        sys.exit('Set GNU_WC and RUST_WC to the respective binaries')
with (root / 'timings.csv').open('w', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['mode','round','ratwc_ms','gnu_ms','rust_ms'])
    for mode in ['-l','-c','-w','-lwc']:
        samples = [[], [], []]
        expected = None
        for r in range(-1, 9):
            for j in range(3):
                i = (j+r) % 3
                start = time.perf_counter_ns()
                out = subprocess.check_output([tools[i], mode, str(path)], env=env)
                elapsed = (time.perf_counter_ns()-start)/1e6
                if expected is None:
                    expected = out.split()
                if out.split() != expected:
                    sys.exit(f'{tools[i]} {mode}: {out!r} != {expected!r}')
                if r >= 0:
                    samples[i].append(elapsed)
            if r >= 0:
                writer.writerow([mode, r+1, *(s[-1] for s in samples)])
                f.flush()
        print(mode, *(round(statistics.median(s),3) for s in samples), flush=True)
