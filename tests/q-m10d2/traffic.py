from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os, time, socket
from sql_catalog import operation
from sql_status import view
from sql_admin import change,admin
mode=os.environ['TRAFFIC']
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0))
    port=sock.getsockname()[1]
def prepare(env,dist):
    root=Path('private').resolve()
    root.mkdir(mode=0o700)
    from sql_rebuild import create
    create(root/'fuji-side.db',4096,index='')
    env.update(FUJINET_CONSOLE_ROOT=str(root),FUJINET_QUERY_MANAGED='1')
    if mode=='gate':
        env.update(LD_PRELOAD=str(Path('../gate.so').resolve()),SYNC_GATE=str(Path('arm').resolve()))
    return [str(Path(dist).resolve()/'fujinet.bin'),'-u',f'http://127.0.0.1:{port}']
def traffic():
    deadline=time.monotonic()+30
    def wait(check):
        while not check():
            assert time.monotonic()<deadline
            time.sleep(.002)
    def cf(): return Path('device.log').read_bytes().count(b'CF: 79 ')
    wait(lambda:cf()>=4)
    from cycle import cycle
    cycle(port,60)
