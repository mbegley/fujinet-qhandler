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

if '--cancel' in sys.argv and '--async' not in sys.argv:
    sys.argv.append('--async')

legacy_xex = "--legacy" in sys.argv
navigation = not legacy_xex and "--v12" not in sys.argv
field_mode = navigation and "--v13" not in sys.argv
metadata = field_mode and "--v141" not in sys.argv
confirmed = metadata and "--v15" not in sys.argv
diagnostics = confirmed and "--v16" not in sys.argv
discovery = diagnostics and "--v17" not in sys.argv
managed = "--managed" in sys.argv
bootstrap = next((arg.split('=')[1] for arg in sys.argv if arg.startswith('--bootstrap=')), None)
gates = next((int(arg.split('=')[1]) for arg in sys.argv if arg.startswith('--gate=')), None)
editing = discovery and "--v18" not in sys.argv
saving = editing and "--v19" not in sys.argv
reloading = saving and "--v110" not in sys.argv
binding = reloading and "--v111" not in sys.argv
raw = binding and "--v112" not in sys.argv
streaming = raw and "--v113" not in sys.argv
binary_rows = streaming and "--v114" not in sys.argv
capacity = next((limits for option,limits in [
    ('--capacity',(32768,32)), ('--low',(3,3)), ('--default-capacity',(4096,16))
] if option in sys.argv), None)
asynchronous = binary_rows and "--v115" not in sys.argv
cancellation = asynchronous and "--v116" not in sys.argv
maintenance = cancellation and "--v117" not in sys.argv
writes = "--writes" in sys.argv
old_server = "--old-server" in sys.argv


class Handler:
    def __init__(self, interleave=False):
        self.interleave = interleave
        self.lost = set()
        self.drop_append = 0
        self.calls = []
        self.stack = 255
        self.geometry = False
        self.drops = []
        self.loss_status = 138
        self.stale = None
        self.stale_status = False
        self.bad_cancel = None
        self.submitted = {}

    def sio(self, mem):
        dev, unit, cmd, direction, addr, timeout, size, aux = struct.unpack('<BBBBHHHH', bytes(mem[768:780]))
        assert dev == 121 and unit == 1
        if self.interleave and cmd == ord("T") and mem[addr+3] in (2,10,13,14,15,19,20,22,23,24):
            assert loopback.sio(121, ord('I'), 0, 32)[4:12] == self.nonce
        self.calls.append(chr(cmd))
        if cmd == ord('U') and getattr(self, 'gate', False):
            mem[addr:addr+64] = list(self.gated)+[0]*10+[1]+[0]*33
            mem[771] = 1
            return 1
        payload = bytes(mem[addr:addr+size]) if direction == 128 else None
        if payload and cmd == ord('T') and payload[3] == 4:
            self.gated = payload[:20]
            self.submitted[payload[2]] = self.gated
        if payload and cmd == ord('K') and payload[30] == 2:
            assert size == aux == 32
            assert payload == self.submitted[payload[2]] + bytes(10) + bytes([2,0])
        # Leave a short inter-command gap on the local UDP hub.
        time.sleep(.002)
        reply = loopback.sio(dev, cmd, aux, size, payload)
        assert reply is not None and reply is not False, (chr(cmd), aux, payload)
        if self.drops and chr(cmd) == self.drops[0]:
            self.drops.pop(0)
            mem[771] = self.loss_status
            return self.loss_status
        if self.bad_cancel and cmd == ord('U') and reply[30]!=1:
            index,value = self.bad_cancel
            self.bad_cancel = None
            reply = bytearray(reply)
            reply[30:36] = [4,5,0,4,0,0]
            reply[60] = 3
            reply[index] = value
        if self.stale_status and cmd == ord('U'):
            reply = bytearray(reply)
            reply[16] ^= 1
            self.stale_status = False
        if cmd == ord('Y'):
            if self.stale:
                reply, self.stale = self.stale, None
            self.last_page = reply
        if self.geometry:
            if payload:
                assert payload[3] == 7
                self.destination = int.from_bytes(payload[32:36], 'little')
            elif cmd == ord('U') and reply[30] != 1:
                reply = bytearray(reply)
                reply[30:32] = [2,0]
                reply[36:40] = self.destination.to_bytes(4,'little')
        if self.drop_append and payload and payload[3] == 8:
            self.drop_append -= 1
            mem[771] = 138
            return 138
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
            if chr(cmd) in "TUY" and chr(cmd) not in self.lost:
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
        def call(command, data=b'', length=None, expected=1, channel=1, mode=0):
            nonlocal lowest
            length = len(data) if length is None else length
            base = 0x340+16*channel
            mem[base+2] = command
            mem[base+4:base+6] = [0, 0x50]
            if length != 'reuse':
                mem[base+8:base+10] = length.to_bytes(2, 'little')
            if command == 3:
                mem[base+10:base+12] = [12,mode]
            mem[0x5000:0x5000+len(data)] = data
            if hasattr(self, "observe"):
                aux = mem[base+10:base+16]
                requested = cpu.WordAt(base+8)
            cpu.x = 16*channel
            cpu.pc = 0xe456
            cpu.stPushWord(0x1233)
            for _ in range(1000000):
                if ('--async' in sys.argv or '--recovery' in sys.argv) and _ % 200 == 199:
                    mem[19:21] = ((mem[19]*256+mem[20]+1)%65536).to_bytes(2,'big')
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
            result = bytes(mem[0x5000:0x5000+cpu.WordAt(base+8)])
            if hasattr(self, "observe"):
                self.observe(command, channel, aux, requested, data, cpu.y, result, mem)
            return result

        if '--release' in sys.argv:
            self.measure(call)
            return
        if '--recovery' in sys.argv:
            self.recovery(cpu,call)
            print('Recovery stack delta',entry-lowest)
            return
        if capacity or "--async" in sys.argv or "--binary" in sys.argv or "--stream" in sys.argv or "--raw-save" in sys.argv or "--raw" in sys.argv or '--bind' in sys.argv or '--saves' in sys.argv or '--reload' in sys.argv:
            self.saves(mem,call)
            print('Native write stack delta excluding SIOV',entry-lowest)
            return
        if '--edits' in sys.argv:
            self.edits(mem,call)
            print('Edit CIO stack delta',entry-lowest)
            return
        if bootstrap:
            call(3,b'Q:@system\x9b')
            call(12)
            call(3,b'Q:@catalog\x9b',expected=1 if bootstrap == 'read' else 135)
            if bootstrap == 'read':
                call(11,b'LIST DATABASES\x9b')
                call(7,length=1,expected=136)
                call(11,b'CREATE DATABASE scratch\x9b',expected=135)
                call(12)
            call(3,b'Q:scratch\x9b',expected=170)
            return
        if managed:
            for ch,loss in enumerate(('TT','TT','UU','UU','KK','KK'),1):
                call(3,b'Q:@catalog\x9b',channel=ch)
                self.drops = list(loss)
                file = self.directory/'fuji-probe.db'
                statement = 'CREATE DATABASE probe' if ch%2 else 'DROP DATABASE probe CONFIRM probe'
                call(11,statement.encode()+b'\x9b',channel=ch,expected=138)
                assert not self.drops
                before = len(self.calls)
                for prop,value in [(7,b'4'),(1,b'\\N')]:
                    base = 0x34a+16*ch
                    mem[base:base+2] = [4,prop]
                    call(69,b'Q:\x9b',channel=ch)
                    assert call(5,length=16,channel=ch)==value+b'\x9b'
                assert len(self.calls) == before
                call(12,expected=144,channel=ch)
                for _ in range(100):
                    if file.exists() == bool(ch%2):
                        break
                    time.sleep(.005)
                assert file.exists() == bool(ch%2)
            print('CREATE/DROP lost T/U/K',entry-lowest,''.join(self.calls))
            return
        if gates is not None:
            self.catalog_checks(mem,call)
            print('Gate', gates, 'stack delta excluding SIOV',entry-lowest)
            return
        if writes and confirmed:
            self.mutations(mem,call)
            print('Mutation stack delta excluding SIOV', entry-lowest, ''.join(self.calls))
            return
        if isinstance(self, NavigationHandler):
            if field_mode:
                self.fields(mem, call)
            if metadata:
                self.metadata(mem, call)
            self.traversal(mem, call)
            print('Navigation stack delta excluding SIOV', entry-lowest)
            return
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
        if not legacy_xex:
            for ch in range(1, 8):
                call(3, b'Q:BOOKS\x9b', channel=ch)
                call(11, f"SELECT {ch}".encode()+b'\x9b', channel=ch)
            call(3, b'Q:Books\x9b', expected=129)
            for ch in reversed(range(1, 8)):
                assert call(7, length=2, channel=ch) == bytes([48+ch,155])
                call(12, channel=ch)
            call(3, b'Q1:BOOKS\x9b')
            call(3, b'Q:Archive\x9b', channel=2)
            for ch in (1, 2):
                call(11, b"SELECT '" + bytes([64+ch])*225, channel=ch)
            call(13)
            assert mem[747] & 16 == 0
            for ch in (2, 1):
                call(11, b"'||replace(title,',','-') FROM books WHERE id=1\x9b", channel=ch)
            for count in (1, 222, 1, 1):
                for ch in (1, 2):
                    assert call(7, length=count, channel=ch) == bytes([64+ch])*count
            call(11, b'INVALID\x9b', expected=144)
            call(11, b'SELECT zeroblob(6000)\x9b', expected=144)
            assert call(5, length=60) == b'Da Vinci Code-The\x9b'
            call(12)
            assert call(5, length=60, channel=2) == b'MiXeD\x9b'
            call(12, channel=2)
            call(3, b'Q:books\x9b')
            call(3, b'Q:Books\x9b', channel=2)
            call(11, b"SELECT 'abc")
            call(11, b'SELECT 11', channel=2)
            mem[0x35a:0x35c] = [2,0]
            call(72, b'Q:\x9b')
            call(11, b'\x9b', channel=2)
            call(11, b'SELECT 22\x9b')
            assert call(5, length=8, channel=2) == b'11\x9b'
            assert call(5, length=8) == b'22\x9b'
            call(12)
            call(12, channel=2)
            # Both APPEND confirmations disappear during the switch to #2.
            call(3, b'Q:books\x9b')
            call(3, b'Q:Books\x9b', channel=2)
            call(11, b'SELECT 100')
            self.drop_append = 2
            call(11, b'SELECT 200\x9b', channel=2)
            assert self.drop_append == 0
            call(11, b'1\x9b', expected=144)
            assert call(5, length=8, channel=2) == b'200\x9b'
            call(12, channel=2)
            call(12, expected=144)
        print('ROM CIO block stack delta excluding SIOV', entry-lowest)

    def fields(self, mem, call):
        def xio(op, value=0, suffix=b'', error=1, length=None, ch=1):
            base = 0x34a+16*ch
            mem[base:base+2] = value.to_bytes(2,'little')
            call(op, b'Q:'+suffix+b'\x9b', expected=error, length=length, channel=ch)
            assert mem[base] == 12

        def read(n, expected=1, ch=1):
            return call(7, length=n, expected=expected, channel=ch)

        # Altirra BASIC sets the filename address but reuses ICBLL/H.
        call(3, b'Q:BOOKS\x9b', mode=33)
        call(11, b"SELECT 'Brown'\x9b")
        assert call(5, length=255) == b'Brown\x9b'
        assert mem[856:858] == [6,0]
        call(12, length='reuse')
        assert mem[856:858] == [0,0]
        call(3, b'Q:BOOKS\x9b', length='reuse', mode=32)
        call(11, b"SELECT 'X' AS Title\x9b")
        assert call(5, length=255) == b'X\x9b'
        assert mem[856:858] == [2,0]
        xio(66, 0, b'title', 132, 'reuse')
        call(13, length='reuse')
        assert mem[856:858] == [0,0]
        xio(66, 0, b'title', length='reuse')
        assert read(2) == b'X\x9b'
        call(12, length=0x1234)
        assert mem[856:858] == [0,0]

        call(3, b'Q:BOOKS\x9b', mode=33)
        xio(65, 1, error=171)
        call(11, b"SELECT 'abc' AS Title, 'XYZ' AS Price UNION ALL SELECT 'def','456'\x9b")
        assert read(1) == b'a'
        xio(66, 0, b'title')
        assert read(4) == b'abc\x9b'
        assert read(2) == b'bc'
        xio(67, 0, b'PRICE,#1')
        assert read(10, 144) == b'XYZ\x9babc\x9b'
        assert read(1) == b'\x9b'
        call(13)
        assert mem[747] & 192 == 64
        xio(65, 2)
        assert read(4) == b'XYZ\x9b'
        assert read(4) == b'XYZ\x9b'
        call(38)
        assert mem[0x35c] == 2
        xio(66, 0, b'"TITLE"')
        assert read(4) == b'def\x9b'
        assert read(8) == b'def\x9b456\x9b'
        xio(65, 1)
        assert read(4) == b'def\x9b'
        read(1,136)
        call(12)

        call(3, b'Q:Books\x9b')
        call(3, b'Q:Archive\x9b', mode=32, channel=2)
        call(11, b"SELECT title,7 FROM books\x9b", channel=2)
        call(11, b"SELECT 'a' AS Title,'b' AS TITLE\x9b")
        for label in (b'Title',b'TITLE',b'title',b'"title"'):
            xio(66, 0, label, 170)
        xio(67, 0, b'#2,#1')
        assert read(4) == b'b\x9ba\x9b'
        assert read(4) == b'a,b\x9b'
        xio(65, 1)
        assert read(2) == b'a\x9b'
        read(1,144)
        call(11, b"SELECT 'AbC' AS Title, 'xy' AS Author UNION ALL SELECT 'DEF','zz'\x9b")
        xio(67, 1, b'AUTHOR,#1')
        assert read(1) == b'x'
        xio(67, 0, b'title,TITLE', 144)
        xio(67, 1, b'#0', 171)
        xio(67, 1, b'#3', 171)
        xio(66, 0, b'nope', 170)
        xio(66, 0, b'#1', 132)
        xio(66, 0, b'"Title\\x00"', 132)
        xio(66, 0, b'Title', 132, 7)
        xio(66, 0, b'"'+b'a'*251+b'"', 132, 0)
        xio(65, 257, error=171)
        xio(65, 1)
        xio(65, 1, error=144)
        xio(64, 2, error=144)
        call(11, b'SELECT 3\x9b', expected=144)
        assert read(1) == b'x'
        xio(72, 2)
        xio(72, 2)
        assert read(1) == b'y'
        self.drops = list('TUY')
        xio(67, 0, b'#1,"Author"', length=0)
        assert read(7) == b'AbC\x9bxy\x9b'
        assert not self.drops
        assert read(5) == b',AbC\x9b'
        xio(64, 3)
        assert read(7) == b'zz,DEF\x9b'
        xio(67, 2)
        assert read(7) == b'DEF,zz\x9b'
        if not editing:
            xio(68, 3, error=146)
        xio(68, 2)
        call(11, b'Aut')
        xio(67, 1, b'title', ch=2)
        assert read(6, ch=2) == b'MiXeD\x9b'
        call(11, b'hor,#'+b'0'*300+b'1\x9b')
        call(11, b'BAD SQL\x9b', expected=144)
        assert read(7) == b'zz,DEF\x9b'
        xio(68, 1)
        call(11, b'#'+b'0'*4094+b'1\x9b')
        assert read(4) == b'DEF\x9b'
        xio(68, 1)
        call(11, b'#'+b'0'*4095+b'1\x9b', expected=144)
        xio(72, 2)
        xio(68, 1)
        call(11, b'BAD,\x9b', expected=170)
        xio(68, 2)
        call(11, b'X'*260)
        xio(72, 2)
        call(11, b"SELECT 'ok' AS [DELETE FROM Books]\x9b")
        xio(68, 1)
        call(11, b'"DELETE FROM Books"\x9b')
        assert read(3) == b'ok\x9b'
        assert read(3) == b'ok\x9b'
        call(11, b"SELECT printf('%0450d',1) AS Wide,42 AS Num\x9b")
        assert read(225) == b'0'*225
        xio(67, 0, b'wide,num')
        assert read(224) == b'0'*224
        call(13, channel=2)
        self.drops = ['Y']
        assert read(230) == b'0'*225+b'1\x9b42\x9b'
        self.drops = ['Y']
        assert read(229) == b'0'*224+b'1,42\x9b'
        call(12)
        call(12, channel=2)

        call(3, b'Q:books\x9b', mode=32)
        call(11, b"SELECT 1 WHERE 0\x9b")
        xio(67, 0, b'#1', 171)
        read(1,136)
        call(11, b"SELECT NULL,'','0',0,x'',x'9b',9007199254740993,1.0000000000000002,"
                 b"cast(x'c29b00090a0d2c225c' AS TEXT)\x9b")
        data = b'\x9b'.join([b'\\N',b'',b'0',b'0',b'\\B',b'\\B9B',b'9007199254740993',
                            b'1.0000000000000002',b'\\xC2\\x9B\\x00\\t\\n\\r,"\\\\',b''])
        assert read(len(data)) == data
        call(11, b"SELECT 'xyz' AS A, 99 AS B\x9b")
        call(11, b'SELECT zeroblob(4096)\x9b', expected=144)
        xio(66, 1, b'a')
        assert read(4) == b'xyz\x9b'
        xio(68, 1)
        call(11, b'"b"\x9b')
        assert read(3) == b'99\x9b'
        read(1,144)
        xio(68, 2)
        call(11, b'A')
        call(12)
        call(3, b'Q:books\x9b', mode=35)
        call(11, b"SELECT 1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16\x9b")
        cols = b','.join(f'#{i}'.encode() for i in range(16,0,-1))
        xio(67, 1, cols)
        xio(67, 1, cols+b',#1', 144)
        assert read(3) == b'16\x9b'
        xio(67, 1, b'#1,#2')
        assert read(4) == b'1\x9b2\x9b'
        call(12)

        call(3, b'Q:books\x9b', mode=33)
        call(11, b"SELECT 'aa' AS First, 'bb' AS Last UNION ALL SELECT 'cc','dd'\x9b")
        assert read(6) == b'aa\x9bbb\x9b'
        xio(67, 1, b'last,first')
        assert read(1) == b'd'
        xio(66, 0, b'first')
        self.drops = ['Y','Y']
        read(1,138)
        assert read(3) == b'cc\x9b'
        assert read(5) == b'd\x9bcc\x9b'
        call(13)
        assert mem[747] == 215
        xio(66, 0, b'last')
        call(13)
        assert mem[747] & 18 == 0
        assert read(3) == b'dd\x9b'
        call(13)
        assert mem[747] == 215
        mem[0x35c:0x35f] = [1,0,0]
        call(37)
        assert read(6) == b'bb\x9baa\x9b'
        call(12)

    def catalog_checks(self, mem, call):
        def console(op, text='', handle=0, state=2):
            status = loopback.sio(121, ord('I'), 0, 32)
            body = text.encode()
            if op == 'X':
                body = struct.pack('<BH',0,len(body))+body
            request = status[4:12]+struct.pack('<HcH',int.from_bytes(status[12:14],'little')+1,op.encode(),handle)+body
            loopback.sio(121,ord('Q'),len(request),len(request),request)
            for _ in range(100):
                time.sleep(.003)
                status = loopback.sio(121,ord('I'),0,32)
                if status[2] != 1:
                    break
            assert status[2] == state, (op,text,status)
            return int.from_bytes(status[14:16],'little')

        def sql(statement, ch=1, error=1):
            call(11,statement.encode()+b'\x9b',expected=error,channel=ch)

        def meta(category, prop, value, suffix='', ch=1, error=1):
            base = 0x34a+16*ch
            mem[base:base+2] = [category,prop]
            call(69,b'Q:'+suffix.encode()+b'\x9b',channel=ch,expected=error)
            if error == 1:
                for item in str(value).split('|'):
                    actual = call(5,length=255,channel=ch)
                    assert actual == item.encode()+b'\x9b', (category,prop,actual,item)

        console('C','work')
        call(3,b'Q:@system\x9b',channel=4)
        meta(7,6,0,ch=4)
        meta(7,12,'\\N',ch=4)
        meta(8,6,'3|4|0|1|2','s=1,n=3',4)
        meta(8,1,0,'f=19',4)
        meta(8,1,1,'f=0',4)
        meta(8,1,0,'f=999',4)
        meta(8,6,None,'n=33',4,132)
        sql('LIST DATABASES',4,146)
        call(3,b'Q:@catalog\x9b')
        admin, writes_allowed = gates & 1, gates & 2
        meta(6,6,int(not admin))
        sql('CREATE DATABASE mail',error=1 if admin else 135)
        sql('LIST DATABASES')
        meta(1,1,4 if admin else 3)
        meta(7,6,1,ch=4)
        call(3,b'Q:work\x9b',channel=2)
        meta(6,6,int(not writes_allowed),ch=2)
        sql('CREATE TABLE t(id INTEGER)',2,1 if writes_allowed else 135)
        sql("SELECT 'abc'",2)
        assert call(7,length=1,channel=2)==b'a'
        meta(7,6,2,ch=4)
        meta(7,12,16,ch=2)
        assert call(5,length=8,channel=2)==b'bc\x9b'
        call(3,b'Q:Work\x9b',channel=3,mode=2)
        sql('CREATE TABLE denied(v)',3,135)
        if writes_allowed:
            sql('BEGIN',2)
        console('K','work',state=3)
        call(12,channel=2)
        console('K','work',state=3)
        call(12,channel=3)
        meta(7,6,1,ch=4)
        console('K','work')
        if admin:
            console('U','mail')
            sql('DROP DATABASE MAIL CONFIRM mail',error=144)
            handle = console('X','SELECT 99')
            console('U','demo')
            sql('DROP DATABASE mail CONFIRM MAIL',error=144)
            console('D',handle=handle)
            sql('DROP DATABASE mail CONFIRM mail')
            meta(1,1,4)
            sql('LIST DATABASES')
            meta(1,1,2)
            for text in ['CREATE DATABASE ../a','LIST DATABASES;', 'DROP DATABASE books',
                         'CREATE DATABASE a DROP DATABASE b','DROP DATABASE a CONFIRM b']:
                sql(text,error=144)
            for alias in ['books','archive','demo']:
                sql('CREATE DATABASE '+alias,error=135)
        call(12)
        meta(7,6,0,ch=4)
        call(12,channel=4)
        call(3,b'Q:@catalog\x9b',mode=2)
        sql('CREATE DATABASE mail',error=135)
        call(12)
        call(3,b'Q:books\x9b')
        meta(6,6,1)
        call(12)

    def saves(self, mem, call):
        end = b'\x9b'

        def xio(op,a=0,b=0,suffix=b'',error=1,ch=1):
            base = 0x34a+16*ch
            mem[base:base+2] = [a,b]
            call(op,b'Q:'+suffix+end,expected=error,channel=ch)

        def meta(a,b,want,suffix=b'',ch=1):
            xio(69,a,b,suffix,ch=ch)
            actual = call(5,length=255,channel=ch)
            assert actual == str(want).encode()+end, (a,b,want,actual)

        def put(text,ch=1):
            call(11,text.encode()+end,channel=ch)

        def edit(value,column=1,ch=1):
            xio(75,column,ch=ch)
            put(value,ch)

        call(3,b'Q:books'+end,mode=16)
        call(3,b'Q:books'+end,mode=2,channel=2)
        if '--async' in sys.argv:
            mem[17] = 255
            xio(70,2,4)
            meta(8,1,1,b'f=41')
            meta(8,1,1,b'f=42')
            xio(70,2,6,ch=2)
            if '--cancel' in sys.argv:
                meta(8,1,1,b'f=43')
                start = len(self.calls)
                xio(72,1)
                xio(72,1,1,error=132)
                xio(72,1,suffix=b'x',error=132)
                assert len(self.calls) == start
                put("SELECT 'keep'")
                xio(73)
                assert call(7,length=1) == b'k'
                # A locked peer holds the serialized worker until both submissions and K2.
                for flags,observe in [(4,'status'), (4,'wait'), (20,'wait')]:
                    xio(70,2,flags)
                    xio(74,1,1)
                    put('1')
                    with sqlite3.connect(self.fixture) as lock:
                        lock.execute('BEGIN EXCLUSIVE')
                        put('SELECT count(*) FROM books',2)
                        put('UPDATE books SET price=price+1 WHERE id=?')
                        start = len(self.calls)
                        t0 = time.perf_counter()
                        xio(72,1)
                        t1 = time.perf_counter()
                        assert self.calls[start:] == ['K']
                        self.drops = list('KK')
                        xio(72,1,error=138)
                        xio(72,1)
                        assert self.calls[start:] == list('KKKK')
                        xio(71,1,error=144)
                    xio(73,ch=2)
                    assert call(5,length=8,channel=2) == b'100'+end
                    call(7,length=1,expected=144)
                    if observe=='wait':
                        xio(73,error=1 if flags & 16 else 144)
                    call(13)
                    assert mem[746] == 4,mem[746:750]
                    print('Cancel receipt / observation ms',round((t1-t0)*1000,2),
                          round((time.perf_counter()-t0)*1000,2))
                    start = len(self.calls)
                    xio(72,1)
                    xio(73)
                    assert len(self.calls)==start
                    call(13)
                    assert mem[746]==4
                    for prop,want in [(7,3),(1,0),(2,r'\N'),(3,r'\N'),(4,0),(6,r'\N'),
                                      (10,'UPDATE books SET price=price+1 WHERE id=?')]:
                        meta(4,prop,want)
                    for prop,want in [(1,'CANCELLED'),(2,144),(4,r'\N'),(5,r'\N')]:
                        meta(5,prop,want,b'd=2')
                    meta(6,4,0)
                assert call(5,length=8)==b'eep'+end
                xio(70,2,4)
                put('SELECT 1')
                # Read U directly to force completion before the handler sends K2.
                for _ in range(100):
                    if loopback.sio(121,ord('U'),1,64)[30]!=1:
                        break
                else:
                    raise AssertionError('No terminal U')
                self.drops=['K']
                self.loss_status=128
                xio(72,1,error=128)
                self.drops=['U']
                xio(73,error=128)
                self.loss_status=138
                xio(72,1)
                xio(73)
                assert call(5,length=8)==b'1'+end
                call(11,b'SELECT ')
                xio(72,1,error=144)
                xio(72,2)
                put("SELECT title FROM books WHERE id=1")
                xio(73)
                for action in (74,75,81,85,69):
                    if action == 85:
                        xio(85,1,4,b'#1')
                    elif action == 69:
                        xio(69,4,7)
                    else:
                        xio(action,1,3 if action==74 else 0)
                    start = len(self.calls)
                    xio(72,1,error=144)
                    assert len(self.calls)==start
                    xio(72,2)
                # Retain the projection and exact
                # delivered byte across eviction, dirty edits and a future binding.
                for flags in (5,12,36):
                    xio(70,2,flags)
                    xio(74,1,1)
                    put('1')
                    origin = 'SELECT id,title FROM books WHERE id=?'
                    put(origin)
                    xio(73)
                    xio(67,1,suffix=b'#2')
                    edit('held')
                    row = b'\x01\x00\x03\x04\0\0\0held' if flags & 8 else b'held'+end
                    assert call(7,length=2)==row[:2]
                    xio(74,1,1)
                    put('2')
                    with sqlite3.connect(self.fixture) as lock:
                        lock.execute('BEGIN EXCLUSIVE')
                        put('SELECT count(*) FROM books',2)
                        put('SELECT title FROM books WHERE id=?')
                        xio(72,1)
                    xio(73,ch=2)
                    call(13)
                    assert mem[746]==4 and mem[747]&8,mem[746:750]
                    meta(1,12,origin)
                    assert call(7,length=len(row)-2)==row[2:]
                    xio(77,3)
                    xio(80)
                    xio(70,2,4)
                    assert b'Da Vinci' in call(5,length=80)
                # SQLite cannot finish this read until we release the file lock.
                with sqlite3.connect(self.fixture) as lock:
                    lock.execute('BEGIN EXCLUSIVE')
                    put('SELECT price FROM books WHERE id=1')
                    call(13)
                    assert mem[746]==1
                    start = len(self.calls)
                    t0 = time.perf_counter()
                    xio(72,1)
                    t1 = time.perf_counter()
                xio(73,error=144)
                print('Busy read receipt / WAIT ms',round((t1-t0)*1000,2),
                      round((time.perf_counter()-t0)*1000,2),''.join(self.calls[start:]))
                meta(4,7,3)
                for mode in (0,4):
                    call(3,b'Q:books'+end,channel=3,mode=mode)
                    if not mode:
                        xio(72,1,ch=3,error=146)
                    else:
                        put('BEGIN',3)
                        xio(73,ch=3)
                        put('UPDATE books SET price=price+1 WHERE id=1',3)
                        xio(73,ch=3)
                        put('SELECT bad FROM books',3)
                        start=len(self.calls)
                    call(12,channel=3)
                    if mode:
                        assert self.calls[start:][:2]==['K','U']
            # Hold SQLite independently of the bus. Observe both slots before release.
            with sqlite3.connect(self.fixture) as lock:
                lock.execute('BEGIN EXCLUSIVE')
                t0 = time.perf_counter()
                put('SELECT COUNT(*) FROM books')
                t1 = time.perf_counter()
                put('SELECT COUNT(*) FROM authors',2)
                for ch in (1,2):
                    call(13,channel=ch)
                    assert mem[746:750] == [1,0,0,0],mem[746:750]
                t2 = time.perf_counter()
            xio(73)
            xio(73,ch=2)
            assert call(5,length=8)==b'100'+end
            assert call(5,length=8,channel=2)==b'60'+end
            print('Locked submit / both busy ms',round((t1-t0)*1000,2),round((t2-t0)*1000,2))
            put('SELECT 2',2)
            start = len(self.calls)
            put("SELECT 'abc'")
            assert self.calls[start:] == ['T']
            self.gate = True
            call(13)
            assert mem[746:750] == [1,0,0,0]
            call(7,length=1,expected=144)
            for pal in (0,1):
                mem[98] = pal
                for n in (1,17,1000,65535):
                    mem[19:21] = [255,254]
                    start = len(self.calls)
                    xio(73,n%256,n//256,error=138)
                    ticks = (mem[19]*256+mem[20]+2)%65536
                    deadline = (n*(50 if pal else 60)+999)//1000
                    assert deadline <= ticks <= deadline+4,(ticks,deadline)
                    assert 1 <= len(self.calls)-start <= deadline
                    print('WAIT',pal,n,'ticks',ticks,'polls',len(self.calls)-start)
            mem[98] = 0
            mem[17] = 0
            xio(73,error=128)
            self.gate = False
            start = len(self.calls)
            call(11,b'X',expected=144)
            for op in (38,65,69,70,71,72,74,75,78,80):
                xio(op,error=144)
            assert len(self.calls) == start
            xio(73,ch=2)
            assert call(5,length=8,channel=2)==b'2'+end
            self.drops=list('UU')
            xio(73,error=138)
            self.drops=list('K')
            xio(73)
            xio(73)
            assert call(7,length=1)==b'a'
            put('SELECT bad FROM books')
            call(7,length=1,expected=144)
            call(13)
            assert mem[746]==3,mem[746:750]
            assert call(7,length=1)==b'b'
            put('SELECT bad FROM books')
            xio(73,error=144)
            xio(70,2,20)
            put('SELECT bad FROM books')
            xio(73)
            xio(70,2,16)
            assert call(5,length=8)==b'c'+end
            xio(70,2,4)
            self.drops=list('T')
            put('UPDATE books SET price=price+1 WHERE id=1')
            call(7,length=1,expected=144)
            xio(73)
            put('SELECT 9')
            assert call(5,length=8)==b'9'+end
            def execute(text):
                put(text)
                xio(73)
            for name in (b'@catalog',b'@system',b'@errors'):
                call(3,b'Q:'+name+end,mode=4,expected=146,channel=3)
            for flags in range(4,64):
                if not flags & 4:
                    continue
                invalid = (flags & 40) == 40
                call(3,b'Q:books'+end,mode=flags,expected=146 if invalid else 1,channel=3)
                if invalid:
                    continue
                put('SELECT 1',3)
                if flags & 8:
                    call(5,length=8,channel=3,expected=146)
                    assert call(7,length=2,channel=3)==bytes([1,0])
                else:
                    xio(73,ch=3)
                    assert call(5,length=8,channel=3)==b'1'+end
                call(12,channel=3)
            xio(73,suffix=b'x',error=132)
            call(11,b'SELECT ')
            xio(73,error=144)
            put('1 WHERE 0')
            call(5,length=8,expected=136)
            execute('CREATE TABLE tasks(id INTEGER PRIMARY KEY,v INTEGER)')
            execute('BEGIN')
            xio(74,1,1)
            put('7')
            self.drops=list('T')
            execute('INSERT INTO tasks(v) VALUES(?)')
            meta(4,2,1)
            meta(4,3,1)
            meta(6,4,1)
            for n in (0,1):
                put('SELECT COUNT(*) FROM tasks',2)
                xio(73,ch=2)
                assert call(5,length=8,channel=2)==str(n).encode()+end
                if not n:
                    execute('COMMIT')
            execute('BEGIN')
            execute('UPDATE tasks SET v=100')
            execute('ROLLBACK')
            execute('SELECT v FROM tasks')
            edit('8')
            put('SELECT 42')
            call(13,expected=144)
            meta(5,1,'DIRTY',b'd=1')
            meta(4,10,'SELECT v FROM tasks')
            xio(78)
            xio(80)
            assert call(5,length=8)==b'8'+end
            put('SELECT ?')
            xio(73,error=144)
            meta(5,1,'PARAM',b'd=1')
            for ch,loss in [(3,'TT'),(4,'KK'),(5,'stale')]:
                call(3,b'Q:books'+end,mode=4,channel=ch)
                self.stale_status = loss=='stale'
                self.drops = [] if self.stale_status else list(loss)
                if loss=='TT':
                    call(11,b'SELECT 1'+end,channel=ch,expected=138)
                else:
                    put('SELECT 1',ch)
                    xio(73,ch=ch,error=144 if self.stale_status else 138)
                meta(4,7,4,ch=ch)
                call(12,channel=ch,expected=144)
            if '--cancel' in sys.argv:
                for ch,damage in [(6,(34,1)),(7,(60,2))]:
                    call(3,b'Q:books'+end,channel=ch,mode=4)
                    put('SELECT 1',ch)
                    self.bad_cancel = damage
                    start = len(self.calls)
                    xio(73,ch=ch,error=144)
                    assert 'K' not in self.calls[start:]
                    meta(4,7,4,ch=ch)
                    call(12,channel=ch,expected=144)
            put('SELECT 1')
            if '--cancel' in sys.argv:
                self.drops = ['K']
                self.loss_status = 128
                start = len(self.calls)
                call(12,expected=128)
                assert self.calls[start:]==['K']
                self.loss_status = 138
                put('SELECT 1',2)
                self.drops = list('KK')
            else:
                call(12)
            call(12,channel=2)
            print('Async SIO calls',len(self.calls))
            return
        if self.loss_op:
            for ch,loss in [(3,'TT'),(4,'UU'),(5,'KK'),(6,'stale')]:
                call(3,b'Q:books'+end,mode=16,channel=ch)
                put(f'SELECT price FROM books WHERE id={ch}',ch)
                if self.loss_op != 80:
                    edit(str(self.loss_op+ch),ch=ch)
                self.stale_status = loss == 'stale'
                self.drops = [] if self.stale_status else list(loss)
                xio(self.loss_op,error=144 if loss == 'stale' else 138,ch=ch)
                assert not self.drops
                before = len(self.calls)
                meta(4,7,4,ch=ch)
                meta(4,1,r'\N',ch=ch)
                call(12,channel=ch,expected=144)
                assert len(self.calls) == before
                meta(6,6,1,ch=2)
            call(12,channel=2)
            call(12)
            print('Lost T/U/K and stale reply',self.loss_op)
            return

        if '--raw' in sys.argv:
            def status(n, flags):
                call(13)
                assert mem[746:750] == [2, flags+4, n%256, n//256], mem[746:750]

            put("SELECT 'a,\"b',data,NULL,'',X'',7,1.25 FROM raw_test")
            assert call(7,length=4)==b'"a,"'
            for i,err in [(0,171),(8,171),(6,146),(7,146)]:
                xio(81,i,error=err)
            self.drops = list('TU')
            xio(81,2)
            assert not self.drops
            call(5,length=10,expected=146)
            status(0,0)
            for a,b,v in [(3,3,2),(3,7,'BLOB'),(3,9,0),(3,10,512),(3,12,512),(3,17,0),(6,5,0)]:
                meta(a,b,v)
            for op in (64,71,74,75,78,80,81):
                xio(op,1,error=144)
            call(11,b'SELECT 1'+end,expected=144)
            data = bytes(range(256))*2
            xio(82,error=132)
            self.drops = ['Y']
            assert call(7,length=1)==data[:1]
            xio(82,0,1)
            status(256,0)
            assert call(7,length=2)==data[1:3]
            status(254,0)
            xio(84)
            assert call(5,length=10)==b'3'+end
            meta(4,7,1)
            call(38)
            assert mem[860:863]==[1,0,0]
            for path in (b'Q:', b'Q1:'):
                before = len(self.calls)
                for op in (78,79,80,64,65,67,68,70,71,73,74,75,76,77,81,85,86,88):
                    mem[858:860] = [0,0]
                    call(op,path+end,expected=144)
                assert len(self.calls)==before
                status(254,0)
                xio(84)
                assert call(5,length=10)==b'3'+end
                meta(4,7,1)
            xio(87,1,error=144)
            xio(87,0,1,error=132)
            xio(87,suffix=b'x',error=132)
            assert call(7,length=1)==data[3:4]
            xio(83,suffix=b'1')
            xio(82,0,1)
            xio(82,1,error=144)
            for bad in (b'',b'-1',b'1 ',b'4294967296',b'1x',b'+1'):
                xio(83,suffix=bad,error=132)
            xio(83,suffix=b'513',error=171)
            xio(84)
            xio(87,error=144)
            assert call(7,length=8,expected=144)==b'1'+end
            status(256,0)
            assert call(7,length=257,expected=144)==data[1:257]
            meta(3,12,255)
            meta(3,17,257)
            xio(82,0,1)
            status(255,1)
            assert call(7,length=256,expected=136)==data[257:]
            status(0,65)
            for _ in range(2):
                xio(82,1)
                status(0,65)
                call(7,length=1,expected=136)
            for n in (1,224,225,256,448,512,65535):
                xio(83,suffix=b'0')
                xio(82,n%256,n//256)
                status(min(n,512),int(n>=512))
                assert call(7,length=min(n,512))==data[:n]
                status(0,65 if n>=512 else 0)
            for n in (512,224,223,225,511):
                xio(83,suffix=str(n).encode())
                meta(3,13,int(n==512))
                assert call(7,length=513,expected=136)==data[n:]
            xio(87)
            assert call(7,length=4)==b'"b",'
            for i,t in [(3,'NULL'),(4,'TEXT'),(5,'BLOB')]:
                xio(81,i)
                status(0,65)
                meta(3,7,t)
                meta(3,9,int(i==3))
                xio(82,1)
                status(0,65)
                xio(87)
            put('SELECT big FROM raw_test')
            xio(81,1)
            xio(82,0,16)
            status(4096,1)
            assert call(7,length=1)==b'A'
            status(4095,1)
            xio(74,1,4,ch=2)
            call(11,struct.pack('<I',8)+bytes.fromhex('00C29BFF0D0A095C'),channel=2)
            put("SELECT CAST(? AS TEXT)",2)
            xio(81,1,ch=2)
            assert call(7,length=8,channel=2)==bytes.fromhex('00C29BFF0D0A095C')
            xio(84)
            xio(72,2)
            status(4095,1)
            before = len(self.calls)
            assert call(7,length=4095)==b'A'*4095
            print('4095 bytes', ''.join(self.calls[before:]))
            xio(72,2)
            assert call(7,length=3)==b'AAA'
            for feature in (35,36,37,38,46):
                meta(8,1,int(feature!=35 or binary_rows),f'f={feature}'.encode())
            # Project, partially consume a field, then read its edited value.
            xio(70,2,34)
            put("SELECT 'other' AS x,'first' AS y")
            xio(67,1,suffix=b'#2,#1')
            edit('changed')
            assert call(7,length=2)==b'ch'
            xio(81,1)
            meta(3,5,'y')
            meta(3,10,5,b'c=2')
            assert call(7,length=7)==b'changed'
            xio(87)
            assert call(5,length=16)==b'anged'+end
            xio(77,3)
            xio(67,2)
            xio(70,2,3)
            put("SELECT 'a' UNION ALL SELECT 'b'")
            assert call(5,length=4)==b'a'+end
            xio(74,1,3)
            put('future')
            xio(81,1)
            meta(1,2,2)
            xio(80,error=144)
            assert call(7,length=1)==b'b'
            xio(87)
            xio(75,1,error=171)
            assert call(5,length=4)==b'b'+end
            xio(81,1,error=171)
            put('SELECT ?')
            assert call(5,length=16)==b'future'+end
            xio(74,1,3)
            xio(81,1,error=144)
            xio(72,2)
            xio(81,1,error=171)
            put("SELECT 'parked'")
            assert call(7,length=2)==b'pa'
            xio(81,1)
            xio(84)
            xio(78,error=144)
            xio(72,2)
            assert call(7,length=1)==b'p'
            xio(72,2)
            assert call(7,length=2)==b'rk'
            # Lose both Y replies after a partial transfer, then resume by count.
            put('SELECT data FROM raw_test')
            xio(81,1)
            assert call(7,length=2)==data[:2]
            self.drops = list('YY')
            assert call(7,length=300,expected=138)==data[2:224]
            assert call(7,length=2)==data[224:226]
            self.loss_status = 128
            self.drops = ['Y']
            assert call(7,length=260,expected=128)==data[226:448]
            self.loss_status = 138
            meta(3,17,448)
            assert call(7,length=1)==data[448:449]
            self.stale = self.last_page
            xio(83,suffix=b'0')
            call(7,length=1,expected=144)
            call(7,length=1,expected=144)
            meta(3,13,1,ch=2)
            call(12,channel=2)
            call(12,expected=144)
            return
        if capacity:
            rows, columns = capacity
            for ch in (1,2):
                for key,limit in enumerate((rows,columns,4096,8192),1):
                    meta(7,key,limit,ch=ch)
            meta(7,17,16)
            xio(74,17,1,error=171)
            xio(70,2,0)
            put("SELECT 'abc'")
            assert call(7,length=1)==b'a'
            for sql in ('SELECT '+','.join(['1']*(columns+1)),
                        f'SELECT v FROM tall ORDER BY id LIMIT {rows+1}'):
                call(11,sql.encode()+end,expected=144)
                meta(1,1,1)
            assert call(5,length=8)==b'bc'+end
            if columns == 32:
                middle = [f'{n} AS c{n}' for n in range(2,31)]
                put("SELECT X'009BFF',"+','.join(['0']*31))
                xio(81,1)
                assert call(7,length=3)==bytes((0,155,255))
                xio(87)
                middle[0:4] = ['NULL AS dup','2 AS DUP','1.5 AS c4','b.price+1 AS c5']
                sql = ('SELECT b.id,'+','.join(middle)+',a.first_name,b.title FROM books b '
                       'JOIN authors a ON b.author=a.id WHERE b.id=1')
                put(sql)
                meta(3,1,32)
                meta(3,5,'title',b'c=32')
                meta(3,16,1,b'c=32')
                meta(3,16,0,b'c=5')
                xio(69,3,2,b's=31,n=2')
                for item in ('2','0','first_name','title'):
                    assert call(5,length=64)==item.encode()+end
                xio(66,0,0,b'dup',170)
                xio(67,1,0,b'TITLE,#31')
                assert call(5,length=100)==b'"Da Vinci Code,The",Dan'+end
                xio(70,2,32)
                assert call(5,length=100)==b'Da Vinci Code,The'+end
                xio(67,2)
                xio(70,2,8)
                assert call(7,length=2)==struct.pack('<H',32)
                for i in range(1,33):
                    tag,n = struct.unpack('<BI',call(7,length=5))
                    data = call(7,length=n) if n else b''
                    if i in (2,3,32):
                        assert (tag,data)=={2:(0,b''),3:(1,struct.pack('<q',2)),32:(3,b'Da Vinci Code,The')}[i]
                xio(76,0,0,b','.join(f'#{i}'.encode() for i in range(1,18)),144)
                xio(72,2)
                xio(76,0,0,b'#31,#32')
                put('Daniel')
                put('Revised')
                xio(77,1,0,b'#32')
                edit('New',32)
                xio(79)
                xio(80)
                xio(81,32)
                assert call(7,length=3)==b'New'
                xio(87)
                xio(70,2,0)
            started = time.monotonic()
            put(f'SELECT v FROM tall ORDER BY id LIMIT {rows}')
            print('Materialize',rows,time.monotonic()-started,flush=True)
            meta(1,1,rows)
            xio(69,7,19,ch=2)
            print('Pool with two channels',call(5,length=32,channel=2))
            fd = Path(f'/proc/{self.pid}/fd')
            def spools():
                return sorted((f.stat().st_size,f.stat().st_blocks*512) for f in fd.iterdir()
                              if os.readlink(f).endswith(' (deleted)'))
            if fd.exists():
                print('Anonymous files (logical, allocated)',spools())
            if rows == 32768:
                put("SELECT 'abcdefghijkl' FROM tall LIMIT 32768",2)
                xio(69,7,19,ch=2)
                print('Two snapshots',call(5,length=32,channel=2))
                if fd.exists():
                    print('With peer',spools())
                xio(80,error=144)
                meta(1,1,rows)
                assert call(5,length=4)==b'x'+end
                assert call(5,length=16,channel=2)==b'abcdefghijkl'+end
                call(12,channel=2)
                call(3,b'Q:books'+end,mode=2,channel=2)
            for n in ([4096,4097,32767,32768] if rows==32768 else [rows]):
                mem[860:863] = [n%256,n//256%128,n//32768]
                before = len(self.calls)
                call(37)
                assert call(5,length=4)==(b'z' if n==32768 else b'x')+end
                call(38)
                assert mem[860:863]==[n%256,n//256%128,n//32768]
                print('POINT, INPUT, NOTE',n,''.join(self.calls[before:]))
            xio(64,6,0,str(rows+1).encode(),171)
            xio(64,6,0,str(rows).encode())
            xio(81,1)
            assert call(7,length=1)==(b'z' if rows==32768 else b'x')
            xio(87)
            edit('y')
            xio(77,3)
            edit('q')
            xio(78)
            xio(80)
            xio(70,2,1)
            xio(64,6,0,str(rows-1).encode())
            assert call(5,length=4)==b'x'+end
            assert call(5,length=4)==b'q'+end
            call(7,length=1,expected=136)
            call(7,length=1,expected=136)
            call(38)
            assert mem[860:863]==[rows%256,rows//256%128,rows//32768]
            call(12)
            meta(7,19,40960,ch=2)
            call(12,channel=2)
            if fd.exists():
                print('After close',spools())
            return

        if '--binary' in sys.argv:
            def get(n, error=1):
                return call(7,length=n,expected=error)

            def decode():
                # CIO needs at most one header or a bounded payload chunk.
                count, = struct.unpack('<H',get(2))
                values = []
                for _ in range(count):
                    tag,n = struct.unpack('<BI',get(5))
                    assert tag <= 4 and n <= 4096
                    data = b''.join(get(min(224,n-i)) for i in range(0,n,224))
                    values.append((tag,data))
                return values

            def status(n,mask=0):
                call(13)
                assert mem[747]&192 == mask and mem[748:750]==[n%256,n//256],mem[746:750]

            for flags in (40,64,128):
                call(3,b'Q:books'+end,mode=flags,channel=3,expected=146)
            for name in (b'@catalog',b'@errors',b'@system'):
                call(3,b'Q:'+name+end,mode=8,channel=3,expected=146)
            call(3,b'Q:@system'+end,channel=3)
            xio(70,2,8,error=146,ch=3)
            call(12,channel=3)
            xio(70,2,24)
            meta(8,1,1,b'f=35')
            sql = "SELECT NULL,-1,1.5,'1984',X'009BFF'"
            golden = bytes.fromhex('0500 0000000000 0108000000 ffffffffffffffff '
                                   '0208000000 000000000000f83f 0304000000 31393834 0403000000 009bff')
            put(sql)
            call(5,length=100,expected=146)
            status(0)
            meta(2,3,50)
            self.drops = ['Y']
            assert get(1)==golden[:1] and not self.drops
            meta(3,17,0)
            meta(3,12,5)
            xio(70,1)
            assert call(5,length=8)==b'24'+end
            assert get(3)==golden[1:4]
            meta(3,17,2)
            meta(3,3,1)
            meta(3,11,5)
            xio(70,2,24)
            xio(70,2,56,error=146)
            xio(67,0,0,b'#4,#2')
            assert call(5,length=20)==b'1984'+end
            xio(72,2)
            assert get(3)==golden[4:7]
            meta(3,3,2)
            meta(3,17,0)
            status(0)
            meta(3,13,0)
            assert get(6)==golden[7:13]
            meta(3,17,6)
            xio(81,5)
            assert get(1)==b'\0'
            before = len(self.calls)
            for op in (64,65,66,67,68,70,71,73,74,75,76,77,78,79,80,81,85,86,88):
                xio(op,error=144)
            assert len(self.calls)==before
            xio(72,2)
            put("SELECT 'other'",2)
            assert call(5,length=8,channel=2)==b'other'+end
            assert get(36)==golden[13:-1]
            status(1)
            assert get(2,144)==golden[-1:]
            status(0,192)
            meta(3,13,1)
            meta(2,7,1)
            xio(67,1,0,b'#5,#1,#4')
            assert decode()==[(4,b'\0\x9b\xff'),(0,b''),(3,b'1984')]
            xio(67,2)
            assert get(50)==golden
            put("SELECT -9223372036854775808,9223372036854775807,-0.0,1.5,-1.5,"
                "5e-324,1.7976931348623157e308,1.0000000000000002,'',X'',"
                "CAST(X'009BFF2C22C3A9' AS TEXT)")
            assert decode()==[(1,struct.pack('<q',v)) for v in (-2**63,2**63-1)]+[
                (2,struct.pack('<d',v)) for v in (-0.,1.5,-1.5,5e-324,1.7976931348623157e308,
                                                   1.0000000000000002)]+[
                (3,b''),(4,b''),(3,bytes.fromhex('009bff2c22c3a9'))]
            for n in (1,224,225,256,448,512):
                put('SELECT zeroblob(215),zeroblob(1024)')
                row = struct.pack('<HBI215xBI1024x',2,4,215,4,1024)
                start = len(self.calls)
                started = time.monotonic()
                for i in range(0,len(row),n):
                    assert get(min(n,len(row)-i))==row[i:i+n]
                elapsed = time.monotonic()-started
                assert self.calls[start:].count('Y')==6
                print('Typed CIO block',n,'six Y pages, bytes/s',round(len(row)/elapsed))
            put('SELECT zeroblob(217)')
            assert get(224)==struct.pack('<HBI217x',1,4,217)
            put('SELECT 1 WHERE 0')
            get(1,136)
            xio(70,2,25)
            put("SELECT 'a' UNION ALL SELECT 'b'")
            a = struct.pack('<HBIc',1,3,1,b'a')
            b = a[:-1]+b'b'
            assert get(17,136)==a+b
            get(1,136)
            xio(70,2,24)
            get(1,136)
            mem[860:863] = [1,0,0]
            call(37)
            assert get(8)==a
            call(38)
            assert mem[860:863]==[1,0,0]
            xio(70,2,25)
            assert get(8)==a
            xio(70,2,16)
            assert call(5,length=4)==b'b'+end
            xio(70,2,24)
            put("SELECT 'abc' AS v,'abc' AS v")
            assert get(1)==b'\2'
            xio(66,0,0,b'v',170)
            xio(66,0,0,b'#1',132)
            edit('abc')
            assert get(1)==b'\0'
            edit('xyz')
            assert decode()==[(3,b'xyz'),(3,b'abc')]
            xio(77,3)
            assert decode()==[(3,b'abc'),(3,b'abc')]
            put("SELECT zeroblob(1) AS b UNION ALL SELECT zeroblob(4096)")
            xio(70,2,16)
            prefix = get(1)
            xio(64,3,error=144)
            xio(72,2)
            assert prefix+call(5,length=16)==b"\\B00"+end
            xio(70,2,24)
            xio(64,3)
            xio(66,0,0,b'b',144)
            xio(72,2)
            assert decode()==[(4,bytes(4096))]
            xio(74,1,1)
            put('1')
            put('SELECT b.title FROM books b JOIN authors a ON a.id=b.author WHERE b.id=?')
            original = decode()
            xio(85,1,4,b'#1')
            before = len(self.calls)
            for op in (64,65,66,67,68,69,70,71,73,74,75,76,77,78,79,80,81,82,83,84,85,88):
                xio(op,error=144)
            assert len(self.calls)==before
            data = bytes(range(256))*16
            xio(86,0,16)
            for i in range(0,len(data),512):
                call(11,data[i:i+512])
            xio(87)
            assert get(3)==b'\1\0\4'
            xio(70,2,16,error=144)
            xio(72,2)
            assert get(4)==struct.pack('<I',4096)
            xio(81,1)
            for i in range(16):
                assert get(256)==data[:256]
            xio(87)
            assert get(1)==b'\0'
            with sqlite3.connect(self.fixture) as db:
                assert original==[(3,db.execute('SELECT title FROM books WHERE id=1').fetchone()[0].encode())]
            xio(78)
            xio(80)
            assert decode()==[(4,data)]
            call(12,channel=2)
            call(12)
            print('Typed rows, boundaries, cursor restoration and bound joined SAVE/RELOAD passed')
            return

        if '--stream' in sys.argv:
            def begin(mode=1, kind=3, target=b'#1', error=1, ch=1):
                xio(85,mode,kind,target,error,ch)

            def window(n,error=1,ch=1):
                xio(86,n%256,n//256,error=error,ch=ch)

            def send(data,ch=1):
                window(len(data),ch=ch)
                call(11,data,channel=ch)
                base = 0x348+16*ch
                assert int.from_bytes(mem[base:base+2],'little')==len(data)

            def check(data,col=1,ch=1):
                xio(81,col,ch=ch)
                if data:
                    assert call(7,length=len(data),channel=ch)==data
                call(7,length=1,expected=136,channel=ch)
                xio(87,ch=ch)

            def status(n,flags=4):
                call(13)
                assert mem[746:750]==[2,flags,n%256,n//256],mem[746:750]

            for f in (35,39,40,41):
                meta(8,1,int(f in (39,40) or (cancellation and f == 43) or (asynchronous and f in (41,42)) or (f == 35 and binary_rows)),f'f={f}'.encode())
            def charged():
                xio(69,7,19,ch=2)
                return int(call(5,length=32,channel=2)[:-1])

            begin(error=171)
            put("SELECT 'a,\"b' AS X,NULL AS Y,3 AS n,X'00' AS B")
            assert call(7,length=4)==b'"a,"'
            for name,code in [(b'',132),(b'#0',171),(b'x,y',132),(b'missing',170)]:
                begin(target=name,error=code)
            for name in (b'y',b'n',b'b'):
                begin(2,target=name,error=144)
            base = charged()
            begin()
            assert charged()==base+256*1024
            window(512)
            status(512)
            call(11,b'a'*225)
            status(287)
            xio(72,2)
            assert charged()==base
            begin(0,error=132)
            begin(kind=2,error=132)
            begin(target=b'x')
            status(0)
            before = len(self.calls)
            for op in (64,65,66,67,68,69,70,71,73,74,75,76,77,78,79,80,81,82,83,84,85,88):
                for a in (0,1):
                    xio(op,a,error=144)
            xio(87,1,error=132)
            xio(87,suffix=b'x',error=132)
            xio(86,1,suffix=b'x',error=132)
            xio(72,4,error=144)
            call(38)
            call(7,length=1,expected=144)
            assert len(self.calls)==before
            window(0,132)
            window(65535,144)
            window(5)
            call(11,b'ab')
            status(3)
            xio(87,error=144)
            window(1,144)
            put("SELECT 'peer'",2)
            assert call(5,length=10,channel=2)==b'peer'+end
            call(11,b'cde')
            status(0)
            xio(72,2)
            assert call(7,length=4)==b'"b",'
            begin()
            call(11,b'SELECT 1'+end,expected=144)
            xio(87,error=144)
            xio(72,2)
            begin()
            window(2)
            call(11,b'abc',expected=144)
            assert int.from_bytes(mem[856:858],'little')==2
            xio(87,error=144)
            xio(72,2)
            begin()
            window(9)
            call(11,b'123')
            xio(72,2)
            meta(1,5,0)
            put("SELECT 'dup' AS x,'other' AS X")
            begin(target=b'x',error=170)
            xio(67,1,suffix=b'#2,#1')
            begin(target=b'#1')
            send(b'new')
            xio(87)
            assert call(5,length=32)==b'other,new'+end
            check(b'new',2)
            xio(77,3)
            xio(67,2)
            put("SELECT 'abc' AS x")
            assert call(7,length=1)==b'a'
            begin(2)
            xio(87)
            assert call(7,length=1)==b'b'
            begin()
            send(b'abc')
            xio(87)
            assert call(7,length=1)==b'c'
            begin()
            xio(87)
            check(b'')
            meta(3,7,'TEXT')
            begin(kind=4)
            xio(87)
            meta(3,7,'BLOB')
            begin()
            send(b'abc')
            xio(87)
            meta(1,5,0)
            edit('dirty')
            base = charged()
            begin(2)
            assert charged()==base
            self.drops = ['T','U']
            send(b'\xc2')
            assert not self.drops
            send(b'\x9b\x00\xff')
            self.drops = ['U']
            xio(87)
            assert not self.drops
            check(b'dirty\xc2\x9b\x00\xff')
            meta(1,5,1)
            xio(80,error=144)
            xio(77,3)
            check(b'abc')
            xio(74,1,3)
            put('future')
            for n in (1,224,225,256,448,512,4095,4096):
                begin()
                before = len(self.calls)
                send(b'a'*n)
                cost = len(self.calls)-before
                print('Stream PUT',n,cost,flush=True)
                assert cost < 60
                xio(87)
                check(b'a'*n)
            begin(2)
            window(1,144)
            xio(72,2)
            # A failed render must leave the old dirty value and byte offset intact.
            assert call(7,length=2)==b'aa'
            begin(kind=4)
            send(b'x'*4096)
            xio(87,error=144)
            xio(72,2)
            meta(3,17,2)
            check(b'a'*4096)
            xio(77,3)
            put('SELECT ?')
            assert call(5,length=20)==b'future'+end
            put("SELECT 'a' UNION ALL SELECT 'b'",2)
            xio(70,2,3,ch=2)
            assert call(5,length=5,channel=2)==b'a'+end
            begin(error=171,ch=2)
            assert call(5,length=5,channel=2)==b'b'+end
            begin(error=171,ch=2)
            xio(64,1,ch=2)
            begin(ch=2)
            send(b'local',2)
            xio(87,ch=2)
            xio(78,error=135,ch=2)
            check(b'local',ch=2)
            xio(77,3,ch=2)
            put("SELECT 'computed'")
            begin()
            send(b"DELETE FROM books")
            xio(87)
            xio(78,error=144)
            check(b'DELETE FROM books')
            xio(77,3)
            def names():
                with sqlite3.connect(self.fixture) as db:
                    return db.execute('SELECT first_name,last_name FROM authors WHERE id=1').fetchone()
            assert names()==('Daniel','Brown')
            put('BEGIN')
            put('SELECT first_name FROM authors WHERE id=1')
            begin(2)
            send(b'X')
            xio(87)
            xio(78,error=144)
            xio(77,3)
            put('ROLLBACK')
            xio(74,1,1)
            put('1')
            sql = ('SELECT a.first_name,a.last_name,b.id FROM books b '
                   'JOIN authors a ON b.author=a.id WHERE a.id=? ORDER BY b.id')
            put(sql)
            for index in (1,2):
                if index==2:
                    xio(64,3)
                edit('Green',2)
                begin(2,target=b'first_name')
                window(1)
                call(11,b'X')
                assert names()==('Daniel','Brown')
                xio(87)
                check(b'DanielX')
                check(b'Green',2)
                assert names()==('Daniel','Brown')
            meta(1,6,2)
            xio(79)
            assert names()==('DanielX','Green')
            meta(1,5,0)
            xio(80)
            xio(64,2)
            check(b'DanielX')
            check(b'Green',2)
            # Unrecoverable response loss fences only the affected slot.
            for ch in (3,4,5):
                call(3,b'Q:books'+end,channel=ch,mode=2)
                put("SELECT 'old'",ch)
                begin(ch=ch)
                window(225,ch=ch)
                if ch==3:
                    self.drops = list('TT')
                    call(11,b'a'*225,channel=ch,expected=138)
                else:
                    call(11,b'a'*224,channel=ch)
                    if ch==4:
                        self.drops = list('UU')
                        call(11,b'z',channel=ch,expected=138)
                    else:
                        call(11,b'z',channel=ch)
                        self.drops = list('UU')
                        xio(87,error=138,ch=ch)
                assert not self.drops
                call(12,expected=144,channel=ch)
                meta(6,6,1,ch=2)
            begin()
            window(10)
            call(11,b'ab')
            call(12)
            call(3,b'Q:books'+end,mode=2)
            put('SELECT first_name FROM authors WHERE id=1')
            check(b'DanielX')
            call(12)
            call(12,channel=2)
            return
        if '--raw-save' in sys.argv:
            def price():
                with sqlite3.connect(self.fixture) as db:
                    return db.execute('SELECT price FROM books WHERE id=1').fetchone()[0]
            put('SELECT 1',2)
            # Pin a text column beside a dirty numeric field.
            xio(70,2,48)
            sql = 'SELECT title,price FROM books WHERE id=1'
            put(sql)
            edit('12.5',2)
            first = call(7,length=1)
            xio(81,1)
            assert call(7,length=1)==first
            for op in (78,79,80):
                before = len(self.calls)
                xio(op,error=144)
                assert len(self.calls)==before
                meta(1,5,1)
                meta(1,12,sql)
                meta(4,10,sql)
                meta(3,17,1)
                call(13)
                assert mem[747]&8 and price()==7.99
            assert call(5,length=8,channel=2)==b'1'+end
            second = call(7,length=1)
            xio(87)
            assert call(7,length=1)==second
            meta(1,5,1)
            xio(78)
            assert price()==12.5
            meta(1,5,0)
            xio(80)
            meta(1,12,sql)
            call(12,channel=2)
            call(12)
            return
        if '--bind' in sys.argv:
            def bind(index,kind,value=None,ch=1):
                xio(74,index,kind,ch=ch)
                if value is not None:
                    put(value,ch)
            meta(7,17,16)
            for f in range(32,36):
                meta(8,1,int(f<35 or binary_rows),f'f={f}'.encode())
            xio(74,0,3,error=171)
            xio(74,17,1,error=171)
            xio(74,1,5,error=132)
            xio(74,1,3,b'x',132)
            bind(1,3,"O'Connor")
            bind(1,1,'42',2)
            put('SELECT ?1',2)
            assert call(5,length=255,channel=2) == b'42'+end
            xio(71,1)
            call(11,b'SELECT ?2'+end,expected=144)
            meta(5,1,'PARAM',b'd=1')
            put('SELECT ?1')
            assert call(5,length=255) == b"O'Connor"+end
            meta(1,12,'SELECT ?1')
            meta(4,10,'SELECT ?1')
            bind(1,3,'pending')
            xio(80,error=144)
            xio(72,4)
            xio(72,4)
            xio(80)
            assert call(5,length=255) == b"O'Connor"+end
            bind(1,1,'7')
            bind(1,3)
            call(11,b'bad\\q'+end,expected=144)
            xio(72,2)
            put('SELECT ?')
            assert call(5,length=255) == b'7'+end
            put('CREATE TABLE bound(n INTEGER PRIMARY KEY,b BLOB,t TEXT)')
            for size in (0,1,220,224,256,448,512,4096):
                data = bytes(range(256))*16
                payload = struct.pack('<I',size)+data[:size]
                bind(1,4)
                before = len(self.calls)
                if size == 256:
                    for part in (payload[:1],payload[1:3],payload[3:4],payload[4:]):
                        call(11,part)
                        assert int.from_bytes(mem[856:858],'little') == len(part)
                else:
                    call(11,payload)
                    assert int.from_bytes(mem[856:858],'little') == len(payload)
                print('BLOB',size,len(self.calls)-before)
                assert len(self.calls)-before < 50
                put('SELECT typeof(?1),length(?1),hex(substr(?1,1,8))')
                expected = f'blob,{size},'.encode()+(data[:min(8,size)].hex().upper().encode() or b'""')+end
                actual = call(5,length=255)
                assert actual == expected, (size,actual,expected)
            bind(1,4)
            self.drops = list('TUTU')
            call(11,struct.pack('<I',256)+bytes(range(256)))
            assert not self.drops
            bind(2,3,"O'Connor'); DELETE FROM books; -- /* */")
            put('INSERT INTO bound VALUES(1,?1,?2)')
            bind(1,4)
            call(11,bytes(4)+b'X',expected=144)
            assert mem[856:858] == [4,0], mem[856:858]
            xio(72,2)
            bind(1,4)
            call(11,struct.pack('<I',4097),expected=144)
            assert mem[856:858] == [2,0], mem[856:858]
            xio(72,2)
            bind(1,4)
            call(11,b'\x03\x00')
            assert mem[856:858] == [2,0]
            call(13)
            assert not mem[747] & 16
            xio(71,1,error=144)
            xio(72,4,error=144)
            xio(72,2)
            bind(1,1,'1')
            put('SELECT price FROM books WHERE id=?1')
            meta(1,9,1)
            edit('15')
            xio(80,error=144)
            bind(1,1,'16')
            xio(78)
            self.drops = list('TUK')
            put('UPDATE books SET price=? WHERE id=1')
            assert not self.drops
            for _ in range(2):
                xio(80)
                assert call(5,length=255) == b'16.0'+end
            for ch,loss in [(3,'TT'),(4,'UU'),(5,'KK'),(6,'stale')]:
                call(3,b'Q:books'+end,mode=16,channel=ch)
                bind(1,1,'1',ch)
                self.stale_status = loss == 'stale'
                self.drops = [] if self.stale_status else list(loss)
                call(11,b'UPDATE bound SET n=n+?'+end,expected=144 if self.stale_status else 138,channel=ch)
                assert not self.drops
                meta(4,7,4,ch=ch)
                call(12,expected=144,channel=ch)
            call(3,b'Q:archive'+end,mode=2,channel=7)
            bind(1,3,ch=7)
            self.drops = list('UU')
            call(11,b'lost'+end,expected=138,channel=7)
            call(12,expected=144,channel=7)
            meta(6,6,1,ch=2)
            call(12,channel=2)
            call(12)
            return

        if '--reload' in sys.argv:
            meta(1,10,0)
            meta(1,12,r'\N')
            meta(4,10,r'\N')
            xio(80,error=171)
            xio(80,1,error=132)
            xio(80,b=1,error=132)
            xio(80,suffix=b'bad',error=132)
            sql = 'SELECT price,id FROM books WHERE id=1'
            put(' /* prefix */ SELECT/**/price,id FROM books WHERE id=1 -- tail')
            meta(1,9,1)
            meta(1,10,1)
            meta(1,12,sql)
            meta(4,10,sql)
            call(11,b'SELECT 1; /* tail */ DELETE FROM books'+end,expected=135)
            meta(4,10,sql)
            put('SELECT missing FROM books')
            meta(4,10,'SELECT missing FROM books')
            meta(1,12,sql)
            xio(80)
            call(13)
            assert mem[746:750] == [2,20,0,0], mem[746:750]
            meta(4,10,r'\N',ch=2)
            xio(69,1,12)
            assert call(7,length=1) == b'S'
            xio(80,error=144)
            xio(72,2)
            edit('123')
            xio(67,1,suffix=b'#2')
            meta(1,10,1)
            xio(80,error=144)
            meta(5,1,'DIRTY',b'd=1')
            meta(1,5,1)
            meta(4,10,sql)
            xio(77,3)
            self.drops = list('TUKY')
            xio(80)
            assert call(7,length=2) == b'7.'
            assert not self.drops
            put('UPDATE books SET price=12 WHERE id=1')
            meta(1,12,sql)
            meta(4,10,'UPDATE books SET price=12 WHERE id=1')
            assert call(5,length=255) == b'99,1'+end
            xio(80)
            meta(4,10,sql)
            actual = call(5,length=255)
            assert actual == b'12.0,1'+end, actual
            edit('13')
            xio(78)
            meta(4,10,r'\N')
            xio(80)
            assert call(5,length=255) == b'13.0,1'+end
            put('SELECT price FROM books WHERE id=1',2)
            put('UPDATE books SET price=14 WHERE id=1')
            assert call(5,length=255,channel=2) == b'13.0'+end
            xio(80,ch=2)
            assert call(5,length=255,channel=2) == b'14.0'+end
            put("SELECT 'abcdef' AS v")
            assert call(7,length=2) == b'ab'
            put('\\'*4096)
            xio(69,4,10)
            for _ in range(32):
                assert call(7,length=256) == b'\\'*256
            assert call(7,length=1) == end
            assert call(5,length=255) == b'cdef'+end
            long_sql = "SELECT '" + '\\'*4082 + "' AS v"
            assert len(long_sql) == 4096
            put(long_sql)
            xio(69,1,12)
            expected = long_sql.replace('\\','\\\\').encode()+end
            for i in range(0,len(expected),256):
                chunk = expected[i:i+256]
                assert call(7,length=len(chunk)) == chunk
            xio(80)
            assert call(7,length=2) == b'\\\\'
            put('SELECT 42 WHERE 0')
            xio(80)
            call(13)
            assert mem[746:750] == [2,22,0,0], mem[746:750]
            meta(1,10,1)
            meta(1,12,'SELECT 42 WHERE 0')
            call(7,length=1,expected=136)
            put('CREATE TABLE sample(id INTEGER PRIMARY KEY,v TEXT)')
            put("INSERT INTO sample VALUES(1,'abcd')")
            put('SELECT v FROM sample')
            edit('abcd2')
            xio(79)
            xio(80)
            assert call(7,length=1) == b'a'
            with sqlite3.connect(self.fixture) as peer:
                peer.execute('ALTER TABLE sample DROP COLUMN v')
            xio(80)
            call(13)
            assert mem[746:750] == [3,20,0,0], mem[746:750]
            meta(3,17,1)
            meta(4,10,'SELECT v FROM sample')
            assert call(5,length=255) == b'bcd2'+end
            call(12,channel=2)
            call(12)
            return

        xio(79,error=171)
        for bit in (27,28,29,30,31,35):
            meta(8,1,int(bit <= (31 if reloading else 30) or (bit == 35 and binary_rows)),f'f={bit}'.encode())
        meta(7,21,32)
        meta(7,22,8192)
        put('SELECT price FROM books WHERE 0')
        xio(79)
        meta(4,6,0)
        xio(78,error=171)
        put('SELECT price FROM books WHERE id=2',2)
        meta(1,9,0,ch=2)
        meta(3,18,'READONLY',ch=2)
        edit('9',ch=2)
        xio(78,error=135,ch=2)
        meta(1,5,1,ch=2)
        xio(77,3,ch=2)
        put('SELECT price,id,price*2 FROM books WHERE id=2')
        meta(1,9,1)
        meta(2,6,1)
        meta(3,16,1,b'c=1')
        meta(3,18,r'\N',b'c=1')
        meta(3,18,'PRIMARY_KEY',b'c=2')
        meta(3,18,'COMPUTED',b'c=3')
        xio(78,1,error=132)
        xio(79,suffix=b'bad',error=132)
        if not reloading:
            xio(80,error=146)
        edit('11',2)
        edit('18',3)
        xio(67,1,suffix=b'#1')
        xio(78,error=144)
        meta(5,6,2,b'd=2')
        meta(5,9,1,b'd=2')
        xio(69,5,10,b'd=2,i=3',171)
        meta(5,10,'1,3,COMPUTED,Field cannot be saved.',b'd=2,i=2')
        meta(4,6,r'\N')
        xio(77,3)
        edit('13.25')
        assert call(7,length=1) == b'1'
        self.drops = list('TUK')
        xio(78)
        assert not self.drops
        meta(3,17,1)
        meta(4,6,1)
        meta(4,4,0)
        meta(4,2,r'\N')
        meta(7,13,0)
        meta(6,5,1)
        xio(71,1)
        assert call(5,length=20,channel=2) == b'6.99'+end
        put('SELECT price FROM books WHERE id=2',2)
        assert call(5,length=20,channel=2) == b'13.25'+end
        edit(r'\T014.50')
        assert call(7,length=2) == b'01'
        xio(79)
        meta(3,17,0)
        assert call(5,length=20) == b'14.5'+end
        put('BEGIN')
        xio(78,error=144)
        meta(5,1,'BUSY')
        put('ROLLBACK')
        put('SELECT available FROM books WHERE id=1')
        edit('3')
        xio(78)
        call(13)
        assert mem[746] == 3 and mem[747] & 8
        meta(5,1,'CONSTRAINT',b'd=2')
        meta(5,5,275,b'd=2')
        meta(4,6,r'\N')
        xio(77,3)
        xio(70,2,17)
        put('SELECT price FROM books WHERE id<=2 ORDER BY id')
        edit('15')
        assert call(5,length=20) == b'15.0'+end
        xio(78,error=171)
        xio(79)
        meta(1,2,2)
        xio(78,error=171)
        xio(64,5)
        edit('16')
        assert call(5,length=20) == b'16.0'+end
        xio(79)
        call(7,length=1,expected=136)
        xio(78,error=171)
        xio(64,5)
        xio(78)
        meta(4,6,0)
        call(12)
        call(12,channel=2)
        print('Native SAVE and SAVE_ALL checks passed')

    def edits(self, mem, call):
        eol = b'\x9b'

        def xio(op, a=0, suffix=b'', error=1, b=0):
            mem[0x35a:0x35c] = [a,b]
            call(op,b'Q:'+suffix+eol,expected=error)

        def meta(a,b,value,suffix=b''):
            xio(69,a,suffix,b=b)
            for item in value if isinstance(value,list) else [value]:
                actual = call(5,length=255)
                assert actual == str(item).encode()+eol, (a,b,item,actual)

        def put(text,error=1):
            return call(11,text+eol,expected=error)

        def flags(mask):
            call(13)
            assert mem[747] & 56 == mask, mem[746:750]

        call(3,b'Q:books'+eol,mode=18)
        call(3,b'Q:books'+eol,channel=2,mode=2)
        call(11,b'SELECT 99'+eol,channel=2)
        flags(16)
        meta(1,8,0)
        for op in (() if reloading else (80,) if saving else (78,79,80)):
            xio(op,error=146)
        for feature in (13,24,25,26,27,31):
            meta(8,1,int(feature < (32 if reloading else 31 if saving else 27)),f'f={feature}'.encode())
        put(b"SELECT 1 AS a,2 AS A")
        xio(75,0,b'a',170)
        xio(67,1,b'#2')
        xio(75,1)
        put(b'123')
        assert call(5,length=20) == b'123'+eol
        xio(77,1,b'#2')
        assert call(5,length=20) == b'2'+eol
        put(b"SELECT 'ab,cd' AS t,2 AS i UNION ALL SELECT 'xyz',3")
        meta(1,8,1)
        meta(3,15,1,b'c=2')
        assert call(7,length=2) == b'"a'
        xio(71,1)
        assert call(7,length=1) == b'b'
        xio(76,0,b't,#1',144)
        xio(75,0,b'unknown',170)
        xio(75,1)
        put(b'ab,cd')
        meta(3,17,3)
        xio(76,0,b't,i')
        put(b'not applied')
        flags(0)
        xio(71,1,error=144)
        xio(64,2,error=144)
        call(7,length=1,expected=144)
        put(b'1.2',144)
        put(b'SELECT 999',144)
        xio(72,2)
        meta(3,17,3)
        meta(7,13,0)
        assert call(7,length=6) == b',cd",2'
        self.drops = list('TU')
        xio(75,1)
        assert not self.drops
        self.drops = list('TUY')
        put(b'new')
        assert call(7,length=1) == b'n' and not self.drops
        flags(8)
        xio(71,1,error=144)
        meta(5,1,"DIRTY")
        meta(1,5,1)
        meta(6,5,0)
        meta(3,14,1,b'c=1')
        meta(2,4,0,b'r=2')
        put(b'WITH c AS (SELECT 1) SELECT * FROM c',135)
        put(b'SELECT 1 WHERE 0',144)
        meta(4,7,1)
        assert call(7,length=4) == b'ew,2'
        xio(68,3)
        call(11,b'#'+b'0'*300+b'1,i'+eol)
        call(11,b'partial')
        assert call(7,length=3,channel=2) == b'99'+eol
        xio(72,2)
        meta(1,6,1)
        xio(76,0,b't,i')
        assert put(b'1984'+eol+b'\\N') == b'1984'+eol+b'\\N'+eol
        meta(3,7,'TEXT',b'c=1')
        meta(3,9,1,b'c=2')
        xio(65,1)
        assert call(5,length=20) == b'1984'+eol
        xio(77,1,b'#2')
        meta(3,14,0,b'c=2')
        assert call(5,length=20) == b'1984,2'+eol
        xio(75,2)
        put(b'3')
        xio(64,2)
        xio(75,0,b'T')
        put(b'other')
        meta(1,7,[1,2,1],b's=1,n=1')
        meta(1,7,[1,0,2],b's=2,n=1')
        self.drops = list('TU')
        xio(77,2)
        assert not self.drops
        assert call(7,length=1) == b'x'
        xio(77,3)
        assert call(7,length=2) == b'yz'
        flags(16)
        xio(75,1)
        actual = call(11,b'bad'+eol+b'SELECT 1'+eol,expected=144)
        assert actual == b'bad'+eol, actual
        xio(72,2)
        meta(1,5,0)
        xio(70,2,b=3)
        xio(64,1)
        xio(75,1)
        put(b'first')
        assert call(5,length=20) == b'first,2'+eol
        xio(75,1,error=171)
        xio(77,2,error=171)
        xio(77,3)
        meta(1,2,2)
        xio(65,1)
        assert call(5,length=20) == b'xyz'+eol
        xio(75,1,error=171)
        xio(70,2,b=2)
        xio(75,1,error=171)
        xio(70,2,b=3)
        xio(64,5)
        xio(75,1)
        put(b'last')
        assert call(5,length=20) == b'last,3'+eol
        xio(64,3,error=171)
        xio(75,1,error=171)
        xio(77,3)
        call(7,length=1,expected=136)
        xio(64,4)
        xio(75,1)
        put(b'discard')
        call(12)
        # Writable SQL and local edits remain independent. CLOSE rolls back.
        call(3,b'Q:books'+eol)
        meta(6,6,0)
        put(b'SELECT id FROM books WHERE id=1')
        xio(75,1)
        self.drops = list('TU')
        call(11,b'0'*224)
        assert not self.drops
        put(b'7')
        put(b'BEGIN')
        put(b'UPDATE books SET price=0 WHERE id=1')
        flags(40)
        meta(4,2,1)
        xio(71,1,error=144)
        xio(77,3)
        flags(32)
        meta(4,2,1)
        xio(71,1,error=144)
        meta(5,1,'BUSY')
        xio(75,1)
        put(b'9')
        xio(75,1)
        call(11,b'10')
        call(12)
        call(3,b'Q:books'+eol,mode=2)
        put(b'SELECT 1')
        xio(75,1)
        self.stale_status = True
        put(b'lost',144)
        call(13,expected=144)
        call(12,expected=144)
        call(11,b'SELECT 2'+eol,channel=2)
        assert call(5,length=10,channel=2) == b'2'+eol
        call(12,channel=2)
        for ch,loss in [(3,128),(4,138)]:
            call(3,b'Q:books'+eol,channel=ch)
            call(11,b'SELECT 1'+eol,channel=ch)
            mem[0x34a+16*ch:0x34c+16*ch] = [1,0]
            call(75,b'Q:'+eol,channel=ch)
            self.loss_status = loss
            self.drops = ['U'] if loss == 128 else ['U','U']
            call(11,b'2'+eol,expected=loss,channel=ch)
            assert not self.drops
            call(12,expected=144,channel=ch)
        print('Native staged edits, replay, atomicity, guard and reselection passed')

    def mutations(self, mem, call):
        def xio(a,b,suffix=b'',op=69,error=1,ch=1):
            base = 0x34a+16*ch
            mem[base:base+2] = [a,b]
            call(op,b'Q:'+suffix+b'\x9b',expected=error,channel=ch)

        def meta(a,b,expected,ch=1):
            xio(a,b,ch=ch)
            actual = call(5,length=16,channel=ch)
            assert actual == str(expected).encode()+b'\x9b', (a,b,expected,actual)

        def sql(text,error=1,ch=1):
            call(11,text.encode()+b'\x9b',expected=error,channel=ch)

        call(3,b'Q:BOOKS\x9b',mode=33)
        call(3,b'Q:BOOKS\x9b',mode=34,channel=2)
        meta(4,7,0)
        meta(4,1,'\\N')
        meta(6,6,0)
        meta(6,6,1,2)
        xio(2,35,op=70,error=135)
        xio(2,0,op=70,ch=2)
        meta(6,7,2,2)
        sql("DELETE FROM write_test",135,2)
        meta(4,7,0 if diagnostics else 2,2)
        sql("CREATE TABLE counter(v INTEGER)")
        call(13)
        assert mem[746:748] == [2,16]
        self.drops = list('TUK')
        sql("INSERT INTO counter VALUES(0)")
        assert not self.drops
        sql("SELECT 'abc' AS a,1 AS b UNION ALL SELECT 'def',2")
        xio(1,0,b'a',67)
        assert call(7,length=1) == b'a'
        sql('BEGIN')
        call(13)
        assert mem[747] & 48 == 32
        meta(6,4,1)
        meta(6,5,0)
        xio(2,33,op=70)
        sql('UPDATE counter SET v=v+1')
        sql('INSERT INTO counter VALUES(?)',144)
        meta(4,1,int(diagnostics))
        meta(3,17,1)
        assert call(5,length=16) == b'bc\x9b'
        self.drops = list('UK')
        sql('COMMIT')
        assert not self.drops
        meta(1,2,2)
        meta(3,1,1)
        meta(6,4,0)
        meta(6,5,1)
        meta(4,7,1)
        assert call(5,length=16) == b'def\x9b'
        sql('UPDATE counter SET v=v+1')
        call(13)
        assert mem[747] == 215
        call(7,length=1,expected=136)
        sql('BEGIN')
        sql('UPDATE counter SET v=100')
        sql('INSERT OR ROLLBACK INTO write_test VALUES(1,1)',144)
        call(13)
        assert mem[746:748] == [3,215]
        meta(6,4,0)
        call(12)
        for ch,loss in [(3,'UU'),(4,'KK'),(5,'TT'),(6,'stale')]:
            call(3,b'Q:BOOKS\x9b',channel=ch,mode=16 if diagnostics else 0)
            sql('BEGIN',ch=ch)
            sql('UPDATE counter SET v=v+1',ch=ch)
            if loss == 'stale':
                self.stale_status = True
            else:
                self.drops = list(loss)
            sql('COMMIT',144 if loss == 'stale' else 138,ch)
            assert not self.drops
            before = len(self.calls)
            meta(4,7,4,ch)
            meta(4,1,'\\N',ch)
            call(7,length=1,expected=144,channel=ch)
            call(12,expected=144,channel=ch)
            assert len(self.calls) == before
            meta(6,6,1,2)
        call(12,channel=2)

    def metadata(self, mem, call):
        def xio(a, b=0, suffix=b'', error=1, op=69, ch=1, length=None):
            base = 0x34a+16*ch
            mem[base:base+2] = [a,b]
            call(op, b'Q:'+suffix+b'\x9b', length, error, ch)
            assert mem[base] == 12

        def get(n, error=1, ch=1):
            return call(7, length=n, expected=error, channel=ch)

        def meta(a, b, expected, suffix=b'', ch=1):
            xio(a, b, suffix, ch=ch)
            actual = call(5, length=255, channel=ch)
            assert actual == str(expected).encode()+b'\x9b', (a,b,actual,expected)

        def status(state, flags, available=0):
            call(13)
            assert mem[746:750] == [state,flags,available,0], mem[746:750]

        call(3, b'Q:books\x9b')
        status(0,16)
        if diagnostics:
            call(11,b"SELECT 'abcdef'\x9b")
            assert get(2) == b'ab'
            xio(2,18,op=70)
            meta(6,7,18)
            call(11,b'SELEC 1\x9b')
            call(13)
            assert mem[746] == 3
            meta(4,4,0)
            meta(4,8,144)
            meta(5,4,1,b'd=2')
            call(11,b'DELETE FROM books\x9b',expected=135)
            xio(5,10,b'd=2,i=2',171)
            call(13)
            assert mem[746] == 3
            meta(5,2,135)
            meta(5,1,'SQL',b'd=2')
            xio(2,2,op=70)
            meta(5,6,0)
            call(11,b'SELEC 1\x9b',expected=144)
            meta(5,2,144,b'd=2')
            call(3,b'Q:absent\x9b',channel=2,expected=170)
            call(3,b'Q:books\x9b',channel=3,mode=64,expected=146)
            call(3,b'Q:@Errors\x9b',channel=4)
            self.drops = ['Y']
            meta(9,1,'MISSING_DB',b'2',4)
            assert not self.drops
            meta(9,2,146,b'3',4)
            xio(9,1,b'8',171,ch=4)
            xio(9,1,error=132,ch=4)
            xio(4,1,error=146,ch=4)
            call(11,b'SELECT 1\x9b',expected=146,channel=4)
            call(3,b'Q:books\x9b',channel=2)
            meta(9,6,0,b'2',4)
            call(12,channel=2)
            self.drops = ['U','U']
            call(3,b'Q:absent\x9b',channel=3,expected=138)
            meta(9,2,138,b'3',4)
            call(12,channel=4)
            assert get(5) == b'cdef\x9b'
            for ch,code in [(6,128),(7,143)]:
                call(3,b'Q:books\x9b',channel=ch,mode=16)
                self.loss_status = code
                self.drops = ['U'] if code == 128 else ['U','U']
                call(11,b"SELECT 1\x9b",expected=code,channel=ch)
                assert not self.drops
                meta(4,7,4,ch=ch)
                call(12,channel=ch,expected=144)
            self.loss_status = 138
            call(12)
            call(3,b'Q:books\x9b')
        meta(1,1,'\\N')
        meta(6,1,'books')
        xio(1,op=70)
        assert get(2) == b'2\x9b'
        xio(2,33,op=70)
        meta(6,7,35)
        call(11, b"SELECT 1 AS MiXeD WHERE 0\x9b")
        status(2,22)
        meta(1,3,1)
        meta(3,5,'MiXeD',b'c=1')
        meta(3,7,'\\N',b'c=1')
        xio(2,32,op=70)
        get(1,136)
        call(11,b"SELECT 'abc' AS A,'' AS B,NULL AS C UNION ALL SELECT 'z','x',1\x9b")
        status(2,20)
        for a,b,v in [(1,1,2),(1,2,1),(2,2,3),(2,3,8),(3,4,3),(3,17,0)]:
            meta(a,b,v)
        assert get(3) == b'abc'
        status(2,21,5)
        meta(3,12,0)
        meta(3,13,0)
        meta(3,17,3)
        xio(2,34,op=70)
        xio(2,64,error=146,op=70)
        xio(1,1,error=132,op=70)
        for bad in (b'c=',b'c=2,',b'c=1,c=2',b'c= 1',b'r=1',b'c=4294967296'):
            xio(3,5,bad,132)
        xio(3,5,b'c=4',171)
        xio(3,5,b'c=1',132,length=5)
        if not editing:
            xio(1,5,error=146)
        meta(3,5,'B',b'c='+b'0'*249+b'2')
        assert get(1) == b'\x9b'
        status(2,85,4)
        meta(3,3,2)
        meta(3,4,2)
        meta(3,13,1)
        meta(3,12,0)
        assert get(1) == b'\x9b'
        meta(3,9,1)
        assert get(3) == b'\\N\x9b'
        status(2,213)
        meta(3,3,0)
        meta(3,4,0)
        meta(2,7,1)
        xio(2,33,op=70)
        assert get(8) == b'abc\x9b\x9b\\N\x9b'
        status(2,213)
        meta(1,2,2)
        meta(3,3,1)
        meta(3,4,3)
        meta(3,7,'INTEGER',b'c=3')
        call(38)
        assert mem[0x35c] == 2
        xio(2,0,op=70)
        assert get(6) == b'z,x,1\x9b'
        xio(2,33,op=70)
        assert get(6) == b'z\x9bx\x9b1\x9b'
        status(2,215)
        xio(2,0,op=70)
        meta(1,4,1)
        meta(3,4,0)
        meta(3,7,'NULL',b'r=1,c=3')
        get(1,136)
        call(11,b"""SELECT 'a,"b' AS A,2 AS B,3 AS C\x9b""")
        xio(1,0,b'a,b',op=67)
        meta(1,11,3)
        meta(3,1,2)
        assert get(3) == b'"a,'
        status(2,21,7)
        meta(3,17,3)
        meta(3,11,7)
        meta(3,12,4)
        assert get(5) == b'""b",'
        status(2,85,2)
        meta(3,3,2)
        xio(2,32,op=70)
        assert get(7) == b'a,"b\x9b2\x9b'
        call(11,b'INVALID\x9b',expected=144)
        meta(6,2,3)
        xio(2,0,op=70)
        status(3,20)
        call(11,b'SELECT ')
        xio(3,2,error=144)
        xio(2,1,error=144,op=70)
        call(11,b"printf('%0500d',1) AS LongName,2 AS Two\x9b")
        assert get(225) == b'0'*225
        self.drops = list('TUY')
        meta(3,17,225)
        assert not self.drops
        xio(3,2,b'n=1')
        assert get(4) == b'1\x9b2\x9b'
        status(2,69,9)
        xio(1,1,error=144)
        xio(2,32,error=144,op=70)
        call(3,b'Q:archive\x9b',channel=2,mode=32)
        call(11,b'SELECT 7,8\x9b',channel=2)
        assert get(1,ch=2) == b'7'
        meta(6,7,34,ch=2)
        assert get(2) == b'Lo'
        xio(2,op=72)
        meta(3,17,225)
        assert get(1) == b'0'
        assert get(3,ch=2) == b'\x9b8\x9b'
        xio(1,op=65)
        xio(1,1,error=144)
        xio(2,op=72)
        xio(3,2,b's=2')
        assert get(10,144) == b'1\x9b0\x9bTwo\x9b'
        assert get(1) == b'0'
        xio(1,op=68)
        xio(2,1,error=144,op=70)
        xio(2,op=72)
        xio(2,32,op=70)
        call(11,b"SELECT printf('%0300d',1),2\x9b")
        call(5,length=12,expected=137)
        meta(3,3,2)
        meta(3,17,0)
        meta(3,13,1)
        assert get(2) == b'2\x9b'
        call(11,b"SELECT printf('%.4096c',char(34))\x9b")
        assert get(1) == b'"'
        xio(2,0,error=144,op=70)
        meta(6,7,34)
        meta(3,17,1)
        assert get(1) == b'"'
        xio(3,2)
        self.drops = list('YY')
        get(1,138)
        assert get(2) == b'1\x9b'
        xio(2,op=72)
        meta(3,17,2)
        self.drops = list('TUY')
        xio(2,33,op=70)
        assert get(1) == b'"'
        assert not self.drops
        call(3,b'Q:books\x9b',channel=4)
        self.stale = self.last_page
        xio(6,1,ch=4)
        get(1,144,ch=4)
        meta(6,7,34,ch=2)
        call(12,channel=4,expected=144)
        call(3,b'Q:books\x9b',channel=5)
        self.stale_status = True
        xio(2,33,op=70,ch=5,error=144)
        get(1,144,ch=5)
        call(12,channel=5,expected=144)
        meta(6,7,34,ch=2)
        call(12,channel=2)
        call(12)

    def traversal(self, mem, call):
        def note(index, channel=1, error=1):
            base = 0x34c+16*channel
            mem[base:base+3] = [11,22,33]
            call(38, channel=channel, expected=error)
            expected = [11,22,33] if error != 1 else [index%256, index//256%128, index//32768]
            assert mem[base:base+3] == expected, (index, mem[base:base+3])

        def point(raw, error=1):
            mem[0x35c:0x35f] = raw
            call(37, expected=error)

        def nav(action, path=b'Q:\x9b', error=1, length=None):
            mem[0x35a:0x35c] = [action,0]
            call(64, path, expected=error, length=length)
            assert mem[0x35a] == 12

        call(3, b'Q:BOOKS\x9b')
        note(0)
        nav(1, error=171)
        call(11, b"SELECT 'abc' UNION ALL SELECT 'xyz'\x9b")
        note(1)
        assert call(7, length=1) == b'a'
        nav(4, error=171)
        point([0,0,0], 171)
        point([1,128,0], 171)
        point([3,0,0], 171)
        for suffix in (b'', b'-1', b'+1', b'1 ', b'1x', b'0'*253+b'1'):
            nav(6, b'Q:'+suffix+b'\x9b', 132, 0)
        nav(6, b'Q:1\x9b', 132, 3)
        nav(1, b'Q:1\x9b', 132)
        nav(6, b'Q:0\x9b', 171)
        nav(6, b'Q:16777216\x9b', 171)
        nav(7, error=132)
        if not field_mode:
            call(65, b'Q:\x9b', expected=146)
        call(88, b'Q:\x9b', expected=132)
        note(1)
        assert call(5, length=8) == b'bc\x9b'
        call(7, length=1, expected=144)
        nav(5)
        assert call(7, length=1) == b'a'
        self.drops = list('TUY')
        nav(3)
        note(2)
        nav(3, error=171)
        call(13)
        assert mem[746] == (2 if metadata else 3)
        assert call(5, length=8) == b'xyz\x9b'
        assert not self.drops
        nav(4)
        note(1)
        nav(2)
        note(2)
        nav(1)
        note(1)
        nav(6, b'Q1:0002\x9b', length=0)
        note(2)
        point([1,0,0])
        assert call(7, length=6, expected=144) == b'abc\x9b'
        for action, path in [(5,b'Q:'),(2,b'Q:'),(4,b'Q:'),(1,b'Q:'),(6,b'Q:2')]:
            self.drops = list('TUY')
            nav(action, path+b'\x9b')
            row = b'xyz\x9b' if action in (2,6) else b'abc\x9b'
            assert call(5, length=8) == row
            assert not self.drops
        self.drops = list('TUY')
        point([1,0,0])
        assert call(5, length=8) == b'abc\x9b'
        assert not self.drops
        # Simulate large successful POSITION replies only for checking the ABI.
        self.geometry = True
        for n in (1,32767,32768,65535,65536,8388607):
            point([n%256,n//256%128,n//32768])
            assert self.destination == n
            note(n)
        for n in (8388608,16777215):
            nav(6, f'Q:{n}'.encode()+b'\x9b')
            assert self.destination == n
            note(n, error=171)
        self.geometry = False
        call(12)

        call(3, b'Q:books\x9b', mode=3)
        call(3, b'Q:archive\x9b', channel=2)
        call(11, b"SELECT title FROM books\x9b", channel=2)
        call(11, b"SELECT 1 WHERE 0\x9b")
        note(0)
        nav(2, error=171)
        call(5, length=8, expected=136)
        call(11, b"SELECT 'abc' UNION ALL SELECT 'xyz'\x9b")
        assert call(7, length=3) == b'abc'
        note(1)
        call(13)
        assert mem[746:750] == [2,21,1,0]
        start = len(self.calls)
        assert call(5, length=9) == b'\x9b'
        note(2)
        assert len(self.calls) == start
        call(13)
        assert mem[746:750] == [2,213,0,0], mem[746:750]
        assert call(7, length=2, channel=2) == b'Mi'
        note(1, channel=2)
        note(2)
        self.drops = list('TUY')
        assert call(5, length=9) == b'xyz\x9b'
        assert not self.drops
        call(13)
        assert mem[747] == 215
        note(2)
        call(11, b'BAD SQL\x9b', expected=144)
        for _ in range(2):
            call(7, length=1, expected=136)
        nav(5)
        assert call(5, length=9) == b'xyz\x9b'
        nav(4)
        assert call(7, length=9, expected=136) == b'abc\x9bxyz\x9b'
        note(2)
        assert call(5, length=8, channel=2) == b'XeD\x9b'
        call(11, b"SELECT printf('%0450d',1) UNION ALL SELECT 'z'\x9b")
        assert call(7, length=225) == b'0'*225
        call(13, channel=2)
        nav(6, b'Q:3\x9b', 171)
        assert call(7, length=228) == b'0'*224+b'1\x9bz\x9b'
        note(2)
        nav(1)
        call(5, length=8, expected=137)
        assert mem[0x358:0x35a] == [8,0]
        assert mem[0x5000:0x5008] == [48]*7+[155]
        note(2)
        call(11, b"SELECT 'abc' UNION ALL SELECT 'xyz'\x9b", channel=2)
        assert call(5, length=8, channel=2) == b'abc\x9b'
        previous = self.last_page
        mem[0x36a:0x36c] = [3,0]
        call(64, b'Q:\x9b', channel=2)
        self.stale = previous
        call(5, length=8, channel=2, expected=144)
        call(12, channel=2, expected=144)
        # A fresh third slot stays usable even when two are invalid.
        call(3, b'Q:archive\x9b', channel=3)
        self.drops = list('TT')
        nav(1, error=138)
        call(7, length=1, expected=144)
        call(11, b'SELECT 44\x9b', channel=3)
        assert call(5, length=9, channel=3) == b'44\x9b'
        call(12, channel=3)
        call(12, expected=144)

    def install(self, cpu):
        mem = cpu.memory
        # Reserve a neighbouring N slot and a sentinel PROCEED vector.
        mem[0x329:0x32c] = [ord('N'), 0, 0x18]
        mem[0x202:0x204] = [0x34, 0x12]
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
        if diagnostics:
            missing = (4,8,16,32,64,128) if discovery else (4,8,16)
            if editing:
                missing += (256,512,1024,2048,4096)
                if saving:
                    missing += (8192,16384,32768,65536)
                    if reloading:
                        missing += (131072,)
                        if binding:
                            missing += (262144,524288,1048576)
                            if raw:
                                missing += (2097152,4194304,8388608)
                                if streaming:
                                    missing += (16777216,33554432)
                                    if binary_rows:
                                        missing += (67108864,)
                                        if asynchronous:
                                            missing += (134217728,268435456)
                                            if cancellation:
                                                missing += (536870912,)
                messages = {'start_loss': messages['offline'], **messages}
            messages = {**dict.fromkeys(missing, messages['incompatible']), **messages}
        if '--recovery' in sys.argv:
            messages = {'wrong_start': messages['offline'], **messages}
        if '--release' in sys.argv:
            messages['signature'] = messages['conflict']
        if old_server:
            messages = {'install': messages['incompatible']}
        for attempt, expected in messages.items():
            screen = []
            if attempt not in ('repeat','signature'):
                mem[:] = baseline
            if attempt == 'signature':
                # Keep a valid vector and DOSINI hook, change only the install tag.
                base = cpu.WordAt(0x31b + 3*mem[0x31a:0x33b:3].index(81))
                assert mem[base+20]==0x23
                mem[base+20] ^= 1
                calls_before = self.calls.copy()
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
                    elif attempt == 'wrong_start':
                        cpu.y = Handler.sio(self,mem)
                        if mem[770]==ord('U') and mem[cpu.WordAt(772)+30]!=1:
                            mem[cpu.WordAt(772)+16] ^= 1
                        self.calls.clear()
                    elif attempt == 'start_loss':
                        if mem[0x302] == ord('H'):
                            buf = cpu.WordAt(0x304)
                            mem[buf:buf+32] = loopback.sio(121,ord('H'),0,32)
                            cpu.y = 1
                        else:
                            assert mem[0x302] == ord('T')
                            cpu.y = 138
                    elif isinstance(attempt, int):
                        assert mem[0x302] == ord('H')
                        buf = cpu.WordAt(0x304)
                        reply = bytearray(loopback.sio(121,ord('H'),0,32))
                        byte = (attempt.bit_length()-1)//8
                        reply[13+byte] &= ~(attempt >> (8*byte))
                        mem[buf:buf+32] = reply
                        cpu.y = 1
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
            version = "1.17.1" if maintenance else "1.17" if cancellation else "1.16" if asynchronous else "1.15" if binary_rows else "1.14" if streaming else "1.13.1" if raw else "1.12" if binding else "1.11" if reloading else "1.10" if saving else "1.9" if editing else "1.8" if discovery else "1.7" if diagnostics else '1.6' if confirmed else '1.5' if metadata else '1.1' if legacy_xex else ('1.4.1' if field_mode else '1.3' if navigation else '1.2')
            assert screen == [f'FUJI Q: HANDLER V{version}', expected], (attempt, screen)
            assert mem[0x340:0x350] == editor
            if old_server:
                assert self.calls == ['H'] and cpu.y >= 128
                assert before == mem[0x31a:0x340]+mem[12:14]+mem[0x2e7:0x2e9]
                print('Old service rejected before START')
                return
            if attempt == 'signature':
                assert cpu.y >= 128 and self.calls==calls_before
                assert before == mem[0x31a:0x340]+mem[12:14]+mem[0x2e7:0x2e9]
                mem[base+20] ^= 1
                continue
            if attempt not in ('install','repeat'):
                assert cpu.y >= 128 and not self.calls
                assert before == mem[0x31a:0x340]+mem[12:14]+mem[0x2e7:0x2e9]
                continue
            entries = mem[0x31a:0x33b:3]
            assert mem[0x329:0x32c] == [ord('N'), 0, 0x18]
            assert mem[0x202:0x204] == [0x34, 0x12]
            assert entries.count(81) == 1, (entries, cpu.y, cpu.pc)
            if attempt == 'install':
                top = cpu.WordAt(0x2e7)
            assert cpu.WordAt(0x2e7) == top
        print('reserved', top-8192, 'installer stack delta', 255-self.stack)


class NativeHandler(Handler):
    def install(self, cpu):
        super().install(cpu)
        self.blocks(cpu)


class NavigationHandler(NativeHandler):
    pass


def exercise(catalog, pid):
    if '--release' in sys.argv:
        from release_check import check
        check(probe,Handler,root)
        return
    if '--recovery' in sys.argv:
        from recovery import Faults
        class RecoveryHandler(Faults, NativeHandler):
            if '--observe' in sys.argv:
                from observe import record as observe
        class LostReceipt(Faults, Handler):
            def sio(self, mem):
                result = super().sio(mem)
                if mem[770] == ord("U"):
                    mem[20] = (mem[20]+1) % 256  # No VBI in the ROM probe.
                return result

            slot = 1
            original = None
            fault = ('K','after')
            remaining = 2

        program = '''10 DIM A$(8)
20 OPEN #1,12,4,"Q:BOOKS"
30 PRINT #1;"UPDATE WRITE_TEST SET PRICE=PRICE+1"
40 TRAP 100
50 XIO 73,#1,0,0,"Q:"
60 PRINT "NO TRAP":END
100 E=PEEK(195):TRAP 40000
110 XIO 69,#1,4,7,"Q:":INPUT #1;A$
120 PRINT "TRAP ";E;" OUTCOME ";A$
130 XIO 69,#1,4,1,"Q:":INPUT #1;A$
140 PRINT "KNOWN ";A$:END
RUN'''
        handler = LostReceipt()
        text,_,_ = probe.run(program,handler=handler,limit=12000000)
        print(text,flush=True)
        assert not handler.fault and 'TRAP 138 OUTCOME 4' in text and r'KNOWN \N' in text
        with sqlite3.connect(catalog.parent/'books-demo.db') as db:
            assert db.execute('SELECT price FROM write_test').fetchone()==(6,)
        for scenario in ('transport','pages','malformed','sync','close','warm'):
            handler = RecoveryHandler()
            handler.scenario = scenario
            handler.fixture = catalog.parent/'books-demo.db'
            probe.run('',handler=handler)
        return
    if capacity:
        handler = NativeHandler()
        handler.loss_op = 0
        handler.pid = pid
        probe.run('',handler=handler)
        return
    if '--async' in sys.argv:
        if '--cancel' in sys.argv:
            program = (root/'examples/atari/q/cancel.bas').read_text()
            text,_,_ = probe.run(program+'RUN',handler=Handler(),limit=12000000)
            print(text,flush=True)
            assert 'CANCELLED' in text or 'COMPLETED 100' in text
            assert 'ERROR' not in text
            # Hold SQLite only between submission and K2, leaving CIO and
            # BASIC's TRAP handler on their normal paths.
            class LockedRead(Handler):
                def sio(self, mem):
                    op = mem[770]
                    address = mem[772]+256*mem[773]
                    if op == ord('T') and mem[address+3] == 4:
                        lock.execute('BEGIN EXCLUSIVE')
                    status = super().sio(mem)
                    if op == ord("U"):
                        # The ROM probe has no vertical blank interrupt to advance RTCLOK.
                        mem[20] = (mem[20]+1) % 256
                    if op == ord('K') and mem[address+30] == 2:
                        lock.rollback()
                    return status
            program = '''10 OPEN #1,12,4,"Q:BOOKS"
20 PRINT #1;"SELECT PRICE FROM BOOKS WHERE ID=1"
30 XIO 72,#1,1,0,"Q:"
40 TRAP 100
50 XIO 73,#1,0,0,"Q:"
60 PRINT "NO TRAP":END
100 E=PEEK(195):TRAP 40000
110 STATUS #1,S:A=PEEK(746)
120 PRINT "TRAP ";E;" STATE ";A
130 CLOSE #1:END
RUN'''
            with sqlite3.connect(catalog.parent/'books-demo.db') as lock:
                text,_,_ = probe.run(program,handler=LockedRead(),limit=12000000)
            print(text,flush=True)
            assert 'TRAP 144 STATE 4' in text
        program = (root/'examples/atari/q/async.bas').read_text()
        text,_,_ = probe.run(program+'RUN',handler=Handler(),limit=12000000)
        print(text,flush=True)
        for item in ('BOOKS 100','AUTHORS 60','SQL STATE 3'):
            assert item in text and 'ERROR-' not in text
        handler = NativeHandler()
        handler.loss_op = 0
        handler.fixture = catalog.parent/'books-demo.db'
        probe.run('',handler=handler)
        return
    if '--binary' in sys.argv:
        program = (root/'examples/atari/q/binary.bas').read_text()
        text,_,_ = probe.run(program+'RUN',handler=Handler(),limit=12000000)
        print(text,flush=True)
        for item in ('COUNT 1','TYPE 4','LENGTH 3','BYTE 0','BYTE 155','BYTE 255'):
            assert item in text and 'ERROR-' not in text
        handler = NativeHandler()
        handler.loss_op = 0
        handler.fixture = catalog.parent/'books-demo.db'
        probe.run('',handler=handler)
        return
    if '--stream' in sys.argv:
        for name, expected in [('stream',('LOCAL Hello!','BASE old')),('strblob',('256 BYTES VERIFIED',)),
                               ('strsave',('SAVED Daniel',))]:
            handler = Handler()
            program = (root/f'examples/atari/q/{name}.bas').read_text()
            text,_,_ = probe.run(program+'RUN',handler=handler,limit=12000000)
            print(text, ''.join(handler.calls),flush=True)
            assert all(item in text for item in expected) and 'ERROR-' not in text
        handler = NativeHandler()
        handler.loss_op = 0
        handler.fixture = catalog.parent/'books-demo.db'
        probe.run('',handler=handler)
        return
    if '--raw-save' in sys.argv:
        handler = NativeHandler()
        handler.loss_op = 0
        handler.fixture = catalog.parent/'books-demo.db'
        probe.run('',handler=handler)
        return
    if '--raw' in sys.argv:
        handler = NativeHandler()
        handler.loss_op = 0
        probe.run('',handler=handler)
        for name, expected in [('rawguard',('SAVE ERROR 144','NEXT 155','TEXT 92')), ('rawsize',('SIZES OK',)),('raw',('513 BYTES VERIFIED',)),('rawget',('BYTE 155','BYTE 255','STOP 136')),
                               ('rawseek',('BYTE 69','OFFSET 5','REST BCDEF'))]:
            program = (root/f'examples/atari/q/{name}.bas').read_text()
            handler = Handler()
            text,_,_ = probe.run(program+'RUN',handler=handler,limit=12000000)
            print(text, ''.join(handler.calls))
            assert all(item in text for item in expected) and 'ERROR-' not in text
        return
    if '--bind' in sys.argv:
        for name,expected in [('bind',("O'Connor text",'BOOK ')),('bindblob',('009BFF',)),
                              ('bindchk',('null AND text','REJECT 144','1984 text'))]:
            program = (root/f'examples/atari/q/{name}.bas').read_text()
            handler = Handler()
            text,_,_ = probe.run(program+'RUN',handler=handler)
            print(text, ''.join(handler.calls))
            assert all(item in text for item in expected) and 'ERROR-' not in text
        handler = NativeHandler()
        handler.loss_op = 0
        probe.run('',handler=handler)
        return
    if '--reload' in sys.argv:
        program = (root/'examples/atari/q/reload.bas').read_text()
        handler = Handler()
        text,_,_ = probe.run(program+'RUN',handler=handler)
        print(text, ''.join(handler.calls))
        assert 'RELOADABLE 1' in text and 'BEFORE 7.99 AFTER 7.99' in text and 'ERROR-' not in text
        assert text.count('SELECT PRICE FROM BOOKS WHERE ID=1') == 2
        for op in (0,80):
            handler = NativeHandler()
            handler.fixture = catalog.parent/'books-demo.db'
            handler.loss_op = op
            probe.run('',handler=handler)
        return
    if '--saves' in sys.argv:
        for name,expected in [('save',('SAVED 1','BASELINE 12.5','DATABASE 12.5')),
                              ('joinsave',('SAVED 2','LAST Daniel,')),
                              ('savechk',('STATE 3','CONSTRAINT','RESELECT 171','SAVED 0')),
                              ('saveerr',('TRAPPED 144','1,1,PRIMARY_KEY','1,2,COMPUTED'))]:
            program = (root/f'examples/atari/q/{name}.bas').read_text()
            handler = Handler()
            text,_,_ = probe.run(program+'RUN',handler=handler)
            print(text, ''.join(handler.calls))
            assert all(item in text for item in expected) and 'ERROR-' not in text
        for op in (0,78,79):
            handler = NativeHandler()
            handler.loss_op = op
            probe.run('',handler=handler)
            with sqlite3.connect((catalog.parent/'books-demo.db').as_uri()+'?mode=ro',uri=True) as db:
                if op:
                    assert db.execute("SELECT price FROM books WHERE id BETWEEN 3 AND 6 ORDER BY id").fetchall() == [(op+i,) for i in range(3,7)]
                else:
                    assert db.execute("SELECT price FROM books WHERE id<=2 ORDER BY id").fetchall() == [(15,),(16,)]
        return
    if '--edits' in sys.argv:
        for name, expected in [('edit', ('A new title', '12.5', 'Da Vinci')), ('typed', ('1984', r'\N')), ('guard', ('DIRTY','GUARD 144','SAFE CLOSE'))]:
            program = (root/f'examples/atari/q/{name}.bas').read_text()
            handler = Handler()
            text,_,_ = probe.run(program+'RUN',handler=handler)
            print(text, ''.join(handler.calls))
            assert all(item in text for item in expected) and 'ERROR-' not in text
        probe.run('',handler=NativeHandler())
        return
    if gates is not None or bootstrap:
        probe.run('',handler=NativeHandler())
        assert not list(catalog.iterdir())
        return
    if old_server:
        probe.run('', handler=Handler())
        return
    if diagnostics:
        cases = [('failed', ('OPEN ERROR 170', 'Database unavailable'))]
        if discovery:
            cases.append(('system', ('HANDLER 1.17.1' if maintenance else 'HANDLER 1.17.0' if cancellation else 'HANDLER 1.16.0' if asynchronous else 'HANDLER 1.15.0' if binary_rows else 'HANDLER 1.14.0' if streaming else 'HANDLER 1.13.1' if raw else 'HANDLER 1.12.0' if binding else 'HANDLER 1.11.0' if reloading else 'HANDLER 1.10.0' if saving else 'HANDLER 1.9.0' if editing else 'HANDLER 1.8.0', 'LIST SUPPORT 1', 'MAX ROWS 32768' if binary_rows and '--wide-server' in sys.argv else 'MAX ROWS 4096')))
        if managed:
            cases.extend([('catalog', ('DATABASES 0',)), ('create', ('Hello from Atari',)),
                          ('catalog', ('DATABASES 1', 'email')), ('drop', ('BLOCKED 144', 'BUSY', 'DROPPED EMAIL'))])
        elif '--noalias' not in sys.argv:
            cases.extend([('trap', ('TRAPPED 144', 'SQL,Table not found')),
                          ('nontrap', ('STATE 3', 'Table not found'))])
            if writes:
                cases.append(('changes', ('ROWS 1 ID 9223372036854775807', 'ROWS 0 ID \\N')))
        for name, expected in cases:
            program = (root/f'examples/atari/q/{name}.bas').read_text()
            handler = Handler()
            text,_,_ = probe.run(program+'RUN',handler=handler)
            print(text, ''.join(handler.calls))
            assert all(item in text for item in expected) and 'ERROR-' not in text
            file = catalog/'fuji-email.db'
            if name == 'create':
                with sqlite3.connect(file.as_uri()+'?mode=ro', uri=True) as db:
                    assert db.execute('PRAGMA application_id').fetchone() == (0x46554a49,)
                    assert db.execute('SELECT * FROM messages').fetchall() == [(1,'Hello from Atari')]
                db.close()
            if name == 'drop':
                assert not file.exists()
        if managed:
            handler = NativeHandler()
            handler.directory = catalog
            probe.run('',handler=handler)
        if managed or '--noalias' in sys.argv:
            return
    probe.run('', handler=NativeHandler())
    if writes and confirmed:
        for name,expected in [('write',('TX 1 CLOSE 0','SNAPSHOT 5','OWN 10','PEER BEFORE 5','OUTCOME 1','PEER AFTER 10')),
                              ('rollback',('ROLLBACK 7','CLOSE 7','DENIED 135',"OUTCOME 0" if diagnostics else "OUTCOME 2"))]:
            handler = Handler()
            program = (root/f'examples/atari/q/{name}.bas').read_text()
            text,_,_ = probe.run(program+'RUN',handler=handler)
            print(text,''.join(handler.calls))
            assert all(item in text for item in expected) and 'ERROR-' not in text
        # Lose both confirmations after a real autocommit. BASIC must see
        # the native transport error and recover UNKNOWN without another T.
        handler = Handler()
        handler.drops = list('KK')
        text,_,_ = probe.run('''10 OPEN #1,12,32,"Q:BOOKS"
20 TRAP 40:PRINT #1;"UPDATE counter SET v=v+1":END
40 PRINT "TRANSPORT ";PEEK(195)
50 XIO 69,#1,4,7,"Q:":INPUT #1;O:PRINT "OUTCOME ";O
60 END
RUN'''.replace(",12,32,",",12,48," if diagnostics else ",12,32,"),handler=handler)
        print(text,''.join(handler.calls))
        assert 'TRANSPORT 138' in text and 'OUTCOME 4' in text and not handler.drops
        return
    if navigation:
        probe.run('', handler=NavigationHandler())
    legacy = loopback.sio(121, ord('I'), 0, 32)
    handler = Handler(interleave=True)
    handler.nonce = legacy[4:12]
    demo = (root/'examples/atari/q/demo.bas').read_text()
    text, _, _ = probe.run(demo+'RUN', handler=handler)
    assert handler.lost == set('TUY')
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
    second = 'books' if legacy_xex else 'missing'
    check(f'''10 OPEN #1,12,0,"Q:books"
20 TRAP 40:OPEN #2,12,0,"Q:{second}":END
40 PRINT "SECOND=";PEEK(195)
50 TRAP 70:PRINT #1;"DELETE FROM books":END
70 PRINT "WRITE=";PEEK(195)
80 TRAP 100:PRINT #1;"SELECT 1; SELECT 2":END
100 PRINT "MULTI=";PEEK(195):CLOSE #1
110 OPEN #2,12,0,"Q:books":CLOSE #2:PRINT "REOPENED"''',
          'SECOND=144' if legacy_xex else 'SECOND=170','WRITE=135','MULTI=144','REOPENED')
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
    if not legacy_xex:
        check((root/'examples/atari/q/channels.bas').read_text().strip(), '"Da Vinci Code,The"',
              "Harry Potter and the Philosopher's Stone")
        check('''10 DIM A$(80):OPEN #1,12,0,"Q:Books":OPEN #2,12,0,"Q:ARCHIVE"
20 PRINT #1;"SELECT 'ABC";:PRINT #2;"SELECT TIT";
30 PRINT #1;"def'":PRINT #2;"LE FROM BOOKS"
40 INPUT #1;A$:PRINT "A=";A$:CLOSE #1
50 INPUT #2;A$:PRINT "B=";A$:CLOSE #2''','A=ABCdef','B=MiXeD')
        collision = catalog/'Fuji-BOOKS.DB'
        collision.touch()
        check('''10 TRAP 30:OPEN #1,12,0,"Q:Books":END
30 PRINT "COLLISION=";PEEK(195)''', 'COLLISION=170')
        collision.unlink()
    if navigation:
        for name in ('navigation', 'sequential'):
            check((root/f'examples/atari/q/{name}.bas').read_text().strip(),
                  '"Da Vinci Code,The"', "Harry Potter and the Philosopher's Stone", 'LAST INDEX 3')
        check((root/'examples/atari/q/recovery.bas').read_text().strip(),
              'POINT ERROR 171','REST=BC','EOF 136','AGAIN 136','REPLAY=ABC')
        check((root/'examples/atari/q/brown.bas').read_text().strip(), '6 RECORDS')
        check('''10 DIM A$(255):OPEN #1,12,1,"Q:BOOKS"
20 PRINT #1;"SELECT PRINTF('%0300d',1) UNION ALL SELECT 'X'"
30 TRAP 50:INPUT #1;A$:PRINT "LEN=";LEN(A$):GOTO 60
50 PRINT "LONG=";PEEK(195)
60 NOTE #1,R,B:PRINT "POS=";R:CLOSE #1''','LONG=137', 'POS=2')
    if field_mode:
        check((root/'examples/atari/q/fields.bas').read_text().strip(),
              '4 Angels and Demons 7.99 Dan Brown', '1 Da Vinci Code,The 7.99 Dan Brown',
              '22 Lost Symbol,The 18.99 Dan Brown', '85 Lost Symbol,The 7.99 Dan Brown', '6 RECORDS')
        check((root/'examples/atari/q/select.bas').read_text().strip(), 'Da Vinci Code,The', '7.99')
        check((root/'examples/atari/q/project.bas').read_text().strip(), 'REST ne', 'LIST 2 One', 'RESET One 2')
        check((root/'examples/atari/q/fieldtest.bas').read_text().strip(),
              'SHORT 12 99', 'EXCESS 144 34', 'NULL 8', 'NEXT OK', 'GET END 123',
              'LONG 137', 'POS 1 TAIL', 'CROSS 123', 'FINAL 4')
        check('''10 DIM A$(20),B$(20):OPEN #1,12,32,"Q:BOOKS"
20 PRINT #1;"SELECT 'one','two'"
30 XIO 65,#1,2,0,"Q:"
40 INPUT #1;A$,B$:PRINT "SPILL ";A$;"/";B$
50 CLOSE #1''', 'SPILL two/one')
        check('''10 DIM A$(3),B$(30):OPEN #1,12,32,"Q:BOOKS"
20 PRINT #1;"SELECT 'abcdef',9007199254740993,9007199254740993"
30 INPUT #1;A$,N,B$:PRINT "SMALL ";A$;" ";N;" ";B$
40 CLOSE #1''', 'SMALL abc', '9007199254740993')
    if metadata:
        for name, expected in {
            'metadata': ('2 RECORDS','3 COLUMNS','LEFT 3 1','LEFT 3 2','LEFT 0'),
            'explicit': ('END ROW 1','END ROW 2'),
            'names': ('PAGE 2 NEXT 3','BookID','Title','PAGE 1 NEXT 0','Price'),
            'config': ('FLAGS 2','Da Vinci Code,The 7.99','INDEX 2',"Harry Potter and the Philosopher's Stone"),
        }.items():
            check((root/f'examples/atari/q/{name}.bas').read_text().strip(), *expected)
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
            if capacity:
                conn.execute("CREATE TABLE tall(id INTEGER PRIMARY KEY,v TEXT)")
                conn.executemany("INSERT INTO tall VALUES(?,?)",
                                 ((i,'z' if i==32768 else 'x') for i in range(1,32770)))
            if '--raw' in sys.argv:
                conn.execute('CREATE TABLE raw_test(data,big)')
                conn.execute('INSERT INTO raw_test VALUES(?,?)',(bytes(range(256))*2,'A'*4096))
            if (writes or '--recovery' in sys.argv) and confirmed:
                conn.executescript('CREATE TABLE write_test(id INTEGER PRIMARY KEY,price INTEGER);'
                                   'INSERT INTO write_test VALUES(1,5);')
        conn.close()
        if '--async' in sys.argv:
            with sqlite3.connect(books) as db:
                price = db.execute('SELECT price FROM books WHERE id=1').fetchone()[0]
        original = books.read_bytes()
        archive = Path(folder)/'ArchiveMixed.DB'
        with sqlite3.connect(archive) as conn:
            conn.executescript("CREATE TABLE books(id,title); INSERT INTO books VALUES(1,'MiXeD');")
        conn.close()
        catalog = Path(folder)/'catalog'
        catalog.mkdir(mode=0o700)
        config = Path(folder)/'fnconfig.ini'
        config.write_text(f'[General]\nstatus_wait_enabled=0\n[BOIP]\nenabled=1\nhost=127.0.0.1\nport={loopback.sock.getsockname()[1]}\n')
        env = {k:v for k,v in os.environ.items() if not k.startswith('FUJINET_')}
        env.update(FUJINET_QUERY_ARCHIVE_DB=str(archive), FUJINET_CONSOLE_DB=str(books),
                   FUJINET_CONSOLE_ROOT=str(catalog), FUJINET_DEMO_DB=str(Path('demo.db').resolve()))
        if '--noalias' in sys.argv:
            env = {k:v for k,v in env.items() if not k.startswith('FUJINET_')}
            env['FUJINET_QUERY_ERRORS'] = '1'
        if managed:
            env = {k:v for k,v in env.items() if not k.startswith('FUJINET_')}
            env.update(FUJINET_CONSOLE_ROOT=str(catalog), FUJINET_QUERY_CATALOG='1', FUJINET_QUERY_MANAGED_WRITES='1')
        if '--wide-server' in sys.argv:
            env.update(FUJINET_QUERY_MAX_ROWS='32768', FUJINET_QUERY_MAX_COLUMNS='32')
        if capacity and '--default-capacity' not in sys.argv:
            env.update(FUJINET_QUERY_MAX_ROWS=str(capacity[0]), FUJINET_QUERY_MAX_COLUMNS=str(capacity[1]))
        if '--release' in sys.argv or '--recovery' in sys.argv or capacity or writes or '--async' in sys.argv or '--binary' in sys.argv or '--stream' in sys.argv or '--raw-save' in sys.argv or '--bind' in sys.argv or '--edits' in sys.argv or '--reload' in sys.argv or '--saves' in sys.argv:
            env['FUJINET_QUERY_WRITES'] = 'disposable'
        if bootstrap:
            assert bootstrap in ('missing','unsafe','read')
            env = {k:v for k,v in env.items() if not k.startswith('FUJINET_')}
            env['FUJINET_QUERY_MANAGED'] = '1'
            if bootstrap == 'unsafe':
                catalog.chmod(0o755)
            if bootstrap != 'missing':
                env['FUJINET_CONSOLE_ROOT'] = str(catalog)
        if "--masks" in sys.argv:
            env.update(FUJINET_QUERY_WRITES="disposable", FUJINET_QUERY_MANAGED="1")
        if gates is not None:
            env.update(FUJINET_QUERY_MANAGED=str(int(gates == 0)), FUJINET_CONSOLE_WRITES='disposable',
                       FUJINET_QUERY_CATALOG=str(gates & 1), FUJINET_QUERY_MANAGED_WRITES=str(gates // 2))
        if '--old-opt-ins' in sys.argv:
            env.update(FUJINET_QUERY_CATALOG='1', FUJINET_QUERY_MANAGED_WRITES='1')
        if '--console-only' in sys.argv:
            env['FUJINET_CONSOLE_WRITES'] = 'disposable'
        with open('q.log','w') as log:
            proc = subprocess.Popen(['./fujinet','-c',str(config),'-s',folder], cwd=loopback.dist,
                                    env=env, stdout=log, stderr=log)
            try:
                assert loopback.receive()[0] == 0xc1
                loopback.send(0xc7,100)
                time.sleep(.15)
                exercise(catalog, proc.pid)
                status = Path(f'/proc/{proc.pid}/status')
                if status.exists():
                    print(next(line for line in status.read_text().splitlines() if line.startswith('VmHWM:')))
            finally:
                proc.terminate()
                proc.wait(5)
        if capacity:
            with sqlite3.connect(books) as conn:
                assert conn.execute("SELECT id FROM tall WHERE v='q'").fetchall()==[(capacity[0],)]
                if capacity[1]==32:
                    assert conn.execute('SELECT title,first_name FROM books JOIN authors ON author=authors.id '
                                        'WHERE books.id=1').fetchone()==('New','Daniel')
        elif '--recovery' in sys.argv:
            with sqlite3.connect(books) as db:
                assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        elif '--async' in sys.argv:
            with sqlite3.connect(books) as conn:
                assert conn.execute('SELECT price FROM books WHERE id=1').fetchone()==(price+1,)
                assert conn.execute('SELECT * FROM tasks').fetchall()==[(1,8)]
        elif '--binary' in sys.argv:
            with sqlite3.connect(books) as conn:
                assert conn.execute('SELECT title FROM books WHERE id=1').fetchone()==(bytes(range(256))*16,)
        elif '--stream' in sys.argv:
            with sqlite3.connect(books) as conn:
                assert conn.execute('SELECT first_name,last_name FROM authors WHERE id=1').fetchone()==('DanielX','Green')
        elif '--raw-save' in sys.argv or '--release' in sys.argv:
            with sqlite3.connect(books) as conn:
                assert conn.execute('SELECT price FROM books WHERE id=1').fetchone()==(12.5,)
        elif '--bind' in sys.argv:
            with sqlite3.connect(books) as conn:
                assert conn.execute("SELECT price FROM books WHERE id=1").fetchone() == (16,)
                assert conn.execute("SELECT n,b,t FROM bound").fetchall() == [
                    (5,bytes(range(256)),"O'Connor'); DELETE FROM books; -- /* */")]
        elif '--reload' in sys.argv:
            with sqlite3.connect(books) as conn:
                assert conn.execute("SELECT price FROM books WHERE id=1").fetchone() == (14,)
        elif '--saves' in sys.argv:
            with sqlite3.connect(books) as conn:
                assert conn.execute("SELECT price FROM books WHERE id=1").fetchone() == (15,)
                assert conn.execute("SELECT first_name FROM authors WHERE id=1").fetchone() == ('Daniel',)
        elif writes and confirmed:
            with sqlite3.connect(books) as conn:
                assert conn.execute("SELECT * FROM counter").fetchall() == [(7,)]
                assert conn.execute("SELECT * FROM write_test").fetchall() == [(1,10)]
                assert not conn.execute("SELECT 1 FROM sqlite_schema WHERE name LIKE 'Q_%'").fetchall()
        else:
            assert original == books.read_bytes()


if __name__ == '__main__':
    main()
