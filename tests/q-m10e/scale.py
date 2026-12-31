from sql_rebuild import *
from sql_advanced import table,column,rebuild,plan,post,API,target,inspect
import resource
def shape(flag,unique=False):
    return table(TABLE,[column('id'),column('v','BLOB',required=flag),column('other','TEXT')],primary=['id'],unique=['id'] if unique else [])
def case(mode,n,kind):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        path=root/'fuji-side.db'
        rows=None
        if kind=='long': rows=((i,b'x'*4060,None) for i in range(n))
        create(path,n,index=INDEX if kind=='index' else '',rows=rows)
        if kind=='other':
            with sqlite3.connect(path) as db:
                db.executescript('CREATE TABLE other(x);INSERT INTO other VALUES(zeroblob(307200));')
            db.close()
        before=contents(path)
        def submit(body):
            ident=secrets.token_hex(12)
            start=time.monotonic()
            post(port,dict(body,id=ident),path=API)
            peak=[0,0,0]
            while time.monotonic()-start<18:
                result=json.loads(request(port,API+'/'+ident,status=(200,202))[0])
                rss=int(Path(f'/proc/{proc.pid}/status').read_text().split('VmHWM:')[1].split()[0])
                journal=Path(str(path)+'-journal')
                try: size=journal.stat().st_size
                except FileNotFoundError: size=0
                peak=list(map(max,zip(peak,[rss,path.stat().st_size,size])))
                if result['state']!='pending':break
            assert result['state']!='pending'
            elapsed=round((time.monotonic()-start)*1000,2)
            stats=''
            while select.select([proc.stderr],[],[],.005)[0]:
                line=proc.stderr.readline()
                if b'end=' in line: stats=line.decode().strip()
            print(mode,n,kind,body['action'],result['state'],result.get('reason','-'),elapsed,*peak,stats,flush=True)
            return result
        with service(Path('probe').resolve(),root,FIXTURE_MODE=mode) as (port,proc):
            version=inspect(port,'side')['version']
            draft=dict(target(port,'side'),version=version,action='preview',operation=rebuild(shape(False),shape(True,kind=='unique')),ticket='',confirm='',confirmation='')
            result=submit(draft)
            if result['state']=='preview':
                if mode=='file': resource.prlimit(proc.pid,resource.RLIMIT_FSIZE,(path.stat().st_size+4096,path.stat().st_size+4096))
                result=submit(dict(draft,action='apply',ticket=result['ticket'],confirm=TABLE))
        after=contents(path)
        if result['state']=='complete':
            assert before[1]==after[1]
            assert [x for x in before[0] if x[0]=='index']==[x for x in after[0] if x[0]=='index' and x[2]]
            assert any('BLOB NOT NULL' in x[2] for x in after[0] if x[0]=='table')
        else: assert after==before
        if kind=='other':
            with sqlite3.connect(path) as db: assert db.execute('SELECT x FROM other').fetchone()==(bytes(307200),)
            db.close()
        print('verified',mode,n,kind,flush=True)
for args in [('base',0,'none'),('base',40,'long'),('base',4096,'none'),('base',512,'index'),('base',513,'index'),('base',513,'unique'),('base',10,'other'),('wide',10,'other')]+[(m,n,k) for n in (10000,50000) for m,k in [('wide','none'),('wide','index'),('stream','index'),('wide','unique')]]+[(m,4096,'none') for m in ('vm','heap','temp','file','time')]:
    case(*args)
