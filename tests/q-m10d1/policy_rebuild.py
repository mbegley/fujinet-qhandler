"""Test policy, revision, and physical replacement with the local proof controller."""
from pathlib import Path
import secrets
import sys
import tempfile
from sql_rebuild import create, service, contents, start, command, wait
from sql_admin import admin, change, post

if not __debug__:
    raise SystemExit('assertions required')
dist = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    path = root/'fuji-side.db'
    create(path,512)
    before = contents(path)
    with service(dist,root,SQL_REBUILD_TEST_PACE='1') as (port,proc):
        stale = start(port,path)
        initial = admin(port)
        entry, = initial['policies']
        data = change(port,dict(entry,access='read',revision=initial['saved']['revision']))
        assert command(proc,stale)==['202']
        assert wait(proc,stale)[-1]=='stale'
        job = start(port,path)
        assert command(proc,job)==['202']
        wait(proc,job,'3')
        post(port,dict(entry,access='write',revision=data['saved']['revision'],
                       id=secrets.token_hex(12),confirmation=''),409)
        assert wait(proc,job)[-1]=='complete'
        assert admin(port)['policies'][0]['access']=='read'
    after = contents(path)
    assert before[1]==after[1] and after[2]==before[2]+4
    print('read-only application policy, stale revision and competing policy passed')

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    path = root/'fuji-side.db'
    create(path,12)
    with service(dist,root) as (port,proc):
        job = start(port,path)
        path.rename(root/'previous.db')
        create(path,13)
        before=contents(path)
        assert command(proc,job)==['202']
        assert wait(proc,job)[-1]=='unavailable'
        assert contents(path)==before
    print('replacement with same name and version refused')
