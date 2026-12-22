"""Linux: one nonempty SOCK_SEQPACKET record per requested stdin read."""
from pathlib import Path
import random
import socket
import subprocess
import sys

root = Path(sys.argv[1])
rng = random.Random(113)

def run(name, chunks):
    rx, tx = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with rx, tx:
        for chunk in chunks:
            assert 0 < len(chunk) <= 1024
            assert tx.send(chunk) == len(chunk)
        tx.shutdown(socket.SHUT_WR)
        out = subprocess.check_output([root / (name + '.exe'), '--all'], stdin=rx, timeout=5)
    return tuple(map(int, out.split()))

def partitions(data):
    for mask in range(1 << (len(data)-1)):
        cuts = [0] + [i for i in range(1,len(data)) if mask & (1 << (i-1))] + [len(data)]
        yield [data[a:b] for a,b in zip(cuts,cuts[1:])]

def cases():
    yield []
    for data in [b'ab', 'é'.encode(), 'a🙂 b\n'.encode(), b'a\t\r\n\v\f b', b'\xf0\x9f\x99', b'\xe1\x80x\xc2\xa2', b'\xffa\x00b', b'\xed\xa0\x80\n']:
        yield from partitions(data)
    for n in [63,64,65,127,128,129,255,256,257]:
        for data in [b'x'*n+b'y z\n', b'a'*(n-1)+'🙂'.encode()+b'\n']:
            yield [data]
            for i in range(1,len(data)):
                yield [data[:i], data[i:]]
    for _ in range(100):
        data = rng.randbytes(rng.randint(70,1024))
        yield [data]
        cuts = [0] + sorted(rng.sample(range(1,len(data)), 12)) + [len(data)]
        yield [data[a:b] for a,b in zip(cuts,cuts[1:])]

for name in ['original','words','utf8']:
    failures = singles = 0
    inputs = set()
    for count,chunks in enumerate(cases(),1):
        data = b''.join(chunks)
        inputs.add(data)
        expected = (data.count(b'\n'), len(data.split()), len(data.decode('utf8','ignore')), len(data))
        actual = run(name,chunks)
        if actual != expected:
            if not failures:
                print(name, chunks, expected, actual, flush=True)
            failures += 1
            singles += len(chunks) <= 1
    print(name, len(inputs), count, failures, singles, flush=True)
    assert not singles and (failures == 0) == (name == 'original')
    rng.seed(113)
