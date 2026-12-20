"""Differential checks with independent byte and UTF-8 oracles."""
import os
from pathlib import Path
import random
import subprocess
import tempfile

exe = str(Path(__file__).resolve().parent / 'bin/ratwc')
gnu = os.getenv('GNU_WC', 'gnuwc')
rust = os.getenv('RUST_WC', 'wc')
env = dict(os.environ, LC_ALL='C', POSIXLY_CORRECT='1')
rng = random.Random(187)
cases = [b'', b'\n', b'no LF', b'a\0b\t\r\n\v\f c', bytes(range(256)),
         'Привет мир!\n🙂'.encode(), b'\xffa\xc2', b'\xe1\x80x\n']
for n in [63,64,65,127,128,129,262143,262144,262145]:
    cases.extend([b'x'*n+b'y z\n', b' '*n+b'x\ny', b'a'*n+'🙂'.encode(), rng.randbytes(n)])
cases.extend(rng.randbytes(rng.randrange(4096)) for _ in range(32))

def run(tool, args, data=b''):
    return subprocess.check_output([tool,*args], input=data, env=env, timeout=10).split()

for i, data in enumerate(cases):
    expected = [str(n).encode() for n in (data.count(b'\n'), len(data.split()), len(data))]
    actual = run(exe, [], data)
    assert actual == expected, (i,actual,expected)
    assert run(exe, ['-l'], data) == expected[:1], i
    for tool in (gnu,rust):
        got = run(tool, ['-lwc'], data)
        assert got == expected, (tool,i,got,expected)
    chars = str(len(data.decode('utf8','ignore'))).encode()
    assert run(exe,['--all'],data) == expected[:2]+[chars,expected[2]], i
with tempfile.TemporaryDirectory() as d:
    paths = [str(Path(d)/name) for name in ['a','b']]
    for p, data in zip(paths,[b'x'*262143+'🙂'.encode(), b'y\n']):
        Path(p).write_bytes(data)
    for flag in ['-c','-w','-l','-lwc','--bytes','--lines','--words']:
        assert run(exe,[flag,*paths]) == run(gnu,[flag,*paths]), flag
    assert run(exe,['-m',paths[0]])[0] == b'262144'
    for arg in [d, d+'/missing','--unknown']:
        assert subprocess.run([exe,arg],capture_output=True).returncode != 0
    # Sparse fixtures straddle the parallel threshold, read boundaries and
    # the three cuts between workers. A line may span several ranges.
    big = Path(d) / 'boundaries'
    for size in [(1 << 25)-1, 1 << 25, (1 << 25)+259]:
        cuts = [size//4*k for k in (1,2,3)] + [64,256,1 << 20]
        offsets = {0, size-1} | {k+j for k in cuts for j in (-1,0,1)}
        with big.open('wb') as f:
            f.truncate(size)
            for offset in sorted(offsets):
                f.seek(offset)
                f.write(b'\n')
        for flag in ['-l','-lc']:
            got = run(exe, [flag,str(big)])
            assert int(got[0]) == len(offsets), (size, got)
            assert got == run(gnu, [flag,str(big)]) == run(rust, [flag,str(big)])
    with big.open('wb') as f:
        f.truncate(1 << 25)
    assert run(exe, ['-l',str(big)])[0] == b'0'
assert run(exe,['-'],b'a') == [b'0',b'1',b'1',b'-']
print(f'{len(cases)} stdin cases passed, plus file, total and error checks')
