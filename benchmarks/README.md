# ratwc benchmarks

[Back to ratwc](../README.md) · [Line-count runner](../bench_lines.py) · [Multi-mode runner](../bench.py)

## Run locally

From the repository root, build ratwc and choose the two reference binaries.
Check the version banners for GNU coreutils and Rust uutils respectively.
The example below uses the README as a smoke test. For meaningful timings,
replace it with a large local text file.

```sh
./build.sh
export GNU_WC=gnuwc RUST_WC=wc
"$GNU_WC" --version
"$RUST_WC" --version
python3 bench_lines.py README.md lines-local.csv
python3 bench.py README.md
```

The first command with Python runs three rotating rounds of `-l` and
requires a new CSV filename. If you have an older build, set
`RATWC_BEFORE` to its path for a fourth participant and round. The second
runner writes `timings.csv` in the project root and replaces it on reruns.
Both compare output counts and use `LC_ALL=C POSIXLY_CORRECT=1`.

## Recheck with uutils 0.13.0

Linux x86-64 on the same Intel Core i7-9750H, normal scheduling.
The [official 0.13.0 release](https://github.com/uutils/coreutils/releases/tag/0.13.0)
was tested via a symlink named `wc` pointing to the GNU/Linux multicall
binary. The archive `coreutils-0.13.0-x86_64-unknown-linux-gnu.tar.gz`
matched the release SHA-256
`0970b93a3a5ef6a6eba13ab04b4015308bb32da01c7fa2d000f340eed2d7b394`.
The previous reference was the system uutils 0.10.0 package.

### Line counts

Median elapsed times from rotating runs of `bench_lines.py`. All tools
returned 337,845,355 LF on the full file and 9,189,091 LF on its prefix.

| Input | Rounds | ratwc | GNU 9.7 | uutils 0.13.0 | uutils 0.10.0 |
| --- | ---: | ---: | ---: | ---: | ---: |
| [9,968,530,111 bytes](lines-full-013.csv) | 3 | 7.30 s | 10.31 s | 16.64 s | — |
| [256 MiB tmpfs](lines-tmpfs-013.csv) | 4 | 16.92 ms | 35.24 ms | 36.23 ms | 37.68 ms |

For the tmpfs comparison only, `RATWC_BEFORE=/usr/bin/wc` supplied
uutils 0.10.0 as the fourth participant (CSV label `before`). The newer
binary took about 4% less time. This small sample compares different
builds as well as versions. The full file exceeded available cache and
timings varied widely. Compare tools within a run, not across dates.

### Multiple modes on the same 256 MiB tmpfs sample

Separate [bench.py run](modes-tmpfs-013.csv), one warmup and nine timed
rounds, median milliseconds. The sample was fully resident according to
fincore before and after the two suites. Every output matched.

| Mode | ratwc | GNU 9.7 | uutils 0.13.0 |
| --- | ---: | ---: | ---: |
| -l | 14.564 | 34.266 | 32.281 |
| -c | 0.468 | 1.030 | 2.244 |
| -w | 40.624 | 796.316 | 835.225 |
| -lwc | 45.704 | 839.083 | 1204.929 |

Only the line-only mode here uses four ratwc workers. Byte-only mode
mostly measures startup and file metadata. Word comparisons use POSIX
C-locale semantics. These measurements compare executables on one workload.

## Historical parallel line counting results with uutils 0.10.0

Intel Core i7-9750H, Linux x86-64, GNU 9.7 and uutils 0.10.0. Four
rotating rounds per dataset with normal CPU scheduling. No cache flush.
Every invocation returned 337,845,355 LF on the 9,968,530,111-byte
subtitle file and 9,189,091 LF on its first 256 MiB.

| Tool | Full file median (s) | Range (s) | 256 MiB tmpfs median (ms) |
|---|---:|---:|---:|
| ratwc, 4 workers | 13.204 | 7.151–18.801 | 14.84 |
| ratwc, original | 15.284 | 14.601–34.429 | 41.18 |
| GNU wc | 16.720 | 10.414–19.425 | 38.56 |
| Rust uutils wc | 15.449 | 14.861–29.849 | 38.41 |

The full file exceeded available cache. The optimized binary won two of
four rounds against both references, with wide timing variation and more
aggregate CPU time than GNU. The tmpfs file was fully resident according
to fincore before and after the test. These are elapsed times for different
threading strategies. They do not measure SIMD or compiler speed in isolation.

Raw data: [full](lines-full.csv), [tmpfs](lines-tmpfs.csv) and
[256 MiB on disk](lines-warm.csv). The disk sample was only partially
resident after repeated reads. The subtitle corpus is not distributed here.

## Original single-thread benchmark before the line-count optimization

Intel Core i7-9750H, Linux x86-64, CPU 2, warm page cache. First 256 MiB of
the local English subtitle corpus used by ratgrep. SHA-256 of the sample:
`b6dc5e5b14d6c1d32a5634ea7598b465b6282f18dcc3acd5bb9f94c45e91d205`.
Counts: 9,189,091 LF, 50,911,418 words, 268,435,456 bytes.

Median elapsed milliseconds including startup, one warmup and nine timed
runs per tool and mode, rotating order, LC_ALL=C and POSIXLY_CORRECT=1.
Each run checks the output fields. [Raw measurements](timings.csv).

| Mode | ratwc | GNU 9.7 | Rust uutils 0.10.0 |
|---|---:|---:|---:|
| -l | 35.296 | 30.547 | 33.025 |
| -w | 43.679 | 995.144 | 1311.021 |
| -lwc | 46.404 | 913.496 | 1493.706 |
| -c | 0.495 | 1.151 | 2.995 |

Byte-only timings mostly measure startup and file metadata. GNU without
POSIXLY_CORRECT counted 360 additional words on this input. The comparison
is between these executables on one workload, not between compilers.
