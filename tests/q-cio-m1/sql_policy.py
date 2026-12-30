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
        db.executescript('create table t(id integer primary key,v integer);insert into t values(1,5)')
    db.close()
    with isolated(folder, root, port):
        client = CurrentSession()
        client.run(24, b'\xc4\x00orchard', 2)

        def apply(level, expect='complete', confirmation=''):
            a = admin(port)
            item = next((i for i in a['policies'] if i['name'] == 'orchard'))
            job = dict(item, access=level, revision=a['saved']['revision'], id=secrets.token_hex(12), confirmation=confirmation)
            post(port, job)
            for _ in range(120):
                ops = admin(port)['operations']
                if ops and ops[-1]['id'] == job['id']:
                    break
                time.sleep(0.02)
            print(ops[-1]['state'], level, flush=True)
            assert ops[-1]['state'] == expect, ops[-1]
            return ops[-1]['confirmation']
        client.run(4, b'BEGIN', 2)
        client.run(4, b'UPDATE t SET v=8', 2, phase='lost')
        apply('read', 'unresolved')
        assert write('K', receipt(client.last)) == b''
        token = apply('read', 'conflict')
        client.run(4, b'UPDATE t SET v=9', 2)
        token = apply('read', 'conflict', token)
        pending = folder / 'test.ini.sql.new'
        pending.touch()
        apply('read', 'failed', token)
        pending.unlink()
        apply('read', 'complete', token)
        assert read('U', 2, 64)[31] == 13
        with sqlite3.connect(target, timeout=0) as db:
            assert db.execute('select v from t').fetchone() == (5,)
        client.run(4, b'SELECT 1')
        apply('write')
        client = CurrentSession()
        client.run(24, b'\xc4\x00orchard', 2)
        client.run(4, b'SELECT v FROM t', 2)
        apply('read')
        assert read('U', 2, 64)[33] & 2
        apply('write')
        assert read('U', 2, 64)[33] & 2
        client.run(4, b'UPDATE t SET v=33', 2, error=10)
        client.run(4, b'CREATE TABLE denied(i)', 2, error=10)
        client.run(78, b'\x01\x00\x00\x00', 2, error=10)
        apply('disabled')
        assert read('U', 2, 64)[31] == 13
        client.run(4, b'SELECT 2')
        apply('write')
        client = CurrentSession()
        client.run(24, b'\xc4\x00orchard', 2)
        client.run(4, b'SELECT v FROM t', 2)
        client.run(75, b'\x01\x00\x00\x00\x01\x00', 2)
        client.run(12, b'19', 2)
        token = apply('read', 'conflict')
        apply('read', 'complete', token)
        assert read('U', 2, 64)[31] == 13
        with sqlite3.connect(target) as db:
            assert db.execute('select v from t').fetchone() == (5,)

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
        console('X', b'SELECT v FROM t')
        console('X', b'UPDATE t SET v=99', False)
        apply('write')
        console('X', b'CREATE TABLE denied(i)', False)
        console('U', b'orchard')
        console('X', b'BEGIN')
        console('X', b'UPDATE t SET v=42')
        token = apply('disabled', 'conflict')
        apply('disabled', 'complete', token)
        console('U', b'orchard', False)
        with sqlite3.connect(target) as db:
            assert db.execute('select v from t').fetchone() == (5,)
        apply('write')
        client = CurrentSession()
        client.run(4, b'DROP DATABASE orchard CONFIRM orchard', 1)
        client.run(4, b'CREATE DATABASE orchard', 1)
        time.sleep(1.1)
        assert admin(port)['policies'][0]['access'] == 'write'
        client.run(24, b'\xc4\0orchard', 2)
        client.run(8, b'CREATE TABLE pending', 2)
        token = apply('read', 'conflict')
        apply('read', 'complete', token)
        assert read('U', 2, 64)[31] == 13
        apply('write')
        from sql_catalog import operation

        def rename(src, dst, state='complete', token=''):
            return operation(port, 'rename', src, dst, state, token)['confirmation']

        client = CurrentSession()
        client.run(24, b'\xc4\0orchard', 2)
        client.run(4, b'CREATE TABLE t(id INTEGER PRIMARY KEY,v INTEGER)', 2)
        client.run(4, b'INSERT INTO t VALUES(1,5)', 2)
        client.run(4, b'SELECT v FROM t', 2)
        token = rename('orchard', 'harvest', 'conflict')
        assert read('U', 2, 64)[31] == 0
        client.run(75, b'\1\0\0\0\1\0', 2)
        client.run(12, b'17', 2)
        token = rename('orchard', 'harvest', 'conflict', token)
        rename('orchard', 'harvest', token=token)
        assert read('U', 2, 64)[31] == 13
        client.run(4, b'SELECT 4')
        with sqlite3.connect(root/'fuji-harvest.db') as db:
            assert db.execute('SELECT v FROM t').fetchone() == (5,)
        db.close()
        client = CurrentSession()
        client.run(24, b'\xc4\0harvest', 2)
        client.run(4, b'BEGIN', 2)
        client.run(4, b'UPDATE t SET v=23', 2, phase='lost')
        rename('harvest', 'orchard', 'unresolved')
        assert write('K', receipt(client.last)) == b''
        token = rename('harvest', 'orchard', 'conflict')
        rename('harvest', 'orchard', token=token)
        with sqlite3.connect(target) as db:
            assert db.execute('SELECT v FROM t').fetchone() == (5,)
        db.close()
        console('U', b'orchard')
        console('X', b'SELECT v FROM t')
        console('X', b'BEGIN')
        console('X', b'UPDATE t SET v=9')
        token = rename('orchard', 'harvest', 'conflict')
        rename('orchard', 'harvest', token=token)
        console('U', b'harvest')
        token = operation(port, 'drop', 'harvest', expected='conflict')['confirmation']
        operation(port, 'drop', 'harvest', confirmation=token)
        assert not (root/'fuji-harvest.db').exists()
        operation(port, 'create', destination='orchard')
        client = CurrentSession()
        client.run(24, b'\xc4\0orchard', 2)
        client.run(8, b'CREATE TABLE partial', 2)
        token = operation(port, 'drop', 'orchard', expected='conflict')['confirmation']
        pending.touch()
        result = operation(port, 'drop', 'orchard', expected='failed', confirmation=token)
        pending.unlink()
        assert result['discarded'] and target.exists()
        assert read('U', 2, 64)[31] == 13
        operation(port, 'drop', 'orchard')
        client.run(4, b'CREATE DATABASE orchard', 1)
        def browser_jobs():
            for i in range(4):
                operation(port, 'create', destination=f'web{i}')
                operation(port, 'drop', f'web{i}')

        # Admission pauses while the worker changes the catalog. Retry the
        # identical SIO frame, including the original sequence and receipt.
        def exchange(fn, *args):
            for _ in range(20):
                reply = fn(*args)
                if reply is not False:
                    return reply
                time.sleep(.01)
            raise AssertionError('persistent refusal during catalog change')

        with ThreadPoolExecutor(max_workers=1) as pool:
            jobs = pool.submit(browser_jobs)
            for i in range(4):
                for sql in (f'CREATE DATABASE app{i}', f'DROP DATABASE app{i} CONFIRM app{i}'):
                    packet = client.packet(4, sql.encode(), 1)
                    assert exchange(write, 'T', packet, 'reject') == b''
                    for _ in range(200):
                        response = exchange(read, 'U', 1, 64)
                        if response[30] != 1:
                            break
                    assert response[:20] == packet[:20] and response[30:32] == bytes([2, 0])
                    assert exchange(write, 'K', receipt(packet), 'reject') == b''
            jobs.result()
        assert target.exists() and not list(root.glob('fuji-web*.db')) and not list(root.glob('fuji-app*.db'))
        print('Q and console lifecycle checks passed')
        print('active checks passed')

    with isolated(folder, root, port, overrides=False):
        saved = admin(port)['saved']
        settings = dict(saved, managed=True, writes=True, catalog=True)
        data = change(port, settings)
        client = CurrentSession()
        client.run(24, b'\xc4\0orchard', 2)
        client.run(4, b'CREATE TABLE fresh(id INTEGER)', 2)
        data = change(port, dict(data['saved'], writes=False))
        assert read('U', 2, 64)[33] & 2
        client.run(4, b'INSERT INTO fresh VALUES(1)', 2, error=10)
        data = change(port, dict(data['saved'], managed=False, catalog=False))
        assert read('U', 2, 64)[31] == 13
        assert read('U', 1, 64)[31] == 13
        client.run(4, b'SELECT 3')
        print('global grants passed')
