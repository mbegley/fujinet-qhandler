"""Use a disposable ON distribution and the firmware checkout as arguments."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
import os
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, str(Path(sys.argv[2]).resolve() / 'tests'))
from sql_admin import admin, post, change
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
    with (folder/'log').open('w') as log:
        proc = subprocess.Popen([dist/'fujinet', '-c', config, '-s', folder/'SD', '-u', f'http://127.0.0.1:{port}'],
                                cwd=folder, env=env, stdout=log, stderr=log)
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
    create(target)
    with sqlite3.connect(target) as db:
        db.executescript('create table t(id integer primary key,v integer);insert into t values(1,5)')
    db.close()
    with isolated(folder, root, port) as proc:
        client = CurrentSession()
        client.run(24, b'\xc4\x00orchard', 2)
        def console(op, body=b'', ok=True):
            st = read('I', 0, 32)
            seq = int.from_bytes(st[12:14], 'little') + 1
            if op == 'X':
                body = bytes(1) + len(body).to_bytes(2, 'little') + body
            assert write('Q', st[4:12] + seq.to_bytes(2, 'little') + op.encode() + bytes(2) + body) == b''
            for _ in range(200):
                st = read('I', 0, 32)
                if st[2] != 1:
                    break
            assert st[2] == (2 if ok else 3), (op, body, st)
        console('U', b'orchard')
        from sql_transfer import Client
        import re
        c=Client(port)
        blob=(b'a,b,'+b'x'*1018+b'\r\n')*16384
        def csv():
            c.upload(blob)
            assert c.preview(header=False)['records']==16384
            c.cancel()
        def sample():
            p=Path('/proc')/str(proc.pid)
            return int(re.search(r'VmRSS:\s+(\d+)',(p/'status').read_text())[1]), len(list((p/'fd').iterdir()))
        def exercise():
            start=time.monotonic()
            client.run(4,b'SELECT v FROM t',2)
            console('X',b'SELECT v FROM t')
            assert any(net.sio(0x31,ord('R'),1,128))
            assert net.sio(0x71,255,ord('R'),1)==b'@'
            return round(1000*(time.monotonic()-start),2)
        print('idle max ms',max(exercise() for _ in range(12)),sample(),flush=True)
        with ThreadPoolExecutor(1) as pool:
            future=pool.submit(csv)
            measurements=[]
            while not future.done():
                measurements.append((exercise(),*sample()))
                time.sleep(.02)
            future.result()
        print('loaded rounds, peaks ms RSS FD, final',len(measurements),list(map(max,zip(*measurements))),sample())
        with sqlite3.connect(target) as db:
            assert db.execute('select * from t').fetchall()==[(1,5)]
            assert db.execute('pragma integrity_check').fetchall()==[('ok',)]
