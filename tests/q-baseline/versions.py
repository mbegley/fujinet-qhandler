"""Check profile 1 version metadata and fencing on a disposable PC service."""
from pathlib import Path
import sqlite3
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'q-cio-m1'))
from recovery import CurrentSession, read, receipt, service, write


def exercise(root, pinned):
    with sqlite3.connect(root/'books-demo.db') as db:
        db.execute('CREATE TABLE t(v)')
    db.close()
    with service(root, 'versions', managed=True):
        client = CurrentSession()
        client.run(4, b'BEGIN')
        client.run(4, b'INSERT INTO t VALUES(1)', phase='lost')
        status = read('U', 0, 64)
        hello = read('H', 1, 32)
        for body in ([struct.pack('<4H',1,1,18,1)] if pinned else
                     [bytes(8), client.body[:-1], client.body+bytes(1)]):
            packet = struct.pack('<BBBB8sIIIIHBB',3,0,8,1,hello[4:12],0,1,0,len(body),len(body),3,0)
            assert write('T', packet+body, 'reject') is False
            assert read('H', 1, 32) == hello and read('U', 0, 64) == status
        assert write('K', receipt(client.last)) == b''
        client.run(4, b'COMMIT')
        with sqlite3.connect(root/'books-demo.db') as db:
            assert db.execute('SELECT * FROM t').fetchall() == [(1,)]
        db.close()
        if pinned:
            return
        versions = [(1,18,0), (1,18,1), (0,0,0), (65535,)*3]
        for i in range(2,8):
            changed = bytearray(client.body)
            changed[i] ^= 1
            versions.append(struct.unpack('<4H',changed)[1:])
        for version in versions:
            class Peer(CurrentSession):
                body = struct.pack('<4H',1,*version)
            peer = Peer()
            for prop, expected in enumerate(('3','0','1.0.0','.'.join(map(str,version))),2):
                peer.run(69,bytes([8,prop])+bytes(5))
                page = read('Y', 2048, 256)
                data = expected.encode()+bytes([155])
                assert page[28:32] == bytes([len(data),0,1,0])
                assert page[32:32+len(data)] == data


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('assertions required')
    with tempfile.TemporaryDirectory() as temp:
        exercise(Path(temp), '--pinned' in sys.argv)
