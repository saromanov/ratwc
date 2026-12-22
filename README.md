# ratwc

[![Rattle](https://img.shields.io/badge/Rattle-SIMD-673AB7)](https://github.com/anthropics/rattle)
[![Rattlebell downloads](https://rattlebell.com/packages/ratwc/downloads.svg)](https://rattlebell.com/packages/ratwc)
[![AnTT](https://img.shields.io/badge/AnTT-mask%20proved-087F65)](proofs/Lib.antt)
![Platform](https://img.shields.io/badge/Linux-x86__64-34495E)
[![License](https://img.shields.io/badge/license-Apache%202.0-2563EB)](LICENSE)

Count lines, words, UTF-8 characters and bytes in a stream or a file.
Written in [Rattle](https://github.com/anthropics/rattle), with a 64-lane SIMD comparison
[proved in AnTT](proofs/Lib.antt).

```console
$ printf 'one two\nthree' | ./bin/ratwc
1 3 13
$ printf 'café\n' | ./bin/ratwc --all
1 1 5 6
```

[Quick start](#quick-start) · [Rattlebell](#install-with-rattlebell) · [Usage](#usage) · [Benchmarks](benchmarks/README.md) · [Proof](#what-is-proved) · [Tests](#tests)

## Quick start

Use Linux x86-64 with the Rattle toolchain and its prebuilt standard library.
The tested toolchain provides `bin/rattle-run` and is based on
[upstream revision 3237c149](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56).
Set `RATTLE_HOME` if it is installed outside `~/.rattle`.

```sh
git clone https://github.com/saromanov/ratwc.git
cd ratwc
./build.sh
./bin/ratwc -lw src/main.rt src/kernel.rt
```

The [build script](build.sh) runs `rattle-run --proved --release`.
It requires a successful verdict to produce a new executable.

## Install with Rattlebell

With the [bell CLI](https://rattlebell.com/docs/install-the-cli) installed,
run this from a Rattlebell project that has a `rattlebell.json` manifest:

```sh
bell add ratwc
```

This adds the [ratwc source package](https://rattlebell.com/packages/ratwc)
to your project. To build the standalone CLI, follow the [quick start](#quick-start).
By default, bell waits 72 hours after a release before installing it.

## Usage

```text
ratwc [-lwmc] [--] [FILE ...]
```

| Flag | Count |
| --- | --- |
| `-l`, `--lines` | LF bytes. A final unterminated line adds no LF. |
| `-w`, `--words` | Runs separated by ASCII whitespace (bytes 9–13 and 32). |
| `-m`, `--chars` | Unicode scalar values in UTF-8. Invalid bytes are skipped. |
| `-c`, `--bytes` | Bytes, including line endings. |
| `--all` | Lines, words, characters and bytes, in that order. |

By default, ratwc prints lines, words and bytes. Use `-` or omit paths for
stdin. Multiple paths add a total. Use `--` before filenames beginning with
a dash. Fields are separated by a single space.

**Compatibility.** This is a subset of `wc` with fixed whitespace and UTF-8
rules. It omits locale switching, `-L` and `--files0-from`. Byte-only mode
uses positive regular-file sizes. Pipe virtual files with synthetic sizes
through stdin. Counts must fit in `u64`.

## Performance

Median wall time for `-l` on an Intel Core i7-9750H. All three tools counted
**337,845,355** line feeds in the full subtitle corpus.

| Input | ratwc | GNU wc 9.7 | Rust uutils 0.13.0 |
| --- | ---: | ---: | ---: |
| 9.97 GB file | **7.30 s** | 10.31 s | 16.64 s |
| 256 MiB in tmpfs | **16.92 ms** | 35.24 ms | 36.23 ms |

ratwc used four workers. Disk timings varied widely (7.03–17.97 s for
ratwc). It won two of three full-file rounds and all four tmpfs rounds.

### All modes on 256 MiB in memory

A separate run on the same tmpfs sample measured each mode nine times
after one warmup. Times are medians in milliseconds.

| Mode | ratwc | GNU wc 9.7 | Rust uutils 0.13.0 |
| --- | ---: | ---: | ---: |
| Lines `-l` | **14.56** | 34.27 | 32.28 |
| Words `-w` | **40.62** | 796.32 | 835.23 |
| Lines, words and bytes `-lwc` | **45.70** | 839.08 | 1,204.93 |
| Bytes `-c` | **0.47** | 1.03 | 2.24 |

Only `-l` used four ratwc workers in this comparison. Word counts used
POSIX C-locale rules. Byte-only timings mostly reflect startup and metadata
access. All three tools returned the same counts.

[Methodology, raw data and commands](benchmarks/README.md)

## How it works

- [Line counting](src/lines.rt) accumulates four independent 64-byte
  masks per iteration. For `-l` and `-lc` on regular files of at least
  32 MiB, three scoped threads and the caller read disjoint ranges using
  1 MiB positional reads. Each LF belongs to exactly one range, even when
  a line spans all four. Keep input files stable during counting.
- [Word counting](src/main.rt) uses a bit for each non-whitespace byte.
  Given mask `T`, the expression `T & ~((T << 1) | carry)` marks word
  starts. The high bit of the preceding block supplies the carry.
- Streaming reads use a 256 KiB buffer. Incomplete UTF-8 sequences carry
  over to the next read. On a positional read failure or early EOF, the
  line counter retries sequentially from the original file descriptor.

## What is proved?

Given at least 64 bytes, [matching](src/kernel.rt) terminates without
panicking. For every lane from 0 to 63, the corresponding output bit is
set exactly when the input byte equals the requested byte.

[Contract](src/kernel.rt) → [Mathematical specification](specs/Lib.antt) → [AnTT proof](proofs/Lib.antt)

The proof adapts Rattle's 16-lane example to 64 lanes. See [NOTICE](NOTICE).
The release build received a verdict without extra axiom flags. The executable
matched the verdict byte for byte.

The functional proof covers the comparison mask. The parallel reduction,
word transitions, UTF-8 handling and I/O are tested separately. The verdict
does not establish end-to-end equivalence with GNU wc or panic freedom for
the entire CLI.

## Tests

Use Python 3 and both reference executables. The defaults are `gnuwc`
and `wc` respectively. Override them to match your installation.

```sh
export GNU_WC=gnuwc RUST_WC=wc
python3 test.py
```

The [test suite](test.py) covers 76 stdin inputs, multiple files, totals,
malformed UTF-8, errors and LF positions around worker boundaries.

## License

[Apache License 2.0](LICENSE) · [Third-party attribution](NOTICE)
