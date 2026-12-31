from sql_rebuild import *
dist=Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    path=root/'fuji-side.db'
    with sqlite3.connect(path) as db:
        db.executescript('PRAGMA application_id=0x46554a49; CREATE TABLE "items" ("id" INTEGER, "v" TEXT, PRIMARY KEY ("id")); INSERT INTO items VALUES(1,\'23\');')
        db.executemany('INSERT INTO items VALUES(?,?)',[(i,str(i)) for i in range(2,4097)])
    db.close()
    with service(dist,root,LD_PRELOAD=str(Path('storage.so').resolve()),DELAY_US='1200000') as (port,proc):
        cwd=Path('/proc/%d/cwd'%proc.pid).resolve()
        subprocess.run(['node','cancel.cjs',str(port),str(cwd)],check=True)
    with sqlite3.connect(path) as db:
        assert db.execute('SELECT v,typeof(v) FROM items WHERE id=1').fetchall()==[('23','text')]
        assert db.execute('pragma integrity_check').fetchone()==('ok',)
        assert db.execute('pragma schema_version').fetchone()==(1,)
    db.close()
