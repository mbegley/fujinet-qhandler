from sql_rebuild import *
from sql_advanced import column,table,rebuild,plan,post,run,API
from sql_admin import change
dist=Path(sys.argv[1]).resolve()
def shape(flag):
    return table(TABLE,[column('id'),column('v','BLOB',required=flag),column('other','TEXT')],primary=['id'])
op=rebuild(shape(False),shape(True))
for mode in ('short','stall','full','extra','indexed','identity','policy','expiry'):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        path=root/'fuji-side.db'
        if mode=='indexed': create(path,513)
        else: create(path,4096+(mode=='extra'),index='')
        before=contents(path)
        opts={}
        if mode in ('short','stall','full'):
            opts.update(LD_PRELOAD=str(Path('storage.so').resolve()))
            if mode!='full': opts.update(DELAY_US='5000' if mode=='short' else '250000')
        with service(dist,root,**opts) as (port,proc):
            cwd=Path('/proc/%d/cwd'%proc.pid).resolve()
            if mode in ('extra','indexed'):
                plan(port,op,'side','limit')
            else:
                packet=plan(port,op,'side')
                if mode=='identity':
                    path.rename(root/'old')
                    shutil.copyfile(root/'old',path)
                if mode=='policy':
                    data=admin(port)
                    change(port,dict(data['policies'][0],revision=data['saved']['revision'],access='read'))
                if mode=='expiry': time.sleep(31)
                if opts: (cwd/'arm').touch()
                started=time.monotonic()
                result=run(port,packet,dict(short='complete',stall='limit',full='limit',identity='unavailable',policy='stale',expiry='stale')[mode])
                print(mode,result['state'],round((time.monotonic()-started)*1000,1),flush=True)
                assert not (cwd/'arm').exists()
        after=contents(path)
        if mode!='short': assert after==before
        else: assert before[1]==after[1] and after[2]==before[2]+3
        print(mode,'verified',flush=True)
