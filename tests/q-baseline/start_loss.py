"""Historical wire 2.0 experiment. Run only against an isolated pinned PC build."""
from pathlib import Path
import sqlite3
import struct
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'q-cio-m1'))
from recovery import Session, read, service, write


def exercise(root):
    path = root / 'books-demo.db'
    with sqlite3.connect(path) as db:
        db.executescript('CREATE TABLE t(id INTEGER PRIMARY KEY,v INTEGER); INSERT INTO t VALUES(1,5);')
    db.close()
    with service(root, 'start-loss', managed=True):
        old = Session()
        old.run(4, b'BEGIN')
        old.run(4, b'UPDATE t SET v=6')
        challenge = read('H', 0, 32)[4:12]
        start = struct.pack('<BBBB8sIIIIHBB', 2, 0, 8, 1, challenge, 0, 1, 0, 8, 8, 3, 0)
        body = struct.pack('<4H', 0, 1, 17, 1)
        assert read('H', 1, 32) is False
        assert write('T', bytes([3]) + start[1:] + struct.pack('<4H', 1, 1, 18, 0), 'reject') is False
        assert write('T', start + bytes([1]) + body[1:], 'reject') is False
        assert read('H', 0, 32)[4:12] == challenge
        old.run(4, b'UPDATE t SET v=7')
        with sqlite3.connect(path, timeout=0) as observer:
            assert observer.execute('SELECT v FROM t').fetchone() == (5,)
            try:
                observer.execute('BEGIN IMMEDIATE')
            except sqlite3.OperationalError as error:
                assert error.sqlite_errorcode == sqlite3.SQLITE_BUSY
            else:
                raise AssertionError('writer lock lost on refusal')
            print('Rejected START preserved pending writer')
            assert write('T', start + body) == b''
            # The installing client never polls U. H is a non-mutating observer.
            for _ in range(100):
                if read('H', 0, 32)[4:12] != challenge:
                    break
                time.sleep(.002)
            else:
                raise AssertionError('START did not complete')
            observer.execute('BEGIN IMMEDIATE')
            assert observer.execute('SELECT v FROM t').fetchone() == (5,)
            observer.rollback()
            assert write('T', old.packet(4, b'COMMIT'), 'reject') is False
            print('Accepted START rolled back previous writer before first U')
            # A separate observer can still retrieve the replacement token.
            terminal = read('U', 8, 64)
            assert terminal[30:32] == bytes([2, 0]) and terminal[48:56] == challenge
            assert terminal[4:12] not in (bytes(8), challenge, old.token)
            assert write('T', start + body) == b''
            assert read('U', 8, 64) == terminal
            print('Replacement token remains available on replay')
        observer.close()


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    with tempfile.TemporaryDirectory() as directory:
        exercise(Path(directory))
