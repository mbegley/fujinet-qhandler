"""Run from an isolated firmware build subdirectory beside dist, with QHANDLER.XEX."""
from pathlib import Path
import os
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root/'tests/q-cio-m0'), str(root/'examples/atari')]
import loopback
import probe


class Handler:
    def __init__(self, interleave=False):
        self.interleave = interleave
        self.lost = set()
        self.calls = []
        self.stack = 255

    def sio(self, mem):
        dev, unit, cmd, direction, addr, timeout, size, aux = struct.unpack('<BBBBHHHH', bytes(mem[768:780]))
        assert dev == 121 and unit == 1
        if self.interleave and cmd == ord("T") and mem[addr+3] == 2:
            assert loopback.sio(121, ord('I'), 0, 32)[4:12] == self.nonce
        self.calls.append(chr(cmd))
        payload = bytes(mem[addr:addr+size]) if direction == 128 else None
        reply = loopback.sio(dev, cmd, aux, size, payload)
        assert reply is not None and reply is not False, (chr(cmd), aux, payload)
        if self.interleave:
            if cmd == ord("Y") and "Y" not in self.lost:
                # v1 Z and a v0 session must leave the published page intact.
                status = loopback.sio(121, ord('I'), 0, 32)
                reset = status[4:12]+b'\x01\x00Z\0\0'
                loopback.sio(121, ord("Q"), len(reset), len(reset), reset)
                for _ in range(100):
                    fresh = loopback.sio(121, ord('I'), 0, 32)
                    if fresh[2] == 0:
                        break
                    time.sleep(.001)
                assert fresh[4:12] != status[4:12]
                loopback.run_xex()
                assert loopback.sio(121, cmd, aux, size) == reply
            if chr(cmd) in "TY" and chr(cmd) not in self.lost:
                self.lost.add(chr(cmd))
                mem[771] = 138
                return 138
        mem[addr:addr+len(reply)] = reply
        mem[771] = 1
        return 1

    def blocks(self, cpu):
        # Use ROM CIOV with native byte counts. The driver traps only SIOV.
        mem = cpu.memory
        entry = cpu.sp
        lowest = entry
        def call(command, data=b'', length=None, expected=1):
            nonlocal lowest
            length = len(data) if length is None else length
            mem[0x350+2] = command
            mem[0x354:0x356] = [0, 0x50]
            mem[0x358:0x35a] = length.to_bytes(2, 'little')
            if command == 3:
                mem[0x35a:0x35c] = [12,0]
            mem[0x5000:0x5000+len(data)] = data
            cpu.x = 16
            cpu.pc = 0xe456
            cpu.stPushWord(0x1233)
            for _ in range(1000000):
                lowest = min(lowest, cpu.sp)
                if cpu.pc == 0x1234:
                    break
                if cpu.pc == 0xe459:
                    cpu.y = self.sio(mem)
                    cpu.pc = cpu.stPopWord()+1
                else:
                    cpu.step()
            assert cpu.pc == 0x1234 and cpu.sp == entry
            assert cpu.y == expected, (command, cpu.y, expected)
            return bytes(mem[0x5000:0x5000+cpu.WordAt(0x358)])

        for path in (b'Q:books', b'Q1:books'):
            # An explicitly short length must still fail with EOL just outside it.
            call(3, path+b'\x9b', length=len(path), expected=132)
            call(3, path+b'\x9b', length=0)
            call(12)
        call(3, b'Q:'+b'a'*16+b'\x9b', length=0, expected=170)
        call(3, b'Q:'+b'a'*17+b'\x9b', length=0, expected=132)
        call(3, b'Q1:'+b'a'*17, length=0, expected=132)
        call(3, b'Q:books\x9b')
        for path in (b'Q:', b'Q1:'):
            for length in (len(path), 0):
                mem[0x35a:0x35c] = [2,0]
                call(72, path+b'\x9b', length=length, expected=132 if length else 1)
        mem[0x35a:0x35c] = [2,0]
        call(72, b'Q:!', length=0, expected=132)
        mem[0x35a:0x35c] = [2,0]
        call(72, b'Q:\x9b')
        call(11, b"SELECT 'abcdefghij'\x9b")
        assert call(7, length=4) == b'abcd'
        call(13)
        assert mem[746:750] == [2,21,7,0], mem[746:750]
        assert call(7, length=7) == b'efghij\x9b'
        call(13)
        assert mem[746:750] == [2,213,0,0], mem[746:750]
        call(9, b'SELECT 42\x9b')
        assert call(5, length=64) == b'42\x9b'
        call(11, b"SELECT 1\x01", expected=144)
        call(11, b"SELECT 2\x9b", expected=144)
        mem[0x35a:0x35c] = [2,0]
        call(72, b'Q:\x9b')
        call(11, b"SELECT 3\x9b")
        assert call(7, length=2) == b'3\x9b'
        call(12)
        print('ROM CIO block stack delta excluding SIOV', entry-lowest)

    def install(self, cpu):
        mem = cpu.memory
        mem[0x329:0x32c] = [0]*3
        mem[12:14] = [0, 9]
        mem[0x900] = 0x60
        image = Path('QHANDLER.XEX').read_bytes()
        baseline = mem.copy()
        messages = {
            'conflict': 'ERROR: CHECK DOS, MEMORY OR Q: SLOT',
            'full': 'ERROR: CHECK DOS, MEMORY OR Q: SLOT',
            'low': 'ERROR: CHECK DOS, MEMORY OR Q: SLOT',
            'offline': 'ERROR: NO DATABASE SERVICE ON $79',
            'incompatible': 'ERROR: INCOMPATIBLE SERVICE ON $79',
            'install': 'Q: INSTALLED',
            'repeat': 'Q: ALREADY INSTALLED',
        }
        for attempt, expected in messages.items():
            screen = []
            if attempt != 'repeat':
                mem[:] = baseline
            if attempt == 'conflict':
                mem[0x329:0x32c] = [81, 23, 14]
            elif attempt == 'full':
                mem[0x329:0x33b:3] = list(b'ABCDEF')
            elif attempt == 'low':
                mem[0x2e8] = 0x5f
            editor = mem[0x340:0x350]
            before = mem[0x31a:0x340]+mem[12:14]+mem[0x2e7:0x2e9]
            pos = 2
            while pos < len(image):
                begin, end = struct.unpack_from('<HH', image, pos)
                pos += 4
                mem[begin:end+1] = image[pos:pos+end-begin+1]
                pos += end-begin+1
            cpu.pc = cpu.WordAt(0x2e0)
            cpu.stPushWord(0x1233)
            for _ in range(200000):
                self.stack = min(self.stack, cpu.sp)
                if cpu.pc == 0x1234:
                    break
                if cpu.pc == 0xe456:
                    assert cpu.x == 0 and mem[0x342] == 9
                    buf = cpu.WordAt(0x344)
                    line = bytes(mem[buf:buf+cpu.WordAt(0x348)])
                    screen.append(line[:line.index(155)].decode())
                    cpu.y = 1
                    cpu.pc = cpu.stPopWord()+1
                elif cpu.pc == 0xe459:
                    if attempt == 'offline':
                        cpu.y = 138
                    elif attempt == 'incompatible':
                        buf = cpu.WordAt(0x304)
                        mem[buf:buf+32] = [0]*32
                        cpu.y = 1
                    else:
                        cpu.y = self.sio(mem)
                    cpu.pc = cpu.stPopWord()+1
                else:
                    cpu.step()
            assert cpu.pc == 0x1234
            assert screen == ['FUJI Q: HANDLER V1.1', expected], (attempt, screen)
            assert mem[0x340:0x350] == editor
            if attempt not in ('install','repeat'):
                assert cpu.y >= 128 and not self.calls
                assert before == mem[0x31a:0x340]+mem[12:14]+mem[0x2e7:0x2e9]
                continue
            entries = mem[0x31a:0x33b:3]
            assert entries.count(81) == 1, (entries, cpu.y, cpu.pc)
            if attempt == 'install':
                top = cpu.WordAt(0x2e7)
            assert cpu.WordAt(0x2e7) == top
        print('reserved', top-8192, 'installer stack delta', 255-self.stack)


class NativeHandler(Handler):
    def install(self, cpu):
        super().install(cpu)
        self.blocks(cpu)


def exercise():
    probe.run('', handler=NativeHandler())
    legacy = loopback.sio(121, ord('I'), 0, 32)
    handler = Handler(interleave=True)
    handler.nonce = legacy[4:12]
    demo = (root/'examples/atari/q/demo.bas').read_text()
    text, _, _ = probe.run(demo+'RUN', handler=handler)
    assert handler.lost == {'T','Y'}
    assert loopback.sio(121, ord('I'), 0, 32)[4:12] != legacy[4:12]
    print(text, ''.join(handler.calls))
    assert 'ROW=1,"Da Vinci Code,The",7.99' in text and 'ERROR-' not in text

    def check(program, *expected):
        runner = Handler()
        text, _, _ = probe.run(program+'\nRUN', handler=runner)
        print(' '.join(text.split()), ''.join(runner.calls))
        for line in expected:
            assert line in text, (line, text)

    check('''10 DIM A$(80):OPEN #1,12,2,"Q1:books"
20 PRINT #1;"SELECT 'abc;def'";:PUT #1,155
30 GET #1,C:PRINT "FIRST=";C
40 TRAP 60:PRINT #1;"INVALID":END
60 PRINT "SQL=";PEEK(195):INPUT #1;A$:PRINT "REST=";A$
70 TRAP 90:GET #1,C:END
90 PRINT "END=";PEEK(195)
100 PRINT #1;"SELECT 1 WHERE 0"
110 TRAP 130:GET #1,C:END
130 PRINT "EMPTY=";PEEK(195)
140 TRAP 160:GET #1,C:END
160 PRINT "AGAIN=";PEEK(195):CLOSE #1''',
          'FIRST=97','SQL=144','REST=bc;def','END=144','EMPTY=136','AGAIN=136')
    check('''10 OPEN #1,12,0,"Q:books"
20 TRAP 40:OPEN #2,12,0,"Q:books":END
40 PRINT "SECOND=";PEEK(195)
50 TRAP 70:PRINT #1;"DELETE FROM books":END
70 PRINT "WRITE=";PEEK(195)
80 TRAP 100:PRINT #1;"SELECT 1; SELECT 2":END
100 PRINT "MULTI=";PEEK(195):CLOSE #1
110 OPEN #2,12,0,"Q:books":CLOSE #2:PRINT "REOPENED"''',
          'SECOND=144','WRITE=135','MULTI=144','REOPENED')
    check('''10 DIM A$(255):OPEN #1,12,0,"Q:books"
20 PRINT #1;"SELECT '";
30 FOR I=1 TO 230:PUT #1,88:NEXT I
40 PRINT #1;"'"
50 INPUT #1;A$:PRINT "LENGTH=";LEN(A$)
60 CLOSE #1''','LENGTH=230')
    check('''10 OPEN #1,12,0,"Q:books"
20 PRINT #1;"SELECT 1";
30 XIO 72,#1,2,0,"Q:"
40 PRINT #1;"SELECT 2"
50 GET #1,B:PRINT "ABANDON=";B:CLOSE #1''','ABANDON=50')
    for mode, flags, name, error in [(4,0,'Q:books',132),(12,64,'Q:books',146),
                                    (12,0,'Q:missing',170),(12,0,'Q:../books',170),
                                    (12,0,'Q0:books',130),(12,0,'Q2:books',130)]:
        check(f'''10 TRAP 30:OPEN #1,{mode},{flags},"{name}":END
30 PRINT "OPEN=";PEEK(195)''',f'OPEN={error}')


def main():
    probe.basic = probe.rom(sys.argv[1], 8192, 0x7d684184)
    probe.osrom = probe.rom(sys.argv[2], 16384, 0x1f9cd270)
    with tempfile.TemporaryDirectory() as folder:
        books = Path(folder)/'books-demo.db'
        with sqlite3.connect(books) as conn:
            conn.executescript((root/'examples/atari/books.sql').read_text().replace('.bail on',''))
        conn.close()
        original = books.read_bytes()
        config = Path(folder)/'fnconfig.ini'
        config.write_text(f'[General]\nstatus_wait_enabled=0\n[BOIP]\nenabled=1\nhost=127.0.0.1\nport={loopback.sock.getsockname()[1]}\n')
        env = {k:v for k,v in os.environ.items() if not k.startswith('FUJINET_')}
        env.update(FUJINET_CONSOLE_DB=str(books), FUJINET_DEMO_DB=str(Path('demo.db').resolve()))
        with open('q.log','w') as log:
            proc = subprocess.Popen(['./fujinet','-c',str(config),'-s',folder], cwd=loopback.dist,
                                    env=env, stdout=log, stderr=log)
            try:
                assert loopback.receive()[0] == 0xc1
                loopback.send(0xc7,100)
                time.sleep(.15)
                exercise()
            finally:
                proc.terminate()
                proc.wait(5)
        assert original == books.read_bytes()


if __name__ == '__main__':
    main()
