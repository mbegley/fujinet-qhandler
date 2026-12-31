from sql_rebuild import create, service, contents, start, command, wait
import tempfile, os, signal, time, sys
from pathlib import Path

if not __debug__:
    raise SystemExit('assertions required')

for case in ('reserve','deadline'):
    with tempfile.TemporaryDirectory() as name:
        root = Path(name)
        path = root/'fuji-side.db'
        create(path,4096,index='')
        before = contents(path)
        opts = dict(SQL_REBUILD_TEST_PACE='1')
        if case=='reserve':
            opts['LD_PRELOAD']=str(Path('space.so').resolve())
        with service(Path(sys.argv[1]).resolve(),root,**opts) as (port,proc):
            packet = start(port,path)
            assert command(proc,packet)==['202']
            if case=='deadline':
                wait(proc,packet,'3')
                try:
                    proc.send_signal(signal.SIGSTOP)
                    time.sleep(10.2)
                finally:
                    proc.send_signal(signal.SIGCONT)
            result=wait(proc,packet)
            print(case,result,flush=True)
            assert result[-1]==('unavailable' if case=='reserve' else 'limit')
        assert contents(path)==before
