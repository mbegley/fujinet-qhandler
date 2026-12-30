# M10b-2a · Native contention verification

2026-12-30 · [Directive](../chat_to_chat/00088-chatgpt.md) · [Accepted M10b-2 evidence](q-m10b-2-validation.md)

Firmware fuji-development 494e396e0360067cdecd1aeda1de76490dd20de8. Companion main 5404232c3bb88d77c88d6fffd9a325626a529ae0, following 657a884c2b2985fd3e0dc10b87e88491c49f3923. Both clean at entry. Verification only. No changes to firmware, administration page, native source, binaries, deadlines or profile. The accepted host binaries are reused. Resource delta from M10b-2 is zero by identity. Prior OFF, ESP compile and size results remain historical.

## What the driver does

In qhandler/resident.s request builds one T and increments the request sequence once. The common transfer loop saves the DCB, reloads it and calls $E459 up to twice. Success and BREAK stop the loop. SIOV can itself retry below that boundary. The py65 ROM CIO harness executes the installed loader, handler and CIOV but intercepts SIOV, so a refusal there consumes a complete handler attempt. The previous raw sql_policy.py concurrency helper permits 20 identical exchanges at 10 ms intervals. It cannot establish the handler's retry budget.

DatabaseService::run drains pending work and sets _changing while the worker mutates policy or the catalog. queryRead/queryWrite reject during that window, including unrelated channels. In sioDatabase.cpp and lib/bus/sio/sio.cpp, read refusal before ACK gives NAK. T/K already accepted their data phase and report ERROR on rejection. The ROM fixture maps those to 139/144 and simulates a lost successful reply as timeout 138. This is a transport model. It does not measure OS retry count.

QueryProtocol::receive accepts exact nonexpired replay of the last request without re-execution. A different request must pass busy, receipt, session, generation and sequence checks. A normal synchronous request polls U up to 100 times for a terminal result. BUSY is valid progress, distinct from a failed transfer. K matches the first 20 bytes and confirms a terminal request. K2 requests cancellation without resolving the result. Expired channels cannot replay. A lost confirmation or exhausted write can return an error with META 4,7 UNKNOWN even when the database changed. Inspect the outcome before close and reconcile independently. Never blindly repeat SQL under a new identity.

## Native ROM results

The private test uses temporary configs, user-only catalog roots, loopback sockets and copied web assets. It runs actual QDEV.COM through the ROM harness. It records each SIOV payload, status and monotonic time. The optional Linux test shim stops one worker fsync on the selected .ini.sql.intent or .ini.sql.new. The host releases the barrier after one or two real refusals. In the single case it waits for the worker outcome before returning the modeled failure to the driver. This deliberately controls ordering and cannot demonstrate natural latency. No delay or hook was compiled into firmware.

- Two full single-refusal passes. Eight blocked frames per pass included managed OPEN T during create, SELECT U during policy, fetch Y during settings, UPDATE K during rename, staged SAVE T during drop, BEGIN U during create, transaction UPDATE T during rename and COMMIT K during drop. Each recovered on the second identical SIOV call. D1 sector read and N1 TCP loopback succeeded with the settings barrier held.
- SQLite checks progressed 5 → 6 → 7 → 17, stayed at 17 during the transaction and reached 18 after COMMIT. The second increment lost its accepted T response. Two passes without the shim also discarded one successful U, Y, T and K response each. Each identical retry succeeded without duplicate effects. A same-target rename first returned conflict. Force discarded staged 77, moved the file with committed 18 intact, preserved a second channel's pending 123 and made the old channel's next T fail twice with CIO 144. That final intentional stale-handle failure is excluded from contention counts.
- Two passes each held create across both T, U or K attempts of an increment. T returned CIO 144 with stored 5. U returned 139 with stored 6. K returned 144 with stored 6. All six returned META 4,7 = 4. For U/K, same-target rename reported unresolved. The fixture did not submit another increment. The unchanged core recovery cases also exercised exhausted lost replies before and after acceptance, K2, CLOSE, page timeout and warm reset.
- The first poll loop finished before CIO. Replaced with ongoing polling until the handler finished. These runs use neither the barrier nor injected transport loss.
- Uninstrumented high-contention tests intentionally retain failing assertions. Three of three launch races refused both START T calls about 4 ms apart, returning CIO 144. Starting the worker traffic after OPEN instead refused both U calls on BEGIN in three of three trials, about 2.3–2.5 ms apart, returning CIO 139. The stopped database remained at 5 with integrity ok. The test did not reach the planned 25 increments. No success claim for that workload. These host timings are much shorter than typical Altirra exchanges. The controlled runs establish the recovery boundary.

## Earlier discrepancies

The preserved busyB/coreB/paths trace shows the very first START U carrying the request challenge and BUSY, followed by success with the new session token. The frozen comparator requires the pending and terminal prefixes to agree. It rejects the change even though START rotates the token and the CIO call succeeded. The cause of delayed worker delivery is unknown. No administration traffic was required. The original OPEN took 3719 steps, 12226 cycles and six SIOV calls totaling 30.481 ms. Ten standalone repetitions plus one full core run had immediate terminal START, 3421 steps, 11248 cycles, five calls totaling 15.848–19.119 ms. Each matched the original 70-event paths wire digest. The full core profile matched 3596 CIO, 4004 wire and 25 effects. No normalizer edits.

The original M10b-2 B and final A 800-basic logs show duplicate T headers of different sizes (37 and 38 bytes). The first occurrence in each recorded ACK, data ACK and COMPLETE in 47 ms. The repeats arrived 149.870 and 196.099 ms after their respective originals. Neither run submitted browser jobs. These observations do not show an admission failure. Command headers alone cannot prove payload equality, OS versus handler retry, host scheduling or whether COMPLETE reached the Atari. Preserve the original 25/26 comparisons and isolated repeats separately.

In a final repeat of all modes the six controlled/normal cases again passed. Both stress cases again failed their CIO success assertions, now waiting for all 30 independent web jobs before teardown. All 30 jobs per run completed, both stored values were 5 and both databases passed integrity checks. These two additional retry spacings were 4.358 ms and 2.799 ms.

## Reproduction and artifacts

Use a disposable working directory, a matching firmware source F and dist, companion Q, py65, and the existing ROM assets. Do not run with assertions disabled. The shim is test-only and loaded in just the isolated child for gate modes. The two stress modes deliberately fail on exhausted retries. Save the separate traces before starting another run. Local evidence lives under /tmp/m10b2a. P below is /tmp/m10b2. Use the same [M9c environment](q-m9c-validation.md#regression-commands) and [M10b-2 launchers](q-m10b-2-validation.md#reproduction).

```bash
export PYTHONPATH="$Q/tests/q-cio-m1:$F/tests:$Q/examples/atari:$PYTHONPATH"
cp "$Q/qhandler/QDEV.COM" .
gcc -shared -fPIC -Wall "$Q/tests/q-m10b2a/gate.c" -ldl -o gate.so
for mode in gate "gate T" "gate U" "gate K" normal poll stress transactions; do
  python3 -B "$Q/tests/q-m10b2a/native.py" "$P/assets" "$P/ON/dist" $mode >"$mode.log" 2>&1
  echo "$mode $?"
done
```

Run the firmware checks from F. The temporary recovery launcher links the same ON libraries with the wrappers documented in lib/database/README.md. W/ON points at P/ON. The browser run uses the installed Playwright package on NODE_PATH.

```bash
bash "$P/recovery.sh"
python3 -B tests/sql_admin.py "$P/ON/dist"
python3 -B tests/sql_catalog.py "$P/ON/dist"
python3 -B tests/sql_status.py "$P/ON/dist" "$P/OFF/dist" --browser
python3 -B "$Q/tests/q-cio-m1/sql_policy.py" "$P/ON/dist" "$F"
T="$Q/tests/q-baseline"
cd "$W"
export PYTHONPATH="$T:$PYTHONPATH"
# Each paths trial ran in a fresh directory beside dist containing QDEV.COM
(cd paths1 && python3 -B "$T/adapter.py" "$P/assets/ATARIBAS.ROM" "$P/assets/ATARIXL.ROM" --paths)
python3 -B "$T/run.py" core "$P/assets" "$W/dist" "$W/core" --handler "$W/QDEV.COM"
python3 -B "$T/profile.py" "$P/a/coreA" core --v1181 --check "$T/profile1-1181.json" >core.json
cmp core.json "$P/coreA.json"
bash "$P/tiers.sh" live
python3 summarize.py
```

All targeted checks passed including 126 recovery cases (43 fenced), HTTP, Chromium, live policy, catalog and earlier raw concurrency fixture. Initial sandbox loopback denial was rerun with local access. During fixture development the first barrier also intercepted SQLite sync. It was narrowed to the settings and journal file descriptors. A missing dist/data copy originally prevented D1 access. The completed fixture uses matching generated data. Full runner logs and disposable configs remain local. Captures use only expired test sessions. No production code, operating system ROM or private DB is bundled with this evidence.

### Reused SHA-256 values

```text
bea9d4d898e520d4fe92987b7ceb6d40ee280b973af3e796ce5773c99b286f91  dist/fujinet.bin
1c40c7ecba62eb4cf7bb0a216ec1cc27c8695082212b68530a755e7a8c79d4f7  off/dist/fujinet
5e98c8d595bdba1d1a2f3a9cd3771707dbc38568210d9b40aee62b72ccecb452  dist/data/www/index.html
7f802b8f8891041e15107fd26bec28ce678e2ce0b8c3718cb5a14bef00474f5c  dist/data/www/sql-admin.html
24ca2a9b3049db42aea53b3d2314aa749f1714c4435fc681a9676b6de245770f  dist/data/www/js/sql.js
bf23a1e2885e7a38f9215df500658dadd47050ff5dcd18e3ee7fd8445674a594  dist/data/www/css/core.css
4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98  link/QDEV.COM
f146b6c926cc1714aea0bddb066011977848737df9cb6c39f1163c0ec9662674  link/FujiConsole.atr
c00fa0c57e9f7a4eb74b8e754f96a9a2e4b8187d28d92cd4491bd5ff05c923cd  link/block.atr
2ff43c135b6d38ec3cb137166e9eb8253d32dd96205254d21c9f472b51b53012  link/q.atr
ef79bbf665d904f1170e054c554a4153be765778ef705c9871c9dfddd31cecd7  link/release.atr
9c8b627f5a3acc1d340435b45546928daa62f2211a9827e80502f2aa01d0ecbe  core.json
```

## Strict emulator gate

The accepted ON and OFF executables and copied generated assets ran with the matched ATRs, port pairs 11278/20178 and 11279/20179, fresh emulator copies and private SD/config directories. Two full passes of 13 Altirra 4.40 cases each matched all 26 original CF lists exactly, including the two 48K 800-basic cases with 66 commands each. All 26 read-only integrity checks and expected prices passed (12.50 for BASIC, 7.99 otherwise). No case retry was needed for these two passes. Both 800-basic traces had inter-command spacings of 87.976–192.219 and 87.535–199.648 ms excluding the initial install-to-program gap. Old mismatches remain separate.

The ROM monitor-only reruns issued 47 and 49 snapshots. 28 and 24 native transfer completions occurred within those respective API request intervals. Both retained the expected results. The initial short probe with no overlap is excluded.

### Additional 48K overlap experiments

W/extra.sh used the same release.atr and 230-tick BASIC keystroke sequence, new test-only configs and ports 11288/20188, ephemeral HTTP and a logging wrapper around the NetSIO hub. The wrapper records UDP payloads and can perturb timing. Unlike the ROM trap this path runs the real emulated OS. W/capture.py checks T and K identities and records command timestamps within API call intervals. An HTTP interval includes queueing and observation, so this is not a count of actual refused frames. The first lifecycle launcher failed during cold reset because the new launch argument list collided with the emulator command variable. Preserved under cold-reset. The corrected launcher uses distinct variables. No production reboot behavior was changed.

The unmodified polling experiment completed 371 reads with 18 overlapping command starts. Settings completed 78 revisions with 59 overlaps. Each matched all 66 expected headers, 24 distinct T payloads and nine matched K frames including one K2. The driver confirmed the cancellation outcome separately.

For the controlled Altirra experiment the test shim paused the create intent sync after command six. The next T (OPEN BOOKS on slot 2, generation 1, sequence 1) received ERROR. After release the retry succeeded. Command starts were 17:07:07.326415 and 17:07:07.422313 UTC, 95.898 ms apart. The captured T data excluding the hub packet counter was identical. The first frame was rejected after data acceptance, unlike the historical COMPLETE traces. 67 headers with one duplicate, 25 T transfers with 24 unique payloads, nine matched K including one K2. The create completed, integrity was ok and price was 12.50. The UDP capture cannot say which layer initiated the repeat. No assumption that a real OS retries exactly like the SIOV trap.

```text
030002186038a16de13670780100000001000000000000000700000007000300c200424f4f4b53
```

The uninstrumented firmware lifecycle repeat completed 109 jobs (36 create/rename/drop cycles plus one create). 46 command starts overlapped HTTP intervals. The final side database one passed integrity. The 71-command trace differs from 66 by five NAKs at one-based positions 20, 21, 23, 66 and 70. Four U and one Y. The first two precede the successful third identical U for slot 2 at 17:07:36.209999, .257358 and .305105 UTC. Three wire exchanges for one read exceed the handler's two-call budget, evidence of lower-layer retry. No exact OS-versus-handler split is inferred. The 24 T and nine K payloads were unique with all receipt identities matched, including one K2. The extra commands remain in evidence. This was a deliberate contention experiment outside the strict gate.

All four overlap experiments produced the same screenshot SHA-256 c45b3ae5173da058f9b2136da6d55bd3c3d35158144215d731df4e6c4729a89a as the untouched A case, including the program's expected TRAP 144, SAVED 12.5, STATE 2 and DONE 42. All books files passed integrity with 12.50. [Frame excerpts](q-m10b-2a-frames.txt) retain the original comparison lists, matched trials, observed refusals and controlled transfer evidence. Local traffic commands were bash extra.sh poll settings gate and, after preserving the failed directory, bash extra.sh lifecycle, followed by python3 capture.py in W.

## Recommendation

Retain the fence and bounded failure behavior for review. The ROM trap can exhaust its budget under ordinary worker I/O. The real OS recovered in the observed cases. Neither guarantees uninterrupted access. There is no evidence here of duplicate application effects or an incorrect success report. Avoid blocking SIO on storage or admitting requests into a half-applied change. Transparent service through longer mutations would need a separately reviewed admission design. Tests did not instrument every OS entry, establish why an older COMPLETE was retried, prove arbitrary timing safety or qualify hardware. No M10c work.
