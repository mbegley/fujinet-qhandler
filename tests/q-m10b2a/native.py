"""Run in a disposable directory containing the canonical QDEV.COM and gate.so."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import shutil
import threading
import os, socket, sqlite3, struct, subprocess, sys, tempfile, time
import rom_test as rom
from sql_admin import admin, change
from sql_catalog import operation
from sql_status import view

if not __debug__:
    raise SystemExit("Run with assertions enabled")
assert hashlib.sha256(Path("QDEV.COM").read_bytes()).hexdigest() == (
    "4361df250c6c3590136298c6865ac2d43bd542a556a805f3b6b3dc30c9ef3e98")
net = rom.loopback
sys.argv.append('--release')
assets, dist = map(Path, sys.argv[1:3])
rom.probe.basic = rom.probe.rom(assets/'ATARIBAS.ROM',8192,0x7d684184)
rom.probe.osrom = rom.probe.rom(assets/'ATARIXL.ROM',16384,0x1f9cd270)
end = bytes([155])

def job(action):
    if action == 'settings':
        return change(port,dict(admin(port)['saved'],rows=123))
    if action == 'policy':
        info = admin(port)
        p = next(x for x in info['policies'] if x['name']=='side')
        return change(port,dict(p,revision=info['saved']['revision'],access='read'))
    if action == 'create':
        return operation(port,'create',destination='side')
    if action == 'rename':
        return operation(port,'rename','side','other')
    return operation(port,'drop','other')

class Driver(rom.NativeHandler):
    armed = None
    retry = None
    def arm(self, cmd, action, attempts=1):
        assert not self.armed
        self.armed = cmd
        self.action = action
        self.remaining = attempts
        self.original = None

    def sio(self, mem):
        self.mem = mem
        dev,unit,c,d,addr,timeout,size,aux = struct.unpack('<BBBBHHHH',bytes(mem[768:780]))
        cmd = chr(c)
        self.calls.append(cmd)
        body = bytes(mem[addr:addr+size]) if d==128 else None
        frame = (cmd,aux,size,body)
        active = cmd == self.armed and not (cmd == 'T' and body[3] == 1)
        if active:
            if self.original is None:
                self.original = frame
                if self.action != 'loss':
                    (folder/'arm').touch()
                    self.task = pool.submit(job,self.action)
                    for _ in range(2000):
                        if (folder/'held').exists():
                            break
                        if self.task.done():
                            raise AssertionError(self.task.result())
                        time.sleep(.001)
                    assert (folder/'held').exists()
                    if cmd == 'Y':
                        assert any(net.sio(0x31,ord('R'),1,128))
                        net.network()
                        print('D1 and N1 ok during fence')
            assert frame == self.original
        if getattr(self,'retry',None):
            assert self.retry == frame
            self.retry = None
        time.sleep(.002)
        reply = net.sio(dev,c,aux,size,body,'reject' if body else None)
        rejected = reply is False
        assert reply is not None
        print(time.monotonic_ns(),cmd,aux,(body or reply or b'').hex(), 'refused' if rejected else 'accepted', self.action if active else '-',flush=True)
        if active:
            assert rejected == (self.action != 'loss')
            self.remaining -= 1
            if not self.remaining:
                self.armed = None
                if self.action != 'loss':
                    (folder/'held').unlink()
                    self.task.result(timeout=4)
                    print('job',self.action,'complete')
                if not persistent:
                    self.retry = frame
            mem[771] = 138 if not rejected else (144 if body else 139)
            return mem[771]
        if rejected and ('stress' in sys.argv or 'transactions' in sys.argv):
            self.retry = frame
            mem[771] = 144 if body else 139
            return mem[771]
        if rejected and getattr(self,"invalidated",False):
            assert cmd == "T"
            mem[771] = 144
            return 144
        assert not rejected
        if body is None:
            assert len(reply)==size
            mem[addr:addr+size]=reply
        mem[771]=1
        return 1

    def measure(self,call):
        def sql(text,expected=1):
            print('CIO expected',text,expected,flush=True)
            call(11,text.encode()+end,expected=expected)
            assert not self.armed and not self.retry
            print('CIO returned',expected)
        def xio(code,a=0):
            self.mem[0x35a:0x35c]=[a,0]
            call(code,b'Q:'+end)
        def value():
            with sqlite3.connect(target.as_uri()+'?mode=ro',uri=True) as db:
                assert db.execute('pragma integrity_check').fetchone()==('ok',)
                v=db.execute('select v from t').fetchone()[0]
            db.close()
            print('independent',v)
            return v
        if 'stress' in sys.argv or 'transactions' in sys.argv:
            def cycle():
                for _ in range(10):
                    for action in ('create','rename','drop'):
                        start=time.monotonic_ns()
                        result=job(action)
                        print('web',action,start,time.monotonic_ns(),result['state'],flush=True)
            if 'stress' in sys.argv:
                self.background=pool.submit(cycle)
            call(3,b'Q:work'+end)
            if 'transactions' in sys.argv:
                self.background=pool.submit(cycle)
            for i in range(25):
                sql('BEGIN')
                sql('UPDATE t SET v=v+1')
                sql('COMMIT')
                sql('SELECT v FROM t')
                assert call(5,length=32)==str(i+6).encode()+end
            self.background.result()
            call(12)
            assert value()==30
            assert not self.retry
            return
        if gated and not persistent:
            self.arm('T','create')
        call(3,b'Q:work'+end)
        assert not self.armed and not self.retry
        if persistent:
            self.arm(persistent,'create',2)
            sql('UPDATE t SET v=v+1',139 if persistent=='U' else 144)
            time.sleep(.05)
            assert value()==(5 if persistent=='T' else 6)
            self.mem[0x35a:0x35c]=[4,7]
            call(69,b"Q:"+end)
            outcome = call(5,length=8)
            print("outcome",outcome)
            assert outcome == b'4'+end
            if persistent != 'T':
                operation(port,'rename','work','moved','unresolved')
            return
        if not watching:
            self.arm('U','policy' if gated else 'loss')
        sql('SELECT v FROM t')
        if not watching:
            self.arm('Y','settings' if gated else 'loss')
        assert call(5,length=32)==b'5'+end
        if gated:
            self.arm('K','rename')
        sql('UPDATE t SET v=v+1')
        assert value()==6
        if not watching:
            self.arm('T','loss')
        sql('UPDATE t SET v=v+1')
        assert value()==7
        sql('SELECT v FROM t')
        xio(75,1)
        sql('17')
        if gated:
            self.arm('T','drop')
        xio(78)
        assert value()==17
        if gated:
            self.arm('U','create')
        sql('BEGIN')
        if gated:
            self.arm('T','rename')
        sql('UPDATE t SET v=v+1')
        assert value()==17
        if not watching:
            self.arm('K','drop' if gated else 'loss')
        sql('COMMIT')
        assert value()==18
        sql('SELECT v FROM t')
        xio(75,1)
        sql('77')
        call(3,b'Q:books'+end,channel=2,mode=2)
        call(11,b'SELECT 123'+end,channel=2)
        preview=operation(port,'rename','work','moved','conflict')
        assert preview['connections'] and preview['confirmation']
        operation(port,'rename','work','moved',confirmation=preview['confirmation'])
        assert call(5,length=32,channel=2)==b'123'+end
        call(12,channel=2)
        with sqlite3.connect(root/'fuji-moved.db') as db:
            assert db.execute('select v from t').fetchone()==(18,)
            assert db.execute('pragma integrity_check').fetchone()==('ok',)
        db.close()
        self.invalidated = True
        sql('SELECT 1',144)
        print('completed')

watching = 'poll' in sys.argv
gated = 'gate' in sys.argv
persistent = next((a for a in sys.argv if a in ('T','U','K')),None)
with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(1) as pool:
    folder = Path(tmp)
    shutil.copytree(dist/"data",folder/"data",ignore=shutil.ignore_patterns("fnpassword"))
    root = folder/'catalog'
    root.mkdir(mode=0o700)
    (folder/'SD').mkdir()
    target = root/'fuji-work.db'
    with sqlite3.connect(target) as db:
        db.executescript('PRAGMA application_id=0x46554a49; CREATE TABLE t(id INTEGER PRIMARY KEY,v INTEGER); INSERT INTO t VALUES(1,5)')
    db.close()
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    cfg=folder/'test.ini'
    cfg.write_text('[General]\nstatus_wait_enabled=0\n[BOIP]\nenabled=1\nhost=127.0.0.1\nport=%d\n'%net.sock.getsockname()[1])
    env={k:v for k,v in os.environ.items() if not k.startswith('FUJINET_')}
    env.update(FUJINET_QUERY_MANAGED='1',FUJINET_QUERY_MANAGED_WRITES='1',FUJINET_CONSOLE_ROOT=str(root))
    books=folder/'books.db'
    with sqlite3.connect(books) as db:
        db.execute('create table test(id)')
    db.close()
    env.update(FUJINET_CONSOLE_DB=str(books))
    if gated:
        env.update(LD_PRELOAD=str(Path('gate.so').resolve()),SYNC_GATE='arm')
    with open('device.log','w') as log:
        proc = subprocess.Popen([dist/'fujinet','-c',cfg,'-s',folder/'SD','-u',f'http://127.0.0.1:{port}'],env=env,cwd=folder,stdout=log,stderr=log)
        try:
            assert net.receive()[0]==0xc1
            net.send(0xc7,100)
            time.sleep(.15)
            assert admin(port)['policies']
            stop = threading.Event()
            def monitor():
                while not stop.wait(.004):
                    print('poll',time.monotonic_ns(),view(port)['state'],time.monotonic_ns())
            watcher=pool.submit(monitor) if 'poll' in sys.argv else None
            try:
                driver = Driver()
                rom.probe.run('',handler=driver)
            finally:
                stop.set()
                if hasattr(driver, 'background'):
                    driver.background.result()
            if watcher:
                watcher.result()
        finally:
            (folder/'held').unlink(missing_ok=True)
            proc.terminate()
            proc.wait(5)
            if "transactions" in sys.argv or "stress" in sys.argv:
                with sqlite3.connect(target.as_uri()+"?mode=ro",uri=True) as db:
                    print("post-stop",db.execute("select v from t").fetchall(),db.execute("pragma integrity_check").fetchone(),flush=True)
                db.close()
