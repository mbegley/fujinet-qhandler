"""Negative cases on disposable copies only. No application data in diagnostics."""
from sql_rebuild import DDL, create, service, command, start, wait
from sql_status import fingerprints
from sql_admin import post
from pathlib import Path
import sqlite3
import sys
import tempfile

if not __debug__:
    raise SystemExit('assertions required')

def test(dist, case):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        path = root/'fuji-side.db'
        ddl = DDL
        if case in ('STRICT','WITHOUT ROWID'):
            ddl += ' '+case
        if case == 'auto':
            ddl = ddl.replace('"id" INTEGER','"id" INTEGER PRIMARY KEY AUTOINCREMENT').replace(', PRIMARY KEY ("id")','')
        if case == 'pages':
            with sqlite3.connect(path) as db:
                db.executescript('PRAGMA page_size=8192; VACUUM;')
            db.close()
        create(path,2,ddl=ddl,index='',rows=[(1,b'a',None),(2,b'b','x')])
        extra = {
            'large': 'UPDATE "odd ""名""" SET v=zeroblob(160000)',
            'trigger': 'CREATE TRIGGER dep AFTER UPDATE ON "odd ""名""" BEGIN SELECT 1; END',
            'view': 'CREATE VIEW dependency AS SELECT * FROM "odd ""名"""',
            'generated': 'ALTER TABLE "odd ""名""" ADD COLUMN calc AS (id+1)',
            'fk': 'CREATE TABLE child(parent REFERENCES "odd ""名"""(id))',
            'expression': 'CREATE INDEX expr ON "odd ""名""" (lower(other))',
            'fts': 'CREATE VIRTUAL TABLE docs USING fts5(content)',
            'collision': 'CREATE TABLE "fn_copy_deadbeef" (id)',
            'autoindex': 'CREATE TABLE duplicate (v UNIQUE)'
        }
        with sqlite3.connect(path) as db:
            if case in extra:
                db.execute(extra[case])
        db.close()
        before = fingerprints(root)
        with service(dist,root) as (port,proc):
            packet = start(port,path)
            if case=='drift':
                with sqlite3.connect(path) as db:
                    db.execute('ALTER TABLE "odd ""名""" ADD COLUMN extra')
                db.close()
                before=fingerprints(root)
            if case=='lock':
                lock=sqlite3.connect(path)
                lock.execute('BEGIN IMMEDIATE')
            if case=='http':
                for endpoint in ('admin','catalog','schema'):
                    post(port,{'id':'01234567','action':'rebuild'},400,path='/api/v1/sql/'+endpoint)
            else:
                assert command(proc,packet)==['202']
                result=wait(proc,packet)
                print(case,result[-1],flush=True)
                assert result[-1] in ('unsupported','unavailable','stale')
            if case=='lock':
                lock.close()
        assert fingerprints(root)==before
        with sqlite3.connect(path.as_uri()+'?mode=ro',uri=True) as db:
            assert db.execute('PRAGMA integrity_check').fetchall()==[('ok',)]
        db.close()

for case in ('STRICT','WITHOUT ROWID','auto','pages','large','trigger','view','generated','fk',
             'expression','fts','collision','autoindex','drift','lock','http'):
    test(Path(sys.argv[1]).resolve(),case)
print('16 admission cases passed')
