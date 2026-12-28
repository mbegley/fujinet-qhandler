"""One-minute configured idle rollback under repeated compatibility probes."""
from pathlib import Path
import sqlite3
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'q-cio-m1'))
from recovery import CurrentSession, read, service


def check(folder):
    path = folder/'books-demo.db'
    with sqlite3.connect(path) as db:
        db.executescript('CREATE TABLE t(id INTEGER PRIMARY KEY,v INTEGER); INSERT INTO t VALUES(1,5);')
    db.close()
    with service(folder, 'expiry', managed=True, upload_minutes=1):
        client = CurrentSession()
        client.run(4, b'BEGIN')
        client.run(4, b'UPDATE t SET v=6')
        start = time.monotonic()
        initial = read('H', 1, 32)
        checks = 0
        db = sqlite3.connect(path, timeout=0)
        try:
            while time.monotonic()-start < 65:
                assert read('H', 1, 32) == initial
                assert read('H', 0, 32)[15] == 1
                checks += 1
                try:
                    db.execute('BEGIN IMMEDIATE')
                except sqlite3.OperationalError as exc:
                    assert exc.sqlite_errorcode == sqlite3.SQLITE_BUSY
                    time.sleep(0.5)
                    continue
                elapsed = time.monotonic()-start
                assert 59 <= elapsed <= 65, elapsed
                assert db.execute('SELECT v FROM t').fetchone() == (5,)
                db.rollback()
                assert read('U', 0, 64)[31] == 13
                print(checks, 'probe pairs, rollback after', round(elapsed, 3), 'seconds')
                return
            raise AssertionError('writer lock persisted')
        finally:
            db.close()


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    with tempfile.TemporaryDirectory() as root:
        check(Path(root))
