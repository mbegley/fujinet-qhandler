#!/usr/bin/env bash
# Run from either checkout with a fresh output root and no live emulator attached.
set -euo pipefail
Q=$(cd "$(dirname "$0")/../.." && pwd)
F=$(cd "${F:-$Q/../fujinet-firmware}" && pwd)
W=$(mktemp -d)
export F Q W PYTHONDONTWRITEBYTECODE=1
echo "Validation results in $W"
cd "$F"
export PYTHONPATH="$F/tests:$Q/tests/q-cio-m1:${PYTHONPATH:-}"
for t in ON OFF default; do
    args=()
    if [[ $t != default ]]; then args+=("-DFN_ENABLE_DATABASE=$t"); fi
    cmake -S . -B "$W/$t" -G "Unix Makefiles" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug "${args[@]}"
    if [[ $t == default ]]; then
        grep -x 'FN_ENABLE_DATABASE:BOOL=OFF' "$W/default/CMakeCache.txt"
        continue
    fi
    cmake --build "$W/$t" --target dist --parallel "${JOBS:-4}"
    cmake --build "$W/$t" --parallel "${JOBS:-4}"
    for pass in A B; do
        ctest --test-dir "$W/$t" --output-on-failure | tee "$W/$t$pass.log"
    done
done
nm -C "$W/OFF/dist/fujinet" >"$W/off.symbols"
strings "$W/ON/dist/fujinet" >"$W/on.strings"
if grep -Ei 'sqlite3|DatabaseService|SqlStore' "$W/off.symbols" ||
   grep -E 'SQL_REBUILD_TEST_PACE|SQL_REBUILD_FAULT|FIXTURE_MODE' "$W/on.strings"; then exit 1; fi
size "$W"/{ON,OFF}/dist/fujinet
libs=("$W/ON/lib/database/libfuji_database.a" "$W/ON/lib/sqlite/libfuji_sqlite.a")
g++ -std=c++20 -Ilib/database -Ilib/sqlite tests/SqlConversionTests.cpp "${libs[@]}" -o "$W/conversion"
"$W/conversion"
g++ -std=c++20 -Ilib/database -Iinclude -Ilib/sqlite tests/SqlRecoveryTests.cpp "${libs[@]}" -Wl,--wrap={fsync,rename,renameat2,unlink,unlinkat,write,statx,sqlite3_exec} -o "$W/recovery"
"$W/recovery"
cd "$W"
for t in admin catalog schema advanced; do python3 -B "$F/tests/sql_$t.py" ON/dist; done
python3 -B "$Q/tests/q-cio-m1/sql_policy.py" ON/dist "$F"
python3 -B "$F/tests/sql_status.py" ON/dist OFF/dist --browser
SQL_SCREENSHOTS=1 python3 -B "$F/tests/sql_advanced_browser.py" ON/dist
python3 -B "$Q/qhandler/build.py" "$W/link"
cmp "$W/link/QDEV.COM" "$Q/qhandler/QDEV.COM"
if [[ -n ${ASSETS:-} ]]; then
    for pass in A B; do
        for tier in core rom devices; do
            python3 -B "$Q/tests/q-baseline/run.py" "$tier" "$ASSETS" "$W/ON/dist" "$W/$tier$pass" --handler "$Q/qhandler/QDEV.COM"
        done
    done
else
    echo 'ROM tiers skipped. Set ASSETS to the private ROM and label directory.'
fi
