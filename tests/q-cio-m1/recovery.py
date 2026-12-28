"""Disposable PC process, NetSIO control runs and crash/restart checks."""
from pathlib import Path
from contextlib import contextmanager
import json
import os
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'examples/atari'))
import loopback as net


@contextmanager
def service(root, label, *, managed=False, upload_minutes=None):
    config = root/'test.ini'
    port = net.sock.getsockname()[1]
    config.write_text(f'[General]\nstatus_wait_enabled=0\n[BOIP]\nenabled=1\nhost=127.0.0.1\nport={port}\n')
    env = {k:v for k,v in os.environ.items() if not k.startswith('FUJINET_')}
    if upload_minutes is not None:
        env['FUJINET_QUERY_UPLOAD_MINUTES'] = str(upload_minutes)
    if managed:
        catalog = root/'catalog'
        catalog.mkdir(mode=0o700,exist_ok=True)
        env.update(FUJINET_QUERY_CATALOG='1', FUJINET_CONSOLE_ROOT=str(catalog))
    env.update(FUJINET_CONSOLE_DB=str(root/'books-demo.db'), FUJINET_QUERY_WRITES='disposable',
               FUJINET_DEMO_DB=str(Path('demo.db').resolve()), TMPDIR=str(root))
    with open(label+'.log','w') as log:
        proc = subprocess.Popen(['./fujinet','-c',str(config),'-s',str(root)],cwd=net.dist,
                                env=env,stdout=log,stderr=log)
        try:
            assert net.receive()[0]==0xc1
            net.send(0xc7,100)
            time.sleep(.15)
            print(label,proc.pid,port,net.peer,time.monotonic_ns(),time.time_ns(),flush=True)
            yield proc
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(5)


def stress(rounds, count, devices_only=False):
    requests = [(0x79,ord('H'),1,32),(0x31,ord('R'),1,128),
                (0x71,255,ord('R'),1),(0x79,ord('S'),0,16)]
    if devices_only:
        requests = requests[1:3]
    failures = 0
    for run in range(rounds):
        label = f'control-{run}'
        trace = []
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with sqlite3.connect(root/'books-demo.db') as db:
                db.execute('CREATE TABLE t(n)')
            db.close()
            with service(root,label) as proc:
                net.trace = trace
                try:
                    for i in range(count):
                        time.sleep(.002)  # Same inter-command gap as the ROM bridge.
                        device,cmd,aux,size = requests[(i+run)%len(requests)]
                        reply = net.sio(device,cmd,aux,size)
                        assert len(reply)==size
                except TimeoutError as exc:
                    failures += 1
                    print(label,'timeout',i,device,cmd,proc.poll(),exc,flush=True)
                else:
                    print(label,'complete',count,flush=True)
                finally:
                    net.trace = None
                    Path(label+'.json').write_text(json.dumps(trace))
    print('failed runs',failures,'of',rounds)
    return failures



class Faults:
    """Intercept individual ROM SIOV calls on one IOCB, preserving the real peer."""
    fault = None

    def sio(self, mem):
        cmd, direction, addr, _, size, aux = struct.unpack('<BBHHHH',bytes(mem[770:780]))
        cmd = chr(cmd)
        target = self.fault
        payload = bytes(mem[addr:addr+size]) if direction == 128 else None
        if target and target[0] == cmd:
            slot = payload[2] if payload else aux if cmd=='U' else aux >> 12
            if slot == self.slot:
                phase = target[1]
                if payload:
                    if self.original is None:
                        self.original = payload
                    assert payload == self.original
                if phase != 'before':
                    status = super().sio(mem)
                    if status != 1 or (cmd=='U' and mem[addr+30]==1):
                        return status
                else:
                    self.calls.append(cmd)
                self.remaining -= 1
                if not self.remaining:
                    self.fault = None
                if isinstance(phase,tuple):
                    index,value = phase
                    mem[addr+index] ^= value
                    return 1
                mem[771] = 138
                return 138
        return super().sio(mem)

    def recovery(self,cpu,call):
        mem = cpu.memory
        end = b'\x9b'
        mem[17] = 255
        def value():
            with sqlite3.connect(self.fixture) as db:
                return db.execute('SELECT price FROM write_test').fetchone()[0]
        def arm(ch,cmd,phase,n):
            self.slot = ch
            self.original = None
            self.fault = cmd,phase
            self.remaining = n
        def xio(op,a=0,b=0,error=1):
            base = 0x34a+16*ch
            mem[base:base+2] = [a,b]
            call(op,b'Q:'+end,expected=error,channel=ch)
        if self.scenario=='warm':
            for ch in (1,2):
                call(3,b'Q:books'+end,channel=ch)
            call(11,b'BEGIN'+end)
            call(11,b'UPDATE write_test SET price=price+100'+end)
            call(11,b'SELECT ',channel=2)
            before = value()
            top = cpu.WordAt(0x2e7)
            hook = cpu.WordAt(12)
            cpu.pc = hook
            cpu.stPushWord(0x1233)
            cpu.step()
            # Stand in for the previous DOSINI and the OS clearing open IOCBs.
            cpu.pc = cpu.stPopWord()+1
            mem[0x350] = mem[0x360] = 255
            for _ in range(2000):
                if cpu.pc==0x1234:
                    break
                cpu.step()
            assert cpu.pc==0x1234 and cpu.WordAt(12)==hook and cpu.WordAt(0x2e7)==top
            assert mem[0x31a:0x33b:3].count(81)==1
            arm(8,'T','after',1)
            start = len(self.calls)
            call(3,b'Q:books'+end)
            assert not self.fault and self.calls[start:start+3]==list('HTT')
            call(11,b'SELECT price FROM write_test'+end)
            assert call(5,length=16)==str(before).encode()+end
            print('warm',self.calls[start:],hex(top),value(),flush=True)
            return
        if self.scenario=='transport':
            ch = 1
            call(3,b'Q:books'+end,mode=4)
            for cmd,phase,n in [('T','before',1),('T','after',1),('U','after',1),
                                ('U','after',2),('K','before',1),('K','after',1)]:
                before = value()
                arm(ch,cmd,phase,n)
                start = len(self.calls)
                call(11,b'UPDATE write_test SET price=price+1'+end)
                xio(73,error=138 if n==2 else 1)
                if n==2:
                    assert 'K' not in self.calls[start:]
                    xio(73)
                assert not self.fault and value()==before+1
                print(cmd,phase,n,self.calls[start:],value(),flush=True)
            for ch,(cmd,phase) in enumerate([('K','before'),('K','after'),('T','before'),('T','after')],2):
                before = value()
                call(3,b'Q:books'+end,mode=4,channel=ch)
                arm(ch,cmd,phase,2)
                start = len(self.calls)
                call(11,b'UPDATE write_test SET price=price+1'+end,channel=ch,expected=138 if cmd=='T' else 1)
                if cmd=='K':
                    xio(73,error=138)
                elif phase=='after':
                    for _ in range(100):
                        if read('U',ch,64)[30]!=1:
                            break
                xio(69,4,7)
                assert call(5,length=8,channel=ch)==b'4'+end
                assert not self.fault and value()==before+(cmd=='K' or phase=='after')
                print('exhausted',cmd,phase,self.calls[start:],value(),flush=True)
            return
        if self.scenario=='close':
            ch = 1
            call(3,b'Q:books'+end,mode=6)
            call(11,b'SELECT 42'+end)
            arm(ch,'K','before',2)
            xio(72,1,error=138)
            assert not self.fault and self.original[30]==2
            xio(73)
            assert call(5,length=16)==b'42'+end
            arm(ch,'T','after',2)
            call(12,expected=138)
            assert not self.fault and self.original[3]==3
            call(3,b'Q:books'+end,mode=2)
            call(11,b'SELECT 7'+end)
            arm(ch,'Y','after',2)
            assert call(7,length=1,expected=138)==b''
            assert not self.fault
            print('lost K2 before receipt, lost CLOSE after receipt, reopened, Y timeout',flush=True)
            return
        if self.scenario=='sync':
            for ch,phase in enumerate([(0,1),(16,1),(29,1),(61,1),(30,1),(31,16),(34,128)],1):
                call(3,b'Q:books'+end,mode=16 if ch%2 else 0,channel=ch)
                before = value()
                start = len(self.calls)
                arm(ch,'U',phase,1)
                call(11,b'UPDATE write_test SET price=price+1'+end,channel=ch,expected=144)
                assert not self.fault and 'K' not in self.calls[start:]
                xio(69,4,7)
                assert call(5,length=8,channel=ch)==b'4'+end
                assert value()==before+1
                print('sync invalid U',phase,'UNKNOWN',self.calls[start:],value(),flush=True)
            return
        if self.scenario=='pages':
            call(3,b'Q:books'+end,mode=2,channel=7)
            for ch,kind in enumerate(('ordinary','temporary','raw','typed','fields','total'),1):
                mode = {'typed':10,'fields':34}.get(kind,2)
                call(3,b'Q:books'+end,mode=mode,channel=ch)
                row = b'a'*300
                call(11,b"SELECT '"+row+b"'"+end,channel=ch)
                if kind=='temporary':
                    xio(69,1,12)
                    row = b"SELECT '"+row+b"'"
                if kind=='raw':
                    xio(81,1)
                elif kind=='typed':
                    row = b'\1\0\3'+len(row).to_bytes(4,'little')+row
                else:
                    row += end
                arm(ch,'Y','after',1)
                assert call(7,length=17,channel=ch)==row[:17]
                assert not self.fault
                call(11,b'SELECT 9'+end,channel=7)
                assert call(5,length=8,channel=7)==b'9'+end
                assert call(7,length=207,channel=ch)==row[17:224]
                arm(ch,'Y',((16,3,20,30,28,24)[ch-1],1),1)
                assert call(7,length=1,channel=ch,expected=144)==b''
                assert not self.fault
                print('Y',kind,'224 exact, corrupt page refused',flush=True)
            return
        for ch,phase in enumerate([(28,1),(34,2),(31,1),(60,3),(32,128),(33,4),(35,1)],1):
            call(3,b'Q:books'+end,mode=4,channel=ch)
            before = value()
            call(11,b'UPDATE write_test SET price=price+1'+end,channel=ch)
            start = len(self.calls)
            arm(ch,'U',phase,1)
            xio(73,error=144)
            assert not self.fault and 'K' not in self.calls[start:]
            xio(69,4,7)
            assert call(5,length=8,channel=ch)==b'4'+end
            assert value()==before+1
            print('invalid U',phase,'UNKNOWN',self.calls[start:],value(),flush=True)


def write(cmd,data,fault=None):
    time.sleep(.002)
    return net.sio(121,ord(cmd),len(data),len(data),data,fault)


def read(cmd,slot,size):
    time.sleep(.002)
    return net.sio(121,ord(cmd),slot,size)


def receipt(data,action=1):
    return data[:20]+bytes(10)+bytes([action,0])


class Session:
    # Also used by the historical START-loss probe.
    major = 2
    profile = 0
    body = bytes(8)

    def __init__(self):
        self.token = read('H',self.profile,32)[4:12]
        self.seq = [0]*9
        reply = self.run(1,self.body,8)
        assert reply[48:56]==self.token
        self.token = reply[4:12]
        self.run(24,b'\xc4\0books')
        self.run(24,b'\xc0\0@catalog',1)

    def packet(self,op,body,slot=0,offset=0):
        self.seq[slot] += 1
        return struct.pack('<BBBB8sIIIIHBB',self.major,0,slot,op,self.token,int(slot!=8),
                           self.seq[slot],offset,len(body),len(body),3,0)+body

    def run(self,op,body,slot=0,offset=0,*,phase='control',error=0):
        data = self.packet(op,body,slot,offset)
        self.last = data
        if phase=='damage':
            for fault in ('short','checksum'):
                assert write('T',data,fault) is False
        assert write('T',data)==b''
        if phase=='replay' and body==b'UPDATE t SET v=v+1':
            # The test hub disappears after acceptance and returns on the same port.
            local = net.sock.getsockname()
            net.sock.close()
            net.sock = socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
            net.sock.bind(local)
            net.sock.settimeout(5)
            print('hub reopened',local,time.monotonic_ns(),flush=True)
        if phase!='control':
            assert write('T',data)==b''
        for _ in range(200):
            reply = read('U',slot,64)
            if reply[30]!=1:
                break
        assert reply[30:32]==bytes([3 if error else 2,error]),(body,reply)
        assert op==1 or reply[:20]==data[:20]
        if phase!='control':
            # Terminal reply discarded. Replay T and read the same terminal again.
            assert write('T',data)==b''
            assert read('U',slot,64)==reply
            changed = bytearray(data)
            changed[-1] ^= 1
            assert write('T',changed,'reject') is False
        if op in (4,78,79):
            ack = receipt(data)
            if phase!='control':
                for bad in (ack[:-1],ack[:4]+bytes(8)+ack[12:],receipt(data,3)):
                    assert write('K',bad,'reject') is False
            if phase!='lost':
                assert write('K',ack)==b''
                if phase!='control':
                    assert write('K',ack)==b''
                    assert write('K',receipt(data,2),'reject') is False
        return reply


class CurrentSession(Session):
    major = 3
    profile = 1
    body = struct.pack('<4H', 1, 1, 18, 0)


def inspect_db(path):
    db = sqlite3.connect(path)
    try:
        assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        return db.execute('SELECT * FROM t ORDER BY id').fetchall(), db.execute('PRAGMA schema_version').fetchone()[0]
    finally:
        db.close()


def exhausted_mutations(root,path):
    # This observer can still inspect the peer. The simulated client sees neither
    # of the two replies and abandons its session without trying a new operation.
    def abandon(op,body,slot=0):
        nonlocal client
        result = client.run(op,body,slot,phase='lost')
        old = client.last
        if loss=='U':
            assert read('U',slot,64)==result
        if loss=='K-after':
            for _ in range(2):
                assert write('K',receipt(old))==b''
        else:
            assert write('T',client.packet(3,b'',slot),'reject') is False
        client = CurrentSession()
        assert write('T',old,'reject') is False
        assert write('K',receipt(old),'reject') is False
        files = sorted(p.name for p in (root/'catalog').iterdir())
        print(loss,op,body,inspect_db(path),files,flush=True)
        return files

    client = CurrentSession()
    for loss in ('U','K-before','K-after'):
        rows,schema = inspect_db(path)
        price = rows[0][1]
        abandon(4,b'UPDATE t SET v=v+1')
        price += 1
        assert inspect_db(path)[0]==[(1,price)]
        abandon(4,b'INSERT INTO t VALUES(2,3)')
        assert inspect_db(path)[0]==[(1,price),(2,3)]
        abandon(4,b'DELETE FROM t WHERE id=2')
        assert inspect_db(path)[0]==[(1,price)]
        for sql in (b'CREATE TABLE extra(id INTEGER PRIMARY KEY)',
                    b'ALTER TABLE extra ADD COLUMN name TEXT',b'DROP TABLE extra'):
            abandon(4,sql)
            schema += 1
            assert inspect_db(path)[1]==schema
        for sql in (b'COMMIT',b'ROLLBACK'):
            client.run(4,b'BEGIN')
            client.run(4,b'UPDATE t SET v=v+1')
            abandon(4,sql)
            price += int(sql==b'COMMIT')
            assert inspect_db(path)[0]==[(1,price)]
        for op in (78,79):
            client.run(4,b'SELECT v FROM t')
            client.run(75,b'\1\0\0\0\1\0')
            price += 1
            client.run(12,str(price).encode())
            abandon(op,bytes([op==78,0,0,0]))
            assert inspect_db(path)[0]==[(1,price)]
        assert abandon(4,b'CREATE DATABASE scratch',1)==['fuji-scratch.db']
        assert not abandon(4,b'DROP DATABASE scratch CONFIRM scratch',1)


def process_tests():
    reference = []
    for phase in ('control','replay','kill-commit','kill-open','stop-open'):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root/'books-demo.db'
            with sqlite3.connect(path) as db:
                db.executescript('CREATE TABLE t(id INTEGER PRIMARY KEY,v INTEGER); INSERT INTO t VALUES(1,5);')
            db.close()
            with service(root,phase,managed=True) as proc:
                client = CurrentSession()
                if phase in ('control','replay'):
                    evidence = []
                    def test(op,body,slot=0,offset=0,error=0):
                        result = client.run(op,body,slot,offset,phase=phase,error=error)
                        fact = inspect_db(path),sorted(p.name for p in (root/'catalog').iterdir())
                        print(phase,op,body,result[30:32].hex(),result[60],fact,flush=True)
                        evidence.append((result[30:48],result[56:],fact))
                    for sql in (b'UPDATE t SET v=v+1',b'INSERT INTO t VALUES(2,3)',
                                b'DELETE FROM t WHERE id=2',b'CREATE TABLE extra(id INTEGER PRIMARY KEY)',
                                b'ALTER TABLE extra ADD COLUMN name TEXT',b'DROP TABLE extra',
                                b'BEGIN',b'UPDATE t SET v=v+1',b'COMMIT',
                                b'BEGIN',b'UPDATE t SET v=v+1',b'ROLLBACK'):
                        test(4,sql)
                    assert inspect_db(path)==([(1,7)],4)
                    test(4,b'INSERT INTO t VALUES(1,2)',error=2)
                    test(8,b'SELECT ')
                    test(4,b'v FROM t',offset=7)
                    for op,num in ((78,8),(79,9)):
                        test(75,b'\1\0\0\0\1\0')
                        test(12,str(num).encode())
                        test(op,bytes([op==78,0,0,0]))
                        assert inspect_db(path)[0]==[(1,num)]
                    test(4,b'CREATE DATABASE scratch',1)
                    assert evidence[-1][2][1]
                    test(4,b'DROP DATABASE scratch CONFIRM scratch',1)
                    assert not evidence[-1][2][1]
                    test(74,b'\1\1')
                    test(16,b'1')
                    test(17,b'2',offset=1)
                    test(4,b'SELECT ?')
                    assert read('Y',0,256)[32:35]==b'12\x9b'
                    test(4,b"SELECT 'old' AS v")
                    test(68,b'#1')
                    test(85,b'\1\0\0\0\2\3')
                    test(86,b'\1\0',offset=3)
                    test(21,b'!',offset=3)
                    test(87,b'',offset=4)
                    assert read('Y',0,256)[32:37]==b'old!\x9b'
                    test(68,b'#1')
                    test(85,b'\1\0\0\0\1\4')
                    test(86,b'\1\0')
                    test(21,b'Z')
                    test(9,b'')
                    assert read('Y',0,256)[32:37]==b'old!\x9b'
                    if phase=='control':
                        reference = evidence
                    else:
                        assert reference==evidence
                        exhausted_mutations(root,path)
                    continue
                client.run(4,b'UPDATE t SET v=v+1',phase='lost' if phase=='kill-commit' else 'damage')
                if phase!='kill-commit':
                    client.run(4,b'BEGIN')
                    client.run(4,b'UPDATE t SET v=v+10',phase='lost')
                old = client.last
                if phase.startswith('kill'):
                    proc.kill()
                    proc.wait(5)
            assert inspect_db(path)==([(1,6)],1)
            print(phase,'exit',proc.returncode,'files',sorted(p.name for p in root.iterdir()),flush=True)
            with service(root,phase+'-restart',managed=True):
                for cmd,data in [('T',old),('K',receipt(old)),('K',receipt(old,2))]:
                    assert write(cmd,data,'reject') is False
                fresh = CurrentSession()
                assert fresh.token!=client.token
                assert write('T',old,'reject') is False
                fresh.run(4,b'SELECT v FROM t')
                assert read('Y',0,256)[32:34]==b'6\x9b'
            assert inspect_db(path)==([(1,6)],1)
    print('Process recovery passed')


if __name__ == '__main__':
    args = sys.argv[1:]
    devices_only = args[:1] == ['--devices']
    if devices_only:
        args = args[1:]
    if args == ['--process'] and not devices_only:
        process_tests()
    elif len(args)==2 and all(arg.isdecimal() and int(arg)>0 for arg in args):
        raise SystemExit(bool(stress(int(args[0]),int(args[1]),devices_only)))
    else:
        raise SystemExit('usage: recovery.py --process | [--devices] ROUNDS COMMANDS_PER_ROUND')
