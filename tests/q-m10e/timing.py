from pathlib import Path
import os,shlex,subprocess,shutil
f=Path(os.environ['F'])
out=Path('timed').resolve()
out.mkdir(exist_ok=True)
shutil.copytree('ON/dist/data',out/'data',dirs_exist_ok=True)
objects=[]
for name in ['DatabaseService','SqlAdministration']:
    s=(f/'lib/database'/f'{name}.cpp').read_text()
    s=s.replace('            bool late =', '''            auto started=Clock::now();
            auto queued=_monitor->submitted;
            bool late =''').replace('            _blocked = _store.blocked || _store.damaged;', '''            auto done=Clock::now();
            fprintf(stderr,"job %s %lld %lld %lld\\n",job.action.c_str(),(long long)queued.time_since_epoch().count(),(long long)started.time_since_epoch().count(),(long long)done.time_since_epoch().count());
            _blocked = _store.blocked || _store.damaged;''').replace('            _changing = false;\n            if (!_stop)', '''            if (_changing) fprintf(stderr,"release %lld\\n",(long long)Clock::now().time_since_epoch().count());
            _changing = false;
            if (!_stop)''')
    src=out/f'{name}.cpp'
    src.write_text(s)
    obj=src.with_suffix('.o')
    subprocess.run(['g++','-std=c++20','-DBUILD_ATARI','-D__PC_BUILD_DEBUG__','-I'+str(f/'lib/database'),'-I'+str(f/'include'),'-I'+str(f/'lib/sqlite'),'-c',src,'-o',obj],check=True)
    objects.append(obj)
args=[a for a in shlex.split(Path('ON/CMakeFiles/fujinet.dir/link.txt').read_text()) if not a.startswith('-Wl,--dependency-file=')]
args[args.index('-o')+1]=out/'fujinet'
subprocess.run([args[0],*objects,*args[1:]],cwd='ON',check=True)
