from sql_transfer import *
from sql_rebuild import service
for mode in ('reserve','short','enospc','delay','sync'):
    with tempfile.TemporaryDirectory() as tmp:
        with service(Path('ON/dist').resolve(),Path(tmp),LD_PRELOAD=str(Path('storage.so').resolve()),CSV_FAULT=mode) as (port,proc):
            c=Client(port)
            c.begin(128)
            if mode=='reserve':
                assert c.wait('failed')['reason']=='space'
            else:
                c.wait('receiving')
                c.call('chunk',b'X'*128)
                if mode=='sync':
                    c.wait('receiving')
                    c.call('finalize')
                    assert c.wait('failed')['reason']=='sync'
                elif mode=='delay':
                    time.sleep(.025)
                    start=time.monotonic()
                    c.call('chunk',b'X'*128,expect=409)
                    c.call('cancel')
                    assert c.call('status')['phase']=='cancelling'
                    print('cancel pending', time.monotonic()-start)
                    c.wait('cancelled')
                    print('cancel done', time.monotonic()-start)
                else:
                    result=c.wait('failed')
                    assert result['reason']=='write' and not result['received']
            print(mode,'passed')
