from sql_rebuild import *
from sql_advanced import column,table,rebuild,plan,post,API
dist=Path(sys.argv[1]).resolve()
def shape(flag):
    return table(TABLE,[column('id'),column('v','BLOB',required=flag),column('other','TEXT')],primary=['id'])
for mode in ('observe','indexed','before','midcopy','shutdown','busy','commit','cancel','sync','space'):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        path=root/'fuji-side.db'
        if mode=='indexed': create(path,512)
        else: create(path,4096,index='')
        before=contents(path)
        opts={}
        if mode in ('commit','cancel'):
            opts.update(LD_PRELOAD=str(Path('baseline/gate.so').resolve()),SYNC_GATE='arm')
        if mode=='sync': opts.update(LD_PRELOAD=str(Path('failure.so').resolve()),FAIL_STAGE=mode)
        if mode=='space': opts.update(LD_PRELOAD=str(Path('space.so').resolve()))
        with service(dist,root,**opts) as (port,proc):
            cwd=Path('/proc/%d/cwd'%proc.pid).resolve()
            op=rebuild(shape(False),shape(True))
            if mode=='space':
                plan(port,op,'side','unavailable')
                assert contents(path)==before
                print(mode,'verified')
                continue
            body=plan(port,op,'side')
            ident=secrets.token_hex(12)
            def status():
                return json.loads(request(port,API+'/'+ident,status=(200,202))[0])
            def cancel(code):
                post(port,dict(action='cancel',id=ident),code,path=API)
            if mode=='busy':
                reader=sqlite3.connect(path)
                reader.execute('BEGIN')
                reader.execute('SELECT * FROM "odd ""名"""').fetchone()
            if mode in ('commit','cancel'): (cwd/'arm').touch()
            started=time.monotonic()
            post(port,dict(body,id=ident),path=API)
            peak=[0]*4
            while True:
                assert time.monotonic()-started<6
                if mode in ('commit','cancel') and (cwd/'held').exists():
                    if mode=='commit':
                        proc.kill()
                        break
                    try: cancel(409)
                    finally: (cwd/'held').unlink(missing_ok=True)
                result=status()
                if result['state']!='pending':
                    print(mode,round((time.monotonic()-started)*1000,2),peak,result,flush=True)
                    if mode=='busy': reader.close()
                    assert result['state'] in dict(cancel=['complete'],busy=['failed'],before=['cancelled'],observe=['complete'],indexed=['complete'],sync=['uncertain','failed'])[mode]
                    break
                if result.get('rows',0)>0:
                    if mode=='midcopy': proc.kill(); break
                    if mode=='shutdown': proc.terminate(); break
                    if mode=='before' and not peak[0]: cancel(202)
                stat=Path('/proc/%d/status'%proc.pid).read_text()
                values=[int(stat.split('VmRSS:')[1].split()[0]),len(list(Path('/proc/%d/fd'%proc.pid).iterdir())),path.stat().st_size,0]
                try: values[3]=Path(str(path)+'-journal').stat().st_size
                except FileNotFoundError: pass
                if mode!='before' or result.get('rows',0)>0: peak=list(map(max,zip(peak,values)))
        with sqlite3.connect(path) as db:
            assert db.execute('pragma integrity_check').fetchone()==('ok',)
        db.close()
        after=contents(path)
        assert before[1]==after[1]
        if mode not in ('cancel','observe','indexed'): assert after==before
        else: assert after[2]==before[2]+(4 if mode=='indexed' else 3)
        print(mode,'verified',flush=True)
