from sql_rebuild import *
from sql_advanced import column,table,rebuild,plan,post,run,API
from sql_admin import change
dist=Path(sys.argv[1]).resolve()
def shape(flag):
    return table(TABLE,[column('id'),column('v','BLOB',required=flag),column('other','TEXT')],primary=['id'])
op=rebuild(shape(False),shape(True))
for mode in ('unindexed','indexed','alloc','drop','alter','index','rollback'):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        path=root/'fuji-side.db'
        if mode=='unindexed': create(path,4096,index='')
        else: create(path,512)
        before=contents(path)
        with service(dist,root,TEST_STAGE=mode) as (port,proc):
            packet=plan(port,op,'side')
            expected='complete' if mode in ('unindexed','indexed') else 'uncertain' if mode=='rollback' else 'failed'
            result=run(port,packet,expected)
            for _ in range(2):
                while True:
                    assert select.select([proc.stderr],[],[],2)[0]
                    line=proc.stderr.readline()
                    if line.startswith(b"stage "): print(line.decode().strip()); break
        print(mode,proc.stderr.closed,flush=True)
        after=contents(path)
        if expected!='complete': assert after==before
        else: assert before[1]==after[1] and after[2]==before[2]+(3 if mode=='unindexed' else 4)
