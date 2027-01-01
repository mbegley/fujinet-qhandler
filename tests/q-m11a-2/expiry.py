from sql_transfer import *
from sql_rebuild import service
with tempfile.TemporaryDirectory() as tmp:
    with service(Path('ON/dist').resolve(),Path(tmp)) as (port,proc):
        c=Client(port)
        c.begin(100)
        state=c.wait('receiving')
        print(state,flush=True)
        for _ in range(10):
            time.sleep(29)
            assert c.call('status')['phase']=='receiving'
        time.sleep(12)
        c.call('status',expect=410)
        assert not any('/.csv-preview/' in os.readlink(fd) for fd in Path(f'/proc/{proc.pid}/fd').iterdir())
        c.begin(100)
        c.wait('receiving')
        c.cancel()
        print('expiry passed')
