"""Isolated Linux PC test tiers. Never reuse a test directory."""
from pathlib import Path
import argparse
import os
import shutil
import signal
import sqlite3
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
EX = ROOT/'examples/atari'
ROM = ROOT/'tests/q-cio-m1/rom_test.py'
REC = ROM.with_name('recovery.py')
MODES = ('base recovery cancel async binary stream raw raw-save bind reload saves edits writes '
         'low default-capacity capacity managed noalias console-only bootstrap=read bootstrap=unsafe '
         'bootstrap=missing gate=0 gate=1 gate=2 gate=3 release').split()
OLD = 'v117 v116 v115 v114 v113 v112 v111 v110 v19 v18 v17 v16 v15 v141 v13 v12 legacy'.split()


def run(folder, name, script, *args):
    case = folder/name
    case.mkdir()
    for path in (ROOT/'examples/xex').glob('*.xex'):
        shutil.copy(path,case)
    image = opts.assets/name/'QHANDLER.XEX' if name in OLD else opts.handler
    shutil.copyfile(image,case/('QHANDLER.XEX' if name in OLD else 'QDEV.COM'))
    if name in ('console','guide'):
        shutil.copy(opts.assets/'console.lbl',case)
    with sqlite3.connect(case/'demo.db') as db:
        db.executescript((EX/'demo.sql').read_text())
    db.close()
    start = time.monotonic()
    env = {k:v for k,v in os.environ.items() if not k.startswith(('FUJINET_', 'PYTHONOPTIMIZE'))}
    env.update(PYTHONPATH=os.pathsep.join([str(Path(__file__).resolve().parent),str(EX),env.get('PYTHONPATH','')]),PYTHONDONTWRITEBYTECODE='1')
    with (case/'test.log').open('w') as log:
        p = subprocess.Popen([sys.executable,script,*args],cwd=case,env=env,
                             stdout=log,stderr=log,start_new_session=True)
        try:
            code = p.wait(timeout=360)
        except BaseException:
            os.killpg(p.pid,signal.SIGKILL)
            p.wait()
            raise
    print(name,code,round(time.monotonic()-start,2),case,flush=True)
    if code:
        raise SystemExit((case/'test.log').read_text(errors='replace')[-1500:] or code)


def main():
    out = opts.out.resolve()
    out.mkdir()
    shutil.copytree(opts.dist,out/'dist',ignore=shutil.ignore_patterns('SD','*.ini','*.log','*.db'))
    (out/'dist/SD').mkdir(exist_ok=True)
    assets = opts.assets.resolve()
    roms = [assets/'ATARIBAS.ROM',assets/'ATARIXL.ROM']
    if opts.tier=='core':
        run(out,'oracle',Path(__file__).with_name('cases.py').resolve())
        for name in ('paths','names','rows','properties','masks'):
            run(out,name,Path(__file__).with_name('adapter.py').resolve(),*roms,'--'+name)
        run(out,'faults',ROM,*roms,'--recovery','--observe')
    elif opts.tier=='rom':
        for mode in MODES:
            run(out,mode,ROM,*roms,*([] if mode=='base' else ['--'+mode]))
    elif opts.tier=='legacy':
        for name in OLD:
            run(out,name,ROM,*roms,'--'+name,'--writes','--old-opt-ins','--archived-handler',
                *(['--wide-server'] if name=='v115' else []))
    elif opts.tier=='old':
        run(out,'old-server',ROM,*roms,'--old-server')
    elif opts.tier=='devices':
        run(out,'loopback',EX/'loopback.py')
        run(out,'m0',ROOT/'tests/q-cio-m0/probe.py',*roms)
        run(out,'console',EX/'console_test.py')
        run(out,'guide',Path(__file__).with_name('guide.py').resolve())
        run(out,'process',REC,'--process')
        run(out,'mixed',REC,'4','1000')
    else:
        run(out,'inactive','-c','import loopback;loopback.test(False)')
        run(out,'devices',REC,'--devices','4','500')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tier',choices=['core','rom','legacy','old','devices','off'])
    for arg in ('assets','dist','out'):
        parser.add_argument(arg,type=Path)
    parser.add_argument('--handler',type=Path,default=ROOT/'qhandler/QDEV.COM')
    opts = parser.parse_args()
    main()
