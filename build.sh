#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p bin
export XDG_CACHE_HOME="${XDG_CACHE_HOME:-$PWD/.cache}"
exec "${RATTLE_HOME:-$HOME/.rattle}/bin/rattle-run" --proved --release --build-only --name ratwc -o bin/ratwc .
