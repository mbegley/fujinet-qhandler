#!/usr/bin/env bash
# Build only in a fresh private scratch tree. No packaged images.
set -euo pipefail
cd "$(dirname "$0")/../.."
work=$(realpath -m "$1")
mkdir "$work"
mkdir -p "$work/c/src" "$work/prototypes"
git archive 22cd631c55d32e08d85b59715e8fe40368f68d0f qhandler tests/q-cio-m1/install_bounds.py |
    tar -x -C "$work/c/src"
src="$work/c/src/qhandler"
python3 "$src/build.py" "$work/c/link"
cmp "$src/QHANDLER.XEX" "$work/c/link/QHANDLER.XEX"
for trial in profile selector combined; do
    target="$work/prototypes/$trial"
    mkdir "$target"
    cp "$src"/{build.py,resident.s,loader.s} "$target/"
    for change in profile selector; do
        if [[ $trial == "$change" || $trial == combined ]]; then
            patch -d "$target" -p1 --fuzz=0 <"tests/q-m8d/$change.patch"
        fi
    done
    python3 "$target/build.py" "$target/link"
done
python3 tests/q-m8d/check.py "$work/prototypes"
python3 tests/q-m8d/selector_probe.py "$work/prototypes"
