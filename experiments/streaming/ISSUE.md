# How can I prove that arbitrary short reads preserve streaming results in Rattle? Two ratwc mutations passed --proved

Counting `ab` should give one word whether stdin returns `ab` or `a` followed by `b`. I tried deliberately breaking this property in [ratwc](https://github.com/saromanov/ratwc/tree/e38616bb6e07f0558b284ea234416ac7c9c1b465). Both broken programs still passed `rattle-run --proved --release`, and both produced correct results on **every unsplit input** in the experiment.

This is expected given my current contracts. [kernel::matching](https://github.com/saromanov/ratwc/blob/e38616bb6e07f0558b284ea234416ac7c9c1b465/src/kernel.rt#L6) proves that each mask bit matches the corresponding byte. I have no functional contract relating successive calls to [scan and count](https://github.com/saromanov/ratwc/blob/e38616bb6e07f0558b284ea234416ac7c9c1b465/src/main.rt#L17-L85). What would be an idiomatic way to prove that missing property once for all read schedules?

### Experiment

Linux x86-64, stdin, `ratwc --all`. Each row is a separate build with the same specs and proofs. I changed one line at a time in `count`.

| Build | Proved build | Mismatches on 127 unsplit or empty inputs | Mismatches on 3,130 split schedules |
|---|---|---:|---:|
| Original | passed | 0 | 0 |
| Insert `c.inside = false;` immediately before `scan` | passed | 0 | 2,959 |
| Replace `carry = end - pos;` with `carry = 0;` | passed | 0 | 175 |

These are schedule counts, not independent samples or estimates of real-world failure rates. I tested every partition of eight short inputs (including malformed and truncated UTF-8), every two-way split of 18 inputs around 64, 128 and 256 bytes, and 100 seeded random inputs with 13 chunks each. The oracle counts LF, ASCII-whitespace-delimited words, UTF-8 scalars ignoring invalid bytes, and bytes on the concatenated input.

### Minimal reproduction

Check out the revision above, run `./build.sh` for each variant separately, and run this from the checkout after each build. Linux Unix-domain sequenced packets preserve record boundaries. I confirmed with strace that the split ASCII case reads one byte twice, then EOF.

```python
import socket, subprocess

def count(*parts):
    rx, tx = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with rx, tx:
        for part in parts:
            assert tx.send(part) == len(part)
        tx.shutdown(socket.SHUT_WR)
        return subprocess.check_output(["./bin/ratwc", "--all"], stdin=rx).split()

for data in [b"ab", "é".encode()]:
    print(count(data), count(data[:1], data[1:]))
```

- Word mutation: `61 62` gives 1 word, `61 | 62` gives 2.
- UTF-8 mutation: `C3 A9` gives 1 character, `C3 | A9` gives 0.

### Proposed proof boundary

Assume a finite stream, successful nonempty reads followed by EOF, and counters that fit in u64. Let the abstract state contain counters, the previous byte's word membership, and a pending UTF-8 suffix. I would like to prove, for reachable states and admissible lengths:

```text
step(step(s, a), b) ≈ step(s, a ++ b)
finish(fold(step, initial, chunks)) = reference(concat(chunks))
```

Here ≈ ignores unused buffer contents. The concatenation is logical and can exceed the physical buffer. EOF discards an incomplete suffix only once. The first law alone would also hold for a counter that always returns zero, hence the independent reference.

1. Is there a small AnTT example of proving a mutable scan refines a pure byte fold, then deriving partition independence by induction? I'd start with word counting alone.
2. How should I express the invariant that pending bytes have already contributed to byte and word counts but have not yet contributed to the UTF-8 scalar count?
3. Can the pure proof be connected to the existing generic `Read` loop without modeling a particular OS read schedule? Which assumptions about `Read` and UTF-8 decoding must remain explicit?

Related: #113 listed chunk boundaries as future work, #355 discusses verification coverage, and #369 reports a similar gap between individual transitions and stateful behavior.
