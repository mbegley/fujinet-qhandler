#!/usr/bin/env bash
# Recreate M8a without modifying the current checkout or the private assets.
set -euo pipefail
cd "$(dirname "$0")/../.."
out=$(realpath -m "$1")
assets=$(realpath "$2")
mkdir "$out"
rev() { python3 -c 'import json,sys; print(json.load(open("tests/q-baseline/manifest.json"))[sys.argv[1]])' "$1"; }
mkdir "$out/src"
git archive "$(rev accepted_revision)" | tar -x -C "$out/src"
git archive "$(rev pre_amber_revision)" examples/atari/{console.c,console_test.py,console.md} \
    examples/xex/{console.xex,README.md} docs/sql-manager.md | tar -x -C "$out/src"
cp tests/q-baseline/manifest.json "$out/src/tests/q-baseline/"
cp -r "$assets" "$out/assets"
cd "$out/src"
python3 - <<'PY'
from pathlib import Path
log = Path('docs/development-log.md')
before, marker, _ = log.read_bytes().partition('\n## 2026-12-28 — SQL Manager amber palette'.encode())
assert marker
log.write_bytes(before)
PY
sh examples/atari/build-console.sh "$out/console"
cmp "$out/console/console.xex" examples/xex/console.xex
cp "$out/console/console.lbl" "$out/assets/"
python3 qhandler/build.py "$out/link"
cmp "$out/link/QHANDLER.XEX" qhandler/QHANDLER.XEX
python3 qhandler/package.py "$out/assets/dos.atr" "$out/link/q.atr"
python3 tests/q-cio-m1/release_disk.py "$out/assets/dos.atr" "$out/link/release.atr"
python3 tests/q-cio-m1/release_disk.py "$out/assets/dos.atr" "$out/link/block.atr" --native
python3 tests/q-baseline/verify.py "$out/assets" "$out/link"
