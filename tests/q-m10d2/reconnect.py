from sql_rebuild import *
dist=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    path=root/'fuji-side.db'
    with sqlite3.connect(path) as db:
        db.executescript('PRAGMA application_id=0x46554a49; CREATE TABLE "items" ("id" INTEGER, "v" TEXT, PRIMARY KEY ("id")); INSERT INTO items VALUES(1,\'23\');')
    db.close()
    with service(dist,root,LD_PRELOAD=str(Path('baseline/gate.so').resolve()),SYNC_GATE='arm') as (port,proc):
        cwd=Path('/proc/%d/cwd'%proc.pid).resolve()
        (cwd/'arm').touch()
        subprocess.run(['node','reconnect.cjs',str(port),str(cwd)],check=True)
    with sqlite3.connect(path) as db:
        assert db.execute('SELECT v,typeof(v) FROM items').fetchall()==[(23,'integer')]
        assert db.execute('pragma integrity_check').fetchone()==('ok',)
        assert db.execute('pragma schema_version').fetchone()==(4,)
    db.close()
