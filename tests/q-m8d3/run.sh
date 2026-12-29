#!/usr/bin/env bash
# No transport, service launch or packaging. Use a fresh private directory.
set -euo pipefail
cd "$(dirname "$0")/../.."
out=$(realpath -m "$1")
raw=$(realpath "$2")
mkdir "$out"
export PYTHONDONTWRITEBYTECODE=1
b=tests/q-baseline
python3 "$b/compare.py" "$raw/a/core" "$raw/c" --check "$b/core.json" > "$out/history.json"
python3 "$b/profile.py" "$raw/a/core" "$raw/coreA" --check "$b/profile1.json" > "$out/current.json"
python3 "$b/profile.py" "$raw/../m8d/extended-a" "$raw/windowsA" --windows --check "$b/profile1-windows.json" > "$out/windows.json"
p=tests/q-m8d3
dest="$out/measure"
python3 "$p/size.py" "$dest" > "$dest.log"
python3 "$p/faults.py" "$dest"
for name in base A C D same fast; do
    cases=(paths windows)
    pages=27
    case "$name" in
        same|fast) cases=(); pages=26 ;;
        D) pages=26 ;;
    esac
    target="$dest/$name"
    python3 "$p/replay.py" "$target" "$raw" "${cases[@]}" | tee "$target/replay"
    python3 tests/q-cio-m1/install_bounds.py "$target/link/QHANDLER.XEX" "$raw/coreA/paths/wire.jsonl" "$pages" > "$target/bounds"
done
python3 "$p/report.py" "$dest" > "$out/results.md"
cmp "$out/results.md" "$p/results.md"
