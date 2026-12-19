#!/bin/sh
# All generated files stay in the chosen output directory.
set -eu
src=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
out=${1:?Usage: build-console.sh OUTPUT_DIRECTORY}
mkdir -p "$out"
cd "$out"
for file in console client editor; do
    cc65 -t atari -O -o "$file.s" "$src/$file.c"
    ca65 -t atari "$file.s" -o "$file.o"
done
ca65 -t atari "$src/os.s" -o os.o
ld65 -C atari-xex.cfg -m console.map -Ln console.lbl console.o client.o editor.o os.o atari.lib -o console.xex
