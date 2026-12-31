# First PC demonstration and validation

QDEV.COM adds Q: to Atari CIO. BASIC and native programs send SQL to SQLite on the PC and fetch bounded results. SQL Manager is a separate Atari client on the same worker. Files, transactions and most result storage live on the PC. The browser administers managed databases and schema. Use disposable data and a private NetSIO link. No physical-device or public-network qualification.

## Build and run

Use sibling fujinet-firmware and fujinet-qhandler checkouts. Install the firmware [PC build prerequisites](../../fujinet-firmware/CONTRIBUTING.md), CMake, a C++20 compiler, SQLite CLI and Python with Jinja2 and PyYAML. Use an unused hub and ports. From the firmware root in Bash:

```sh
F=$PWD
Q=$(cd ../fujinet-qhandler && pwd)
D=$(mktemp -d)
echo "$D"
mkdir -m 700 "$D/private" "$D/SD"
cmake -S . -B "$D/pc" -DFUJINET_TARGET=ATARI -DCMAKE_BUILD_TYPE=Debug -DFN_ENABLE_DATABASE=ON
cmake --build "$D/pc" --target dist --parallel 4
sqlite3 -bail "$D/books.db" <"$Q/examples/atari/books.sql"
cd "$D/pc/dist"
export FUJINET_CONSOLE_DB="$D/books.db"
./run-fujinet -c "$D/demo.ini" -s "$D/SD" -u http://127.0.0.1:8000
```

Keep the printed directory for this demo. Use a durable private location for persistent operation. Restart with the same working directory, INI, environment and SD. The settings companion is demo.ini.sql. Stop before copying the entire storage directory and companion files together. The default build omits SQL. Keep web assets and executable from the same dist.

Open /sql-admin. Set a Device Password before allowing other users access. Without it administration is open. **Configure Database Storage** focuses the directory field. Enable the service, enter the printed absolute private directory, save and restart when requested. The browser needs no Atari grants. Enable managed read only for Atari discovery and reading, write for updates and create/drop separately as needed. Check per-database access and startup overrides. Startup aliases books and demo are separate. Create orchard and a table with id INTEGER primary key and quantity TEXT. Edit definition, change quantity to INTEGER, validate and review, type the exact table name and apply. See [limits and recovery](sql-manager.md#changing-a-managed-table-from-the-pc-webui).

## Five-minute technical walkthrough

1. Use a compatible local NetSIO hub, one FujiNet-PC and a separate Altirra profile. Follow [hub and disk setup](../examples/atari/console.md). From the companion root run `python3 qhandler/package.py "$DOS_ATR" "$D/q.atr"` with your own bootable single-density DOS 2.5 template. Mount the output as D1. Cold boot with BASIC enabled. QDEV.COM is AUTORUN.SYS. Expect Q: INSTALLED. At READY use NEW, ENTER "D:HELLO.LST", RUN. Expect row 1 and price 7.99. SYSTEM.LST checks handler 1.18.1 and wire 3.0. See [BASIC metadata and navigation](../qhandler/README.md#first-query).
2. Package a separate disk with `python3 examples/atari/package-console.py "$DOS_ATR" "$D/console.atr"`. Disable BASIC, boot that D1. For writable demonstration restart only the demo with FUJINET_CONSOLE_WRITES=disposable. At the Manager prompt enter these lines individually. Verify sql.database returns orchard before writing.

```text
use orchard
sql.database
create table fruit(id integer primary key, price real)
insert into fruit values(1,7.99),(2,8.50)
r=select id,price from fruit order by id
r.columns
r.first
r.next
r[:price]=9.25
r.save
select id,price from fruit order by id
```

3. Verify row 2 independently with `sqlite3 -readonly "$D/private/fuji-orchard.db" 'select * from fruit order by id'`. Try a misspelled column, correct it and query again. After schema changes issue a fresh query before editing. For an uncertain write inspect the original receipt and stored value before repeating anything. Force can discard work. Avoid live schema changes during latency-sensitive use. Show the separate web-managed orchard and explain why startup files cannot be replaced there.

## Repeatable checks

On Linux use the prerequisites above plus GNU make/binutils, g++, ca65 and ld65, py65 1.2.0, Node, Playwright 1.58.2 and its Chromium binary. Set NODE_PATH if installed outside normal resolution. Run `bash tests/q-m10e/validate.sh` in the companion tree. It creates a new output root and prints it. Set ASSETS to an absolute private directory with ATARIBAS.ROM, ATARIXL.ROM and console.lbl from `sh examples/atari/build-console.sh "$ASSETS"`. No ROMs or DOS images are distributed. See [tier inputs and archived handler requirements](../tests/q-baseline/README.md#reproduction) and [Altirra oracle](q-m9c-validation.md#regression-commands). For manual emulation use the boot steps above and independent price checks. Historical strict replay additionally needs archived binaries, traces, licensed images, WSL and the Windows emulator. For the excluded target configure platformio.local.ini for fujinet-atari-v1 in a clean scratch firmware checkout and run make build. Never upload or flash as part of validation.
