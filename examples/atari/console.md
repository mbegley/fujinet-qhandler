# Fuji SQL Manager setup and build

For everyday use, see the [SQL Manager user guide](../../docs/sql-manager.md). It includes the [first query](../../docs/sql-manager.md#your-first-query), [command reference](../../docs/sql-manager.md#command-reference) and [troubleshooting](../../docs/sql-manager.md#troubleshooting).

## Boot SQL Manager from disk

The standard 40-column ANTIC 2 screen uses amber text (COLOR1 $0C), minimum background luminance (COLOR2 $20) and a black border (COLOR4 $00). Text and background share a hue, so the background can have a faint warm tint.

Start [FujiNet-PC](#prepare-fujinet-pc) first. In Altirra disable BASIC, mount `../fujinet-firmware/build/fuji-demo/FujiConsole.atr` as D1 and cold-start with Shift+F5. On an XL, holding OPTION during cold boot disables built-in BASIC. DOS runs SQL Manager automatically. Wait for the `$` prompt. Try `select count(*) from books`. The sample returns 100. A DOS menu or “Not enough memory” can mean BASIC is still enabled. Keep the separate FujiQ disk for BASIC programs.

To build this disk from the fujinet-qhandler checkout, supply your own 720-sector, 128-byte-sector DOS 2.5 system ATR with DOS.SYS and DUP.SYS as its first two entries.

```sh
mkdir -p ../fujinet-firmware/build/fuji-demo
python3 examples/atari/package-console.py /path/to/DOS.atr ../fujinet-firmware/build/fuji-demo/FujiConsole.atr
```

Choose a fresh output path. The builder preserves the boot sectors and system files, discards other template files in the new image and installs [console.xex](../xex/console.xex) unchanged as AUTORUN.SYS. It checks directory entries, contents, sector chains and allocation. The original template stays unchanged. The resulting image contains licensed DOS files and stays outside Git. Alternatively, with BASIC disabled, use **File → Boot Image** to start the XEX directly. Both routes use direct SIO to $79 without QHANDLER.

## Prepare FujiNet-PC

Use the private fork's sibling firmware checkout. Save your personal BOIP configuration outside the generated dist directory before a build. For example, from the firmware checkout with an existing known-good dist config, create a private working directory once.

```sh
mkdir -m 700 -p build/fuji-demo
cp -n build/dist/fnconfig.ini build/fuji-demo/live.ini
./build.sh -p ATARI -g -- -DFN_ENABLE_DATABASE=ON
cd build/fuji-demo
sqlite3 -bail books-demo.db < ../../../fujinet-qhandler/examples/atari/books.sql
```

Use a fresh books-demo.db. The seed creates both tables and stops if either exists. To reset a disposable database, drop `books` first, then `authors`, and run the seed again. This discards edits. For v0 alongside the console, retain the existing demo.db or prepare it once using [the original instructions](README.md). The compile option is cached. Set it to OFF to remove the database device and SQLite libraries from the PC build.

Keep one FujiNet-PC process per hub. Stop any existing launcher on that hub when it is safe to do so. Keep the Windows NetSIO hub running. From the firmware checkout, run the following in one shell with a private config pointing to that hub. For writes, insert the [write settings](#disposable-write-tests) immediately before the final launcher command.

```sh
cd build/dist
unset FUJINET_CONSOLE_WRITES FUJINET_CONSOLE_ROOT
export FUJINET_DEMO_DB="$(realpath ../fuji-demo/demo.db)"
export FUJINET_CONSOLE_DB="$(realpath ../fuji-demo/books-demo.db)"
./run-fujinet -c "$(realpath ../fuji-demo/live.ini)"
```

Omit FUJINET_DEMO_DB if using only the console. No console commands are available with only the v0 path set. Enable these services only for a trusted, single-client bus. They have no authentication. Keep both files outside web, PCLink and SD export directories.

From the firmware checkout, `wslpath -w ../fujinet-qhandler/examples/xex/console.xex` gives the Windows filename for Altirra's Boot Image dialog. If the display says `No console on $79`, check the enabled build, launcher environment and hub, then type `reconnect`.

## Disposable write tests

For disposable data only, add the following environment settings **before** starting the launcher. The books path must be absolute and end in books-demo.db. Changes persist. The separate management root must be a dedicated, canonical directory accessible only by its owner. Use a local Linux filesystem and a single trusted owner. The manager checks paths and file markers but does not coordinate with concurrent processes changing the directory.

```sh
export FUJINET_CONSOLE_WRITES=disposable
mkdir -m 700 -p ../fuji-demo/catalog
export FUJINET_CONSOLE_ROOT="$(realpath ../fuji-demo/catalog)"
```

On the PC use an existing canonical POSIX root owned by the service user, mode 0700. The [Q service](../../qhandler/README.md#managed-databases-and-discovery) shares this directory and checks open users in both interfaces. Its permissions are separate. The root is optional for edits and ordinary SQL writes. Check the startup banner before writing. Unset `FUJINET_CONSOLE_WRITES` and `FUJINET_CONSOLE_ROOT` before returning to read-only use.

## Edit records and save changes

See [the user guide](../../docs/sql-manager.md#edit-records-and-save-changes) for field assignments, save behavior and conflict handling. The [database management example](../../docs/sql-manager.md#manage-databases) uses the optional catalog.

## Build and verify the native client

From build/fuji-demo with cc65 installed (tested with Debian 2.19-1), Python 3 on Linux, py65 1.2.0 and the enabled firmware distribution in ../dist, run the following. The second harness also needs the original demo.xex here.

```sh
example=../../../fujinet-qhandler/examples/atari
"$example/build-console.sh" .
cmp console.xex ../../../fujinet-qhandler/examples/xex/console.xex
python3 "$example/loopback.py"
python3 "$example/console_test.py"
```

The console harness runs the native client from main with a py65 OS bridge, uses a temporary database, injects lost completions and runs the original XEX before and after the console. An actual Altirra run also exercises startup, the editor and OS SIOV.
