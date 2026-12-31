from sql_rebuild import create, contents, service, command, start, wait
from pathlib import Path
import sqlite3, sys, tempfile, time

if not __debug__:
    raise SystemExit("assertions required")
dist = Path(sys.argv[1]).resolve()
gate = Path('baseline/gate.so').resolve()
for mode in ('midcopy','commit','cancel','busy','sync','rollback','index','replace','full','before','shutdown','observe'):
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        path=root/'fuji-side.db'
        create(path,512)
        before=contents(path)
        opts={'SQL_REBUILD_TEST_PACE':'1'}
        if mode in ('commit','cancel','sync'):
            opts.update(LD_PRELOAD=str(gate),SYNC_GATE='arm')
        if mode in ('rollback','index','replace','full'):
            opts.update(SQL_REBUILD_FAULT=mode)
        if mode=='sync':
            opts.update(LD_PRELOAD=str(Path('failure.so').resolve()),FAIL_STAGE=mode)
        with service(dist,root,**opts) as (port,proc):
            cwd=Path('/proc/%d/cwd'%proc.pid).resolve()
            packet=start(port,path)
            if mode=='busy':
                reader=sqlite3.connect(path)
                reader.execute('BEGIN')
                reader.execute('SELECT * FROM "odd ""名"""').fetchone()
            if mode in ('commit','cancel'):
                (cwd/'arm').touch()
            assert command(proc,packet)==['202']
            if mode in ('midcopy','shutdown','rollback'):
                wait(proc,packet,'3')
                time.sleep(.04)
                if mode=='midcopy':
                    proc.kill()
                elif mode=='shutdown':
                    proc.terminate()
                else:
                    assert command(proc,'cancel '+packet.split()[1])==['0']
            if mode in ('commit','cancel'):
                until=time.monotonic()+5
                while not (cwd/'held').exists():
                    assert time.monotonic()<until
                    time.sleep(.002)
                if mode=='commit':
                    proc.kill()
                else:
                    try:
                        assert command(proc,'cancel '+packet.split()[1])==['1']
                    finally:
                        (cwd/'held').unlink(missing_ok=True)
            if mode=='before':
                wait(proc,packet,'4')
                assert command(proc,'cancel '+packet.split()[1])==['0']
            if mode=='observe':
                peak=[0]*4
                while command(proc,'status')[1]!='6':
                    status=Path('/proc/%d/status'%proc.pid).read_text()
                    values=[int(status.split('VmRSS:')[1].split()[0]),len(list(Path('/proc/%d/fd'%proc.pid).iterdir())),path.stat().st_size,0]
                    try: values[3]=Path(str(path)+'-journal').stat().st_size
                    except FileNotFoundError: pass
                    peak=list(map(max,zip(peak,values)))
                    time.sleep(.002)
                print('peaks',peak)
            if mode not in ('midcopy','commit','shutdown'):
                result=wait(proc,packet)
                print(mode,result,flush=True)
                if mode=='busy': reader.close()
                assert result[-1] in dict(cancel=['complete'],busy=['failed'],before=['cancelled'],observe=['complete'],rollback=['uncertain'],sync=['uncertain','failed'],index=['failed'],replace=['failed'],full=['limit'])[mode]
        with sqlite3.connect(path) as db:
            assert db.execute('pragma integrity_check').fetchone()==('ok',)
        db.close()
        after=contents(path)
        assert before[1]==after[1]
        if mode not in ('cancel','observe'):
            assert after==before
        else:
            assert after[2]==before[2]+4
        print(mode,'verified',flush=True)
