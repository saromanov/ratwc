"""Balanced -l measurements. Optional RATWC_BEFORE points at an older binary."""
import csv
import os
from pathlib import Path
import resource
import statistics
import subprocess
import sys
import time

root = Path(__file__).resolve().parent
path = Path(sys.argv[1]).resolve()
tools = {'ratwc': str(root/'bin/ratwc'), 'gnu': os.getenv('GNU_WC','gnuwc'),
         'uutils': os.getenv('RUST_WC','wc')}
if os.getenv('RATWC_BEFORE'):
    tools['before'] = os.environ['RATWC_BEFORE']
env = dict(os.environ, LC_ALL='C', POSIXLY_CORRECT='1')
for key, marker in [('gnu','GNU coreutils'), ('uutils','uutils')]:
    version = subprocess.check_output([tools[key],'--version'],text=True).splitlines()[0]
    print(version)
    if marker not in version:
        sys.exit('Set GNU_WC and RUST_WC to the respective binaries')
names = list(tools)
size = path.stat().st_size
expected = None
results = {k: [] for k in names}
with open(sys.argv[2], 'x', newline='') as f:
    writer = csv.writer(f)
    writer.writerow(['round','tool','bytes','lines','seconds','cpu_seconds'])
    for r in range(len(names)):
        for name in names[r:]+names[:r]:
            before = resource.getrusage(resource.RUSAGE_CHILDREN)
            start = time.perf_counter()
            output = subprocess.check_output([tools[name],'-l',str(path)],env=env)
            elapsed = time.perf_counter()-start
            after = resource.getrusage(resource.RUSAGE_CHILDREN)
            cpu = after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime
            count = int(output.split()[0])
            if expected is None:
                expected = count
            if count != expected or path.stat().st_size != size:
                sys.exit(f'Inconsistent input or result: {name} {count}')
            results[name].append(elapsed)
            writer.writerow([r+1,name,size,count,round(elapsed,6),round(cpu,6)])
            f.flush()
            print(r+1,name,count,round(elapsed,3),flush=True)
for name, times in results.items():
    print(name, 'median seconds', statistics.median(times))
