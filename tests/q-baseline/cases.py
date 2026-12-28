"""Portable SQL scenarios. Every expected row is specified independently of Q."""
from contextlib import closing
from collections import Counter
import sqlite3
import struct

CASES = [
    ('limits', "SELECT -9223372036854775808,9223372036854775807,1.0000000000000002,0.125",
     [(-(2**63), 2**63-1, 1.0000000000000002, .125)]),
    ('empty', "SELECT NULL,'',X'','001','NULL','1.0'", [(None,'',b'','001','NULL','1.0')]),
    ('unicode', "SELECT char(233,155,13,10,39,44,92,0,97),X'009BFF'", [('é\x9b\r\n\',\\\0a',b'\0\x9b\xff')]),
    ('join', "SELECT a.id AS k,b.v FROM (SELECT 2 id UNION ALL SELECT 1) a "
             "JOIN (SELECT 2 id,'x' v) b ON a.id=b.id ORDER BY k", [(2,'x')]),
    ('aggregate', "SELECT count(*),sum(x),avg(x) FROM (SELECT 2 x UNION ALL SELECT 4)", [(2,6,3.)]),
    ('none', 'SELECT 1 WHERE 0', []),
    ('duplicates', "SELECT 1 UNION ALL SELECT '1' UNION ALL SELECT 1", [(1,),('1',),(1,)]),
]
for n in (0,1,216,217,218,224,248,249,250,255,256,257,448,512,4096):
    CASES.append((f'blob-{n}',f'SELECT zeroblob({n})',[(bytes(n),)]))


def typed(row):
    return tuple((type(v).__name__,struct.pack('>d',v) if type(v) is float else v) for v in row)


def verify(name, rows, expected):
    actual, want = [typed(r) for r in rows], [typed(r) for r in expected]
    if name == 'duplicates':
        actual, want = Counter(actual), Counter(want)
    if actual != want:
        raise AssertionError((name,actual,want))


def oracle():
    for name, sql, expected in CASES:
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('PRAGMA query_only=ON')
            verify(name, db.execute(sql), expected)
    for value in (1.,2,b'1'):
        try:
            verify('perturb',[(value,)],[(1,)])
        except AssertionError:
            continue
        raise AssertionError('comparison accepted changed type or value')
    print('SQLite',sqlite3.sqlite_version,'memory query_only=ON',len(CASES),'cases, 3 negative checks')


if __name__ == '__main__':
    oracle()
