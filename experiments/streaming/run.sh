#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
export XDG_CACHE_HOME="$work/cache"
echo "Build directory: $work"
for variant in original words utf8; do
    mkdir "$work/$variant"
    cp -R ../../{src,proofs,specs} "$work/$variant/"
    main="$work/$variant/src/main.rt"
    case $variant in
        words) sed -i '/let end = carry + n;/a\                c.inside = false;' "$main" ;;
        utf8) sed -i 's/carry = end - pos;/carry = 0;/' "$main" ;;
    esac
    echo "$variant"
    "${RATTLE_HOME:-$HOME/.rattle}/bin/rattle-run" --proved --release --build-only --name ratwc -o "$work/$variant.exe" "$work/$variant"
done
python3 check.py "$work"
