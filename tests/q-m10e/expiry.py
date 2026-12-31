"""Use a disposable ON distribution and the firmware checkout as arguments."""
from contextlib import contextmanager
from pathlib import Path
import os
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(sys.argv[2]).resolve() / 'tests'))
from sql_rebuild import command, start, wait
from sql_admin import admin
from sql_status import create
from recovery import CurrentSession, read, write, receipt, net


@contextmanager
def isolated(folder, root, port, overrides=True):
    dist = Path(sys.argv[1]).resolve()
    shutil.copytree(dist/'data', folder/'data', dirs_exist_ok=True, ignore=shutil.ignore_patterns('fnpassword'))
    (folder/'SD').mkdir(exist_ok=True)
    config = folder/'test.ini'
    config.write_text('[General]\nstatus_wait_enabled=0\n[BOIP]\nenabled=1\nhost=127.0.0.1\n'
                      f'port={net.sock.getsockname()[1]}\n')
    env = {k:v for k,v in os.environ.items() if not k.startswith('FUJINET_')}
    env.update(FIXTURE_MODE='pace', FUJINET_QUERY_IDLE_MINUTES='1', FUJINET_QUERY_UPLOAD_MINUTES='1', FUJINET_QUERY_CATALOG='1', FUJINET_QUERY_MANAGED_WRITES='1',
               FUJINET_CONSOLE_ROOT=str(root), FUJINET_CONSOLE_WRITES='disposable',
               FUJINET_CONSOLE_DB=str(folder/'books-demo.db'), FUJINET_QUERY_WRITES='disposable')
    if not overrides:
        del env['FUJINET_QUERY_CATALOG'], env['FUJINET_QUERY_MANAGED_WRITES']
    if sys.argv[3]=='devices':
        env.update(LD_PRELOAD=str(Path('storage.so').resolve()),DELAY_US='1200000')
    with (folder/'log').open('w') as log:
        proc = subprocess.Popen([dist/'fujinet', '-c', config, '-s', folder/'SD', '-u', f'http://127.0.0.1:{port}'],
                                cwd=folder, env=env, stdout=log, stderr=subprocess.PIPE, stdin=subprocess.PIPE, bufsize=0)
        try:
            while net.receive()[0] != 0xc1:
                pass
            net.send(0xc7, 100)
            time.sleep(.2)
            yield proc
        finally:
            proc.terminate()
            proc.wait(5)
            assert proc.returncode == 0, proc.returncode


if not __debug__:
    raise SystemExit('assertions required')
with socket.socket() as sock:
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp)
    root = folder / 'catalog'
    root.mkdir(mode=0o700)
    create(folder / 'books-demo.db')
    target = root / 'fuji-orchard.db'
    with sqlite3.connect(target) as db:
        db.executescript('PRAGMA application_id=0x46554a49; CREATE TABLE "t" ("id" INTEGER, "v" INTEGER, PRIMARY KEY ("id"));')
        db.executemany('INSERT INTO t VALUES(?,5)',[(i,) for i in range(4096)])
    db.close()
    other=root/'fuji-other.db'
    with sqlite3.connect(other) as db:
        db.executescript('PRAGMA application_id=0x46554a49; CREATE TABLE independent(v); INSERT INTO independent VALUES(5)')
    db.close()
    with isolated(folder, root, port) as proc:
        def console(op,body=b'',handle=0,name=b''):
            st = read('I',0,32)
            seq = int.from_bytes(st[12:14],'little')+1
            if op=='X':
                body=bytes([len(name)])+name+len(body).to_bytes(2,'little')+body
            assert write('Q',st[4:12]+seq.to_bytes(2,'little')+op.encode()+handle.to_bytes(2,'little')+body)==b''
            for _ in range(200):
                st=read('I',0,32)
                if st[2]!=1: break
            print(op,body,st[2:4].hex())
            assert st[2:4] == bytes([3,3]) if op=='V' else st[2]==2
            return int.from_bytes(st[14:16],'little')
        console('U',b'orchard')
        h=console('X',b'SELECT v FROM t WHERE id=1',name=b'r')
        c=CurrentSession()
        c.run(24,bytes([196,0])+b'orchard',2)
        c.run(4,b'SELECT v FROM t WHERE id=1',2)
        from sql_advanced import rebuild,table,column,plan,post,API
        from sql_status import request
        import json,secrets
        def packet():
            def shape(flag):
                return table('t',[column('id'),column('v',required=flag)],primary=['id'])
            return plan(port,rebuild(shape(False),shape(True)))
        def begin(body):
            body['id']=secrets.token_hex(12)
            post(port,body,path=API)
        def finish(body,active=False):
            for _ in range(2000):
                result=json.loads(request(port,API+'/'+body['id'],status=(200,202))[0])
                if result['state']!='pending' or active and result.get('phase')=='copying':
                    print(result)
                    return result
                time.sleep(.001)
            raise AssertionError(result)
        def submit(body):
            global result
            begin(body)
            result=finish(body)
            return result['state']
        c.run(24,bytes([196,0])+b'other',3)
        c.run(4,b'BEGIN',3)
        c.run(4,b'UPDATE independent SET v=22',3)
        c.run(8,b'SELECT pending',0)
        start=time.monotonic()
        while time.monotonic()-start < 58.6:
            read('H',1,32)
            time.sleep(.3)
        body=packet()
        begin(body)
        assert finish(body,True)['state']=='pending'
        for _ in range(6):
            time.sleep(.3)
            read('H',1,32)
        assert finish(body,True)['state']=='pending'
        for slot in (0,2,3):
            st=read('U',slot,64)
            print(slot,st[31],time.monotonic()-start,flush=True)
            assert st[31]==13
        with sqlite3.connect(other,timeout=0) as db:
            db.execute('BEGIN IMMEDIATE')
            assert db.execute('SELECT * FROM independent').fetchall()==[(5,)]
            db.rollback()
        db.close()
        assert finish(body,True)['state']=='pending'
        assert finish(body)['state']=='complete'
        print('expiry passed')
