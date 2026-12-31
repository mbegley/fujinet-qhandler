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
    env.update(FUJINET_QUERY_CATALOG='1', FUJINET_QUERY_MANAGED_WRITES='1',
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
            assert st[2:4] == bytes([3,3]) if op=='V' and handle not in handles else st[2]==2
            return int.from_bytes(st[14:16],'little')
        console('X',b'CREATE TABLE other(id INTEGER PRIMARY KEY, v INTEGER)')
        console('X',b'INSERT INTO other VALUES(1,1),(2,2)')
        handles=[]
        for i in (1,2):
            handle=console('X',b'SELECT v FROM other WHERE id='+str(i).encode(),name=b'h'+str(i).encode())
            console('W',bytes([1,0,0,0])+b'I'+bytes([2,0])+str(40+i).encode(),handle)
            handles.append(handle)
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
            for _ in range(300):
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
        body=packet()
        mode=sys.argv[3]
        if mode=='devices':
            (folder/'arm').touch()
            begin(body)
            assert finish(body,True)['state']=='pending'
            assert any(net.sio(0x31,ord('R'),1,128))
            net.network()
            assert finish(body,True)['state']=='pending'
            assert finish(body)['state']=='limit'
            with sqlite3.connect(target) as db:
                assert db.execute('pragma table_info(t)').fetchall()[1][3]==0
                assert db.execute('pragma integrity_check').fetchone()==('ok',)
            db.close()
            print('D1 N1 passed during delayed copy')
            sys.exit(0)
        if mode in ('unrelated','reset'):
            c.run(4,b'CREATE TABLE work(id INTEGER PRIMARY KEY,v INTEGER)')
            c.run(4,b'INSERT INTO work VALUES(1,7)')
            c.run(4,b'BEGIN')
            c.run(4,b'UPDATE work SET v=8',phase='lost')
            ack=receipt(c.last)
            begin(body)
            assert finish(body,True)['state']=='pending'
            assert write('K',ack)==b''
            if mode=='reset':
                c=CurrentSession()
            else:
                c.run(4,b'DROP DATABASE orchard CONFIRM orchard',1,error=7)
                c.run(4,b'COMMIT')
                c.run(4,b'SELECT v FROM work')
                c.run(75,bytes([1,0,0,0,1,0]))
                c.run(12,b'9')
                c.run(78,bytes([1,0,0,0]))
                c.run(4,b'CREATE TABLE concurrent(x)')
            assert finish(body)['state']=='complete'
            with sqlite3.connect(folder/'books-demo.db') as db:
                assert db.execute('SELECT v FROM work').fetchone()==(7 if mode=='reset' else 9,)
                assert db.execute('pragma integrity_check').fetchone()==('ok',)
            db.close()
        elif mode in ('clean','open'):
            begin(body)
            assert finish(body,True)['state']=='pending'
            if mode=='clean': c.run(4,b'UPDATE t SET v=6',2,error=7)
            if mode=='open': c.run(24,bytes([196,0])+b'orchard',3,error=7)
            assert finish(body)['state']=='complete'
            c.run(75,bytes([1,0,0,0,1,0]),2)
            c.run(12,b'17',2)
            c.run(78,bytes([1,0,0,0]),2,error=18)
        else:
            if mode=='console':
                console('X',b'BEGIN')
                console('X',b'UPDATE t SET v=42 WHERE id=1')
            elif mode=='partial':
                c.run(8,b'CREATE TABLE pending',2)
            elif mode=='transaction':
                c.run(4,b'BEGIN',2)
                c.run(4,b'UPDATE t SET v=23',2,phase='lost')
                assert submit(body)=='unresolved'
                assert write('K',receipt(c.last))==b''
                body=packet()
            elif mode in ('dirty','invalid'):
                if mode=='invalid':
                    with sqlite3.connect(target) as db:
                        db.execute('UPDATE t SET v=NULL WHERE id=17')
                    db.close()
                c.run(75,bytes([1,0,0,0,1,0]),2)
                c.run(12,b'17',2)
            assert submit(body)=='conflict'
            force=dict(body,confirmation=result['confirmation'])
            if mode=='invalid':
                assert submit(force)=='constraint'
                assert result['discarded'] and result['validation']['invalid']==1
                with sqlite3.connect(target) as db:
                    assert db.execute('SELECT v FROM t WHERE id=17').fetchone()==(None,)
                    assert db.execute('pragma table_info(t)').fetchall()[1][3]==0
                    assert db.execute('pragma integrity_check').fetchone()==('ok',)
                db.close()
                print('Force preserved invalid NULL and old definition')
                sys.exit(0)
            assert submit(force)=='complete'
            assert read('U',2,64)[31]==(0 if mode=='console' else 13)
        console('U',b'demo')
        for handle in handles:
            console('V',bytes(2),handle)
        with sqlite3.connect(folder/'books-demo.db') as db:
            assert db.execute('SELECT v FROM other ORDER BY id').fetchall()==[(41,),(42,)]
            assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        db.close()
        console('U',b'orchard')
        console('W',bytes([1,0,0,0])+b'I'+bytes([2,0])+b'99',h)
        console('V',bytes(2),h)
        c=CurrentSession()
        c.run(24,bytes([196,0])+b'orchard',2)
        c.run(4,b'SELECT v FROM t WHERE id=1',2)
        with sqlite3.connect(target) as db:
            assert db.execute('SELECT count(*) FROM t WHERE v=5').fetchone()==(4096,)
            assert db.execute('pragma table_info(t)').fetchall()[1][3]==1
            assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
        db.close()
        print(mode,'passed')
