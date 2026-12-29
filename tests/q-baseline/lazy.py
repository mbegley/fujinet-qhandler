"""Real CIOV and an independent wire client sharing a disposable PC service."""
import sqlite3
import sys
import tempfile
from pathlib import Path

import adapter
from adapter import rom
from recovery import CurrentSession, read, receipt, service, write


class Lifecycle(adapter.Test):
    case = 'install'
    damage = None

    def sio(self, mem):
        cmd = chr(mem[770])
        addr = self.cpu.WordAt(772)
        if self.damage == 'before' and cmd == 'T':
            return 138
        if self.damage in ('open-before', 'open-after') and cmd == 'T' and mem[addr+3] == 24:
            before = self.damage == 'open-before'
            self.damage = None
            if before:
                return 138
            self.drops = ['T']
        status = super().sio(mem)
        if self.damage == 'profile' and cmd == 'H':
            mem[addr+12] ^= 1
        if cmd == 'U' and mem[addr+30] != 1:
            if isinstance(self.damage, int):
                mem[addr+self.damage] ^= 1
            elif self.damage == 'token':
                mem[addr+4:addr+12] = mem[addr+48:addr+56]
            elif self.damage == 'zero':
                mem[addr+4:addr+12] = bytes(8)
        return status

    def install(self, cpu):
        self.cpu, self.m = cpu, cpu.memory
        old = CurrentSession()
        old.run(4, b'BEGIN')
        old.run(4, b'UPDATE t SET v=6', phase='lost')
        pending = old.last
        status = read('U', 0, 64)
        hello = read('H', 1, 32)
        for _ in range(3):
            assert read('H', 0, 32)[14:16] == bytes([0, 1])
            assert read('H', 1, 32) == hello
        rom.Handler.install(self, cpu)
        assert self.calls == ['H']
        assert read('H', 1, 32) == hello and read('U', 0, 64) == status
        assert write('K', receipt(pending)) == b''
        self.case = 'local'
        path = b'Q:books\x9b'
        for data, mode, error in [(path, [4, 0], 132), (path, [12, 128], 146),
                                  (path[:-1], [12, 0], 132), (b'Q:\x9b', [12, 0], 170)]:
            self.cio(3, data, aux=mode, status=error)
            assert not self.events
        old.run(4, b'UPDATE t SET v=7')
        self.m[0x6000:0xa000] = bytes(0x4000)
        self.case = 'mismatch'
        self.damage = 'profile'
        self.cio(3, path, aux=[12, 2], status=146)
        assert [e[0] for e in self.events] == ['H']
        self.damage = 'before'
        self.cio(3, path, aux=[12, 2], status=138)
        assert [e[0] for e in self.events] == list('HTT')
        self.damage = None
        assert read('H', 1, 32) == hello
        check_lock(True)
        old.run(4, b'COMMIT')
        check_lock(False, 7)
        old.run(4, b'SELECT v FROM t')
        old.run(75, bytes([1, 0, 0, 0, 1, 0]))
        edited = old.run(12, b'9')
        assert edited[32] & 8
        page = read('Y', 0, 256)
        assert page[32:33] == b'9'
        assert read('H', 1, 32) == hello
        assert read('H', 0, 32)[15] == 1
        assert read('Y', 0, 256) == page
        old.run(77, bytes([1, 0, 0, 0, 3, 0]))
        old.run(4, b'BEGIN')
        old.run(4, b'UPDATE t SET v=8')
        check_lock(True, 7)
        self.case = 'remote missing'
        self.cio(3, b'Q:missing\x9b', aux=[12, 2], status=170)
        assert [e[0] for e in self.events][:3] == list('HTU')
        check_lock(False, 7)
        assert write('T', old.packet(4, b'COMMIT'), 'reject') is False
        self.case = 'reuse'
        for slot in (1, 2):
            self.cio(3, path, aux=[12, 2], slot=slot)
            assert [e[0] for e in self.events].count('T') == 1
            assert 'H' not in [e[0] for e in self.events]
            self.cio(11, b'SELECT v FROM t\x9b', slot=slot)
            self.cio(5, n=4, want=b'7\x9b', slot=slot)
            self.cio(12, slot=slot)
        print('install, unconfirmed receipt, local rejection, COMMIT, rollback, reuse passed')


def check_lock(locked, value=5):
    db = sqlite3.connect(path, timeout=0)
    try:
        assert db.execute('SELECT v FROM t').fetchone() == (value,)
        try:
            db.execute('BEGIN IMMEDIATE')
        except sqlite3.OperationalError as exc:
            assert locked and exc.sqlite_errorcode == sqlite3.SQLITE_BUSY
        else:
            assert not locked
            db.rollback()
    finally:
        db.close()


class PinnedService(Lifecycle):
    """The original service passes H but rejects a fresh 1.18.1 START."""
    def sio(self, mem):
        if mem[770] == ord('T'):
            addr = self.cpu.WordAt(772)
            packet = bytes(mem[addr:addr+self.cpu.WordAt(776)])
            assert packet[3] == 1 and packet[32:] == bytes([1,0,1,0,18,0,1,0])
            assert write('T', packet, 'reject') is False
            mem[771] = 144
            return 144
        return super().sio(mem)

    def install(self, cpu):
        self.cpu, self.m = cpu, cpu.memory
        old = CurrentSession()
        old.run(4, b'BEGIN')
        old.run(4, b'UPDATE t SET v=6', phase='lost')
        status = read('U', 0, 64)
        hello = read('H', 1, 32)
        rom.Handler.install(self, cpu)
        self.cio(3, b'Q:books\x9b', aux=[12, 2], status=144)
        assert [e[0] for e in self.events] == list('HTT')
        assert read('H', 1, 32) == hello and read('U', 0, 64) == status
        assert write('K', receipt(old.last)) == b''
        old.run(4, b'COMMIT')
        check_lock(False, 6)


class StartFaults(Lifecycle):
    def install(self, cpu):
        self.cpu, self.m = cpu, cpu.memory
        rom.Handler.install(self, cpu)
        self.m[0x6000:0xa000] = bytes(0x4000)
        path = b'Q:books\x9b'
        for self.damage in (0, 1, 16, 48, 'token', 'zero'):
            self.case = f'damage/{self.damage}'
            self.cio(3, path, aux=[12, 2], status=144)
            assert [e[0] for e in self.events].count('T') == 1
        self.damage = None
        for cmd in 'HTU':
            self.case = 'lost/'+cmd
            self.drops = [cmd, cmd]
            self.cio(3, path, aux=[12, 2], status=138)
            assert not self.drops
        self.case = 'retry'
        self.drops = ['T', 'U']
        self.cio(3, path, aux=[12, 2])
        assert not self.drops and [e[0] for e in self.events][:5] == list('HTTUU')
        self.cio(12)
        for fault in ('open-before', 'open-after'):
            self.case = self.damage = fault
            self.cio(3, path, aux=[12, 2])
            assert [e[0] for e in self.events][:3] == list('TTU')
            self.cio(12)
        self.case = 'warm'
        self.cpu.pc = self.cpu.WordAt(12)
        self.cpu.stPushWord(0x1233)
        for _ in range(2000):
            if self.cpu.pc == 0x1234:
                break
            self.cpu.step()
        assert self.cpu.pc == 0x1234
        self.damage = 'profile'
        self.cio(3, path, aux=[12, 2], status=146)
        assert [e[0] for e in self.events] == ['H']
        self.damage = None
        self.cio(3, path, aux=[12, 2])
        assert [e[0] for e in self.events][:3] == list('HTU')
        self.cio(12)
        print('malformed START, H/T/U loss, exact replay and fresh recovery passed')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    rom.probe.basic = rom.probe.rom(sys.argv[1], 8192, 0x7d684184)
    rom.probe.osrom = rom.probe.rom(sys.argv[2], 16384, 0x1f9cd270)
    with (tempfile.TemporaryDirectory() as folder, open('wire.jsonl', 'x') as adapter.packets,
          open('cio.jsonl', 'x') as adapter.trace, open('metrics.jsonl', 'x') as adapter.metrics):
        path = Path(folder)/'books-demo.db'
        with sqlite3.connect(path) as fixture:
            fixture.executescript('CREATE TABLE t(id INTEGER PRIMARY KEY,v INTEGER); INSERT INTO t VALUES(1,5);')
        fixture.close()
        with service(Path(folder), 'lazy', managed=True):
            handlers = (PinnedService,) if '--pinned' in sys.argv else (Lifecycle, StartFaults)
            for handler in handlers:
                rom.probe.run('', handler=handler())
