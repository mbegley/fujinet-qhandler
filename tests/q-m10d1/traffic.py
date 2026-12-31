from pathlib import Path
import socket, time
from sql_rebuild import create, contents, command, start, wait

with socket.socket() as sock:
    sock.bind(('127.0.0.1',0))
    port = sock.getsockname()[1]
root = Path('private').resolve()
side = root/'fuji-side.db'

def prepare(env,dist):
    root.mkdir(mode=0o700)
    create(side,4096,index='')
    env.update(FUJINET_CONSOLE_ROOT=str(root), FUJINET_QUERY_MANAGED='1', SQL_REBUILD_TEST_PACE='1')
    return [str(Path(dist).resolve()/'fujinet'),'-u',f'http://127.0.0.1:{port}']

def traffic(current):
    before=contents(side)
    deadline=time.monotonic()+30
    while Path('device.log').read_bytes().count(b'CF: 79 ')<5:
        assert time.monotonic()<deadline
        time.sleep(.005)
    proc=current()
    packet=start(port,side)
    t=time.time_ns()
    assert command(proc,packet)==['202']
    result=wait(proc,packet)
    print('job rebuild 0',t,time.time_ns(),result,flush=True)
    assert result[-1]=='complete'
    after=contents(side)
    assert before[1]==after[1] and after[2]==before[2]+3
