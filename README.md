# FujiNet Q handler for Atari

The [QHANDLER guide](qhandler/README.md) covers installation, configuration and usage of the resident Q: SQLite device for FujiNet-PC. [Download QHANDLER.XEX](qhandler/QHANDLER.XEX) or browse the [BASIC listings](examples/atari/q/README.md).

## Local checkout

Clone the private companion next to your personal firmware checkout. From the directory containing `fujinet-firmware`, run the following.

```sh
git clone git@github.com:mbegley/fujinet-qhandler.git
cd fujinet-qhandler
python3 qhandler/build.py ../fujinet-firmware/build/q-check
cmp qhandler/QHANDLER.XEX ../fujinet-firmware/build/q-check/QHANDLER.XEX
```

See the [compatibility and test notes](qhandler/compatibility.md) for toolchain requirements. The examples use the sibling directory name `fujinet-qhandler`. Substitute your checkout path if it differs.

## Original Fuji language design

Fuji is a proposed native-compiled, C-like language for retrocomputers, initially Atari 8-bit systems, with portable hardware libraries and optional FujiNet-backed data services.

**Status:** early design; no implementation or syntax stability is implied.

The first substantial demonstration is an email client that delegates synchronization, storage and querying to FujiNet while the Atari handles presentation.

## Documentation

- [SQL Manager user guide for Atari](docs/sql-manager.md) · [Setup and build](examples/atari/console.md)

- [Vision](docs/vision.md)
- [Language specification (draft)](docs/language-specification.md)
- [Architecture](docs/architecture.md)
- [Runtime and platform libraries](docs/runtime.md)
- [FujiNet protocol (draft)](docs/fujinet-protocol.md)
- [Roadmap](docs/roadmap.md)
- [ADR 0001: Native compilation](docs/adr/0001-native-compilation.md)
- [ADR 0002: Platform abstraction](docs/adr/0002-platform-abstraction.md)
- [ADR 0003: Remote data services](docs/adr/0003-remote-data-services.md)

Design documents distinguish agreed direction from proposals and open questions. Language examples remain illustrative. The SQL Manager is a working native Atari demonstration.
