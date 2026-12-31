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
from sql_schema import run, plan, table, column
from sql_status import create
from recovery import CurrentSession, read, write, receipt, net


@contextmanager
def isolated(folder, root, port):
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
    with (folder/'log').open('w') as log:
        proc = subprocess.Popen([dist/'fujinet', '-c', config, '-s', folder/'SD', '-u', f'http://127.0.0.1:{port}'],
                                cwd=folder, env=env, stdout=log, stderr=log)
        try:
            while net.receive()[0] != 0xc1:
                pass
            net.send(0xc7, 100)
            time.sleep(.2)
            yield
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
    create(target)
    with sqlite3.connect(target) as db:
        db.execute('create table base(id integer primary key,v integer)')
    db.close()
    with isolated(folder, root, port):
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
        create_sql=b'CREATE TABLE t(id INTEGER PRIMARY KEY,v INTEGER)'
        insert=b'INSERT INTO t VALUES(1,5)'
        if 'rollback' in sys.argv:
            console('X',b'BEGIN')
        console('X',create_sql)
        console('X',insert)
        h=console('X',b'SELECT v FROM t',name=b'r')
        if 'rollback' in sys.argv:
            console('X',b'ROLLBACK')
        c=CurrentSession()
        c.run(24,bytes([196,0])+b'orchard',2)
        op = table('more', [column('id')])
        if 'clean' in sys.argv:
            c.run(4,b'SELECT v FROM t',2)
            run(port, plan(port,op), 'complete')
            assert read('U',2,64)[31]==0
            c.run(75,bytes([1,0,0,0,1,0]),2)
            c.run(12,b'17',2)
            c.run(78,bytes([1,0,0,0]),2,error=18)
        elif set(sys.argv[3:]) & {'partial','transaction','dirty'}:
            if 'dirty' in sys.argv:
                c.run(4,b'SELECT v FROM t',2)
                c.run(75,bytes([1,0,0,0,1,0]),2)
                c.run(12,b'17',2)
            elif 'partial' in sys.argv:
                c.run(8,b'CREATE TABLE pending',2)
            else:
                c.run(4,b'BEGIN',2)
                c.run(4,b'UPDATE t SET v=23',2,phase='lost')
                run(port,plan(port,op),'unresolved')
                assert write('K',receipt(c.last))==b''
            if 'browser' in sys.argv:
                subprocess.run(['node',Path(__file__).with_name('conflict.cjs'),str(port)],check=True)
            body=plan(port,op)
            token=run(port,body,'conflict')['confirmation']
            assert run(port,dict(body,confirmation=token),'complete')['discarded']
            assert read('U',2,64)[31]==13
        else:
            if 'rollback' not in sys.argv:
                c.run(4,b'DROP TABLE t',2)
            c.run(4,create_sql,2)
            c.run(4,insert,2)
        console('W',bytes([1,0,0,0])+b'I'+bytes([2,0])+b'99',h)
        console('V',bytes(2),h)
        c=CurrentSession()
        c.run(24,bytes([196,0])+b'orchard',2)
        c.run(4,b'SELECT v FROM t',2)
        with sqlite3.connect(target) as db:
            assert db.execute('select * from t').fetchall()==[(1,5)]
            assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
        db.close()
