# Disposable architecture probes

These builds retain the accepted identity to permit comparison with recorded
bytes. C and D change Y in the mock. **Never install, package or connect any
probe to a service.** Use private scratch space. Nothing here updates a golden
profile. [Interpretation and limits](../../docs/q-m8d3-architecture.md).

For the historical commands below, use a separate checkout at
`3459d7faa5b40845dd6081f779c09dcc0d51d2da` with its original QHANDLER.XEX.
Use Bash, Python 3.12, py65 1.2.0, cc65 Ubuntu 2.19-1, CC65_HOME
and the [baseline environment](../q-baseline/README.md). W points to the
private M8d-2 evidence tree from 00071, with the original licensed assets
and raw captures. Keep its sibling m8d/extended-a. Recreate missing raw
inputs with the matched historical versions before running the offline tests.

```sh
W=$(realpath ../fujinet-firmware/build/m8d2)
scratch=$(mktemp -d)
bash tests/q-baseline/stage.sh "$scratch/a" "$W/../m8/assets"
python3 qhandler/build.py "$scratch/link"
cmp "$scratch/link/QHANDLER.XEX" qhandler/QHANDLER.XEX
bash tests/q-m8d3/run.sh "$scratch/check" "$W"
```

The runner first checks existing historical and accepted captures. It generates
private source, resident.lst and binaries under check/measure/VARIANT/link
(source one level above link). It reproduces [measurements](results.md).
The 6502 source transformation is specific to this listing. Do not use it
as a general optimizer. Branch groups use measured offsets and plain leaf
bodies exclude jumps, labels, stack instructions and calls. Review any
production translation manually. To measure assembly alone run size.py
with a new directory argument, then faults.py with that same directory.

Replay replaces the loopback module before import. A synthetic refusal supplies
the installer tests. Successful reads use saved replies. Writes and DCB
parameters must match before the next reply is available. No server, database,
real timing, worker concurrency or physical serial link participates. Ignore
mock wall times. Use only generated steps, cycles, stack and traffic counts.

Run the historical sketch generator and replay from the pinned M8d-3 tree
(3459d7faa5b40845dd6081f779c09dcc0d51d2da). Its listing and 1.18.0 captures
are version-specific. Live M8d-4 recovery exposed a missing cancel fall-through
in the historical compact and fast sketches. The production check below
compares two real links including the K2 retry path and all error byte values.

```sh
python3 tests/q-m8d3/faults.py "$M8D2_LINK" "$M8D4_LINK"
```
