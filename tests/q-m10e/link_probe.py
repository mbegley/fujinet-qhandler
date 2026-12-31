"""Run only in disposable W with the ON Unix Makefiles debug build and F exported."""
from pathlib import Path
import os, shlex, shutil, subprocess
f=Path(os.environ['F']).resolve()
w=Path.cwd()
out=w/'probe'
out.mkdir(exist_ok=True)
shutil.copytree('ON/dist/data',out/'data',dirs_exist_ok=True)
s=(f/'lib/database/TableRebuild.cpp').read_text()
def edit(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
edit('namespace TableRebuild','''#include <thread>
#include <csignal>
#include <cstdlib>
static bool probeMode(std::string_view key) {
    const char* m=std::getenv("FIXTURE_MODE");
    return m && key==m;
}
static bool wide() { return probeMode("wide") || probeMode("stream"); }
namespace TableRebuild''')
edit('info.st_size>262144','info.st_size>(wide()?4194304:262144)')
edit('unsigned limit = def.', 'unsigned limit = wide()?50000:def.')
edit('state.instructions >= 2000000','state.instructions >= (wide()?20000000:probeMode("vm") && state.phase==Phase::Copying?10000:2000000)')
edit('milliseconds(25)','milliseconds(wide()?1000:25)')
for db in ['','temp.']:
    a='scalar(db,"PRAGMA '+db+'max_page_count=256")!="256"'
    edit(a,'(wide()?scalar(db,"PRAGMA '+db+'max_page_count=2048")!="2048":'+a+')')
edit('            yield();\n            work.slice', '''            yield();
            if (job.action=="apply" && (probeMode("time") || probeMode("pace")))
                std::this_thread::sleep_for(std::chrono::milliseconds(probeMode("time")?45:9));
            work.slice''')
edit('        rc = transfer(','''        if (preview && probeMode("temp")) scalar(db,"PRAGMA temp.max_page_count=3");
        if (apply && probeMode("file")) std::signal(SIGXFSZ,SIG_IGN);
        if (apply && probeMode("heap")) sqlite3_hard_heap_limit64(1);
        auto startCopy=Clock::now();
        auto split=[&](const char *what){
            auto t=Clock::now();
            fprintf(stderr,"%s=%ld ",what,(long)std::chrono::duration_cast<std::chrono::microseconds>(t-startCopy).count());
            startCopy=t;
        };
        if (apply && probeMode("stream") && !def->index.empty()) {
            if ((rc=exec("DROP INDEX \\"by id\\"")) ||
                (rc=exec("CREATE UNIQUE INDEX \\"by id\\" ON "+quote(scratch)+def->indexKeys))) return;
        }
        rc = transfer(''')
edit('        if (rc!=SQLITE_OK || work.stop())','''        split("copy");
        if (preview) fprintf(stderr,"tempPages=%s ",scalar(db,"PRAGMA temp.page_count").c_str());
        if (apply && probeMode("heap")) sqlite3_hard_heap_limit64(0);
        if (rc!=SQLITE_OK || work.stop())''')
edit('            (!def->index.empty() && (rc=exec(def->index))))','''            (split("swap"), !probeMode("stream") && !def->index.empty() && (rc=exec(def->index))))''')
edit('        auto expected = job;', '''        split("index");
        auto expected = job;''')
edit('(def->index.empty()?3:4)','(def->index.empty()?3:probeMode("stream")?5:4)')
edit('        int cache = 0, high = 0;','''        split("verify");
        int cache = 0, high = 0;''')
edit('    work.publish(status().phase);','''    fprintf(stderr,"end=%s reason=%s rc=%d vm=%u peak=%u cache=%u commit=%u heap=%lld\\n",
        out.state.c_str(),out.reason.c_str(),rc,work.state.instructions,work.state.peakSliceUs,work.state.cacheBytes,work.state.commitUs,sqlite3_memory_highwater(1));
    work.publish(status().phase);''')
(out/'worker.cpp').write_text(s)
subprocess.run(['g++','-std=c++20','-g','-I'+str(f/'lib/database'),'-I'+str(f/'include'),'-I'+str(f/'lib/sqlite'),'-c',out/'worker.cpp','-o',out/'worker.o'],check=True)
args=shlex.split(Path('ON/CMakeFiles/fujinet.dir/link.txt').read_text())
args=[a for a in args if not a.startswith('-Wl,--dependency-file=')]
args[args.index('-o')+1]=out/'fujinet'
subprocess.run([args[0],out/'worker.o',*args[1:]],cwd='ON',check=True)
