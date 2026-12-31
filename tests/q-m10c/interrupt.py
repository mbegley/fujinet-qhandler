"""Crash only our own disposable child while journal fsync is paused."""
import os
from pathlib import Path
import secrets
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time

from sql_schema import API, column, inspect, plan, post, run, table
from sql_status import create, instance, request

if not __debug__:
    raise SystemExit('assertions required')
dist, shim = (Path(a).resolve() for a in sys.argv[1:])
with tempfile.TemporaryDirectory() as tmp, socket.socket() as sock, socket.socket(type=socket.SOCK_DGRAM) as hub:
    folder = Path(tmp)
    root = folder / 'catalog'
    root.mkdir(mode=0o700)
    path = root / 'fuji-side.db'
    create(path)
    (folder/'SD').mkdir()
    shutil.copytree(dist/'data', folder/'data', ignore=shutil.ignore_patterns('fnpassword'))
    hub.bind(('127.0.0.1',0))
    sock.bind(('127.0.0.1',0))
    port = sock.getsockname()[1]
    sock.close()
    cfg = folder/'test.ini'
    cfg.write_text('[General]\nconfigenabled=0\n[BOIP]\nenabled=1\nhost=127.0.0.1\nport=%d\n'%hub.getsockname()[1])
    env = {k:v for k,v in os.environ.items() if not k.startswith('FUJINET_')}
    env.update(LD_PRELOAD=str(shim), SYNC_GATE='arm', FUJINET_CONSOLE_ROOT=str(root), FUJINET_QUERY_MANAGED='1')
    with subprocess.Popen([dist/'fujinet','-c',cfg,'-s',folder/'SD','-u',f'http://127.0.0.1:{port}'],
                          cwd=folder,env=env,stdout=subprocess.DEVNULL) as child:
        try:
            for _ in range(100):
                try:
                    request(port,'/test')
                    break
                except ConnectionRefusedError:
                    time.sleep(.05)
            definition = table('interrupted',[column('id')])
            body = plan(port,definition,'side')
            (folder/'arm').touch()
            post(port,dict(body,id=secrets.token_hex(12)),path=API)
            for _ in range(400):
                if (folder/'held').exists():
                    break
                time.sleep(.005)
            assert (folder/'held').exists()
        finally:
            child.kill()
    with sqlite3.connect(path) as db:
        assert db.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
        assert not db.execute("SELECT 1 FROM sqlite_schema WHERE name='interrupted'").fetchall()
        assert db.execute('SELECT * FROM hidden').fetchall()==[('private-value',)]
    db.close()
    with instance(dist, folder, CONSOLE_ROOT=root, QUERY_MANAGED=1) as port:
        run(port,body,'stale')
        retry = plan(port,definition,'side')
        post(port,dict(retry,id=secrets.token_hex(12)),path=API)
        time.sleep(.3)
        assert sum(t[0]=='interrupted' for t in inspect(port,'side')['tables'])==1
        run(port,retry,'stale')
print('Interrupted journal sync, stale ticket and disconnected apply passed')
