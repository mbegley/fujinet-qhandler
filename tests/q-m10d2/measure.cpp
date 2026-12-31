// Test link only. Capture existing worker counters and inject single-stage faults.
#include "TableRebuild.h"
#include <sqlite3.h>
#include <cstdio>
#include <cstdlib>
#include <string_view>
extern "C" void __real__ZN12TableRebuild6finishERK10SqlOutcome(const SqlOutcome &);
extern "C" void __wrap__ZN12TableRebuild6finishERK10SqlOutcome(const SqlOutcome &out)
{
    auto x = TableRebuild::status();
    fprintf(stderr,"stage %s rows %u vm %u cache %u peakUs %u commitUs %u sqliteHigh %lld\n",
        out.state.c_str(),x.rows,x.instructions,x.cacheBytes,x.peakSliceUs,x.commitUs,sqlite3_memory_highwater(1));
    __real__ZN12TableRebuild6finishERK10SqlOutcome(out);
}
using Callback = int (*)(void*,int,char**,char**);
extern "C" int __real_sqlite3_exec(sqlite3*,const char*,Callback,void*,char**);
extern "C" int __wrap_sqlite3_exec(sqlite3 *db,const char *sql,Callback cb,void *context,char **err)
{
    std::string_view stage=getenv("TEST_STAGE") ? getenv("TEST_STAGE") : "";
    std::string_view s=sql;
    if (stage=="alloc" && s.starts_with("CREATE TABLE \"fn_copy_"))
        return SQLITE_NOMEM;
    if ((stage=="drop" && s.starts_with("DROP TABLE")) ||
        ((stage=="alter" || stage=="rollback") && s.starts_with("ALTER TABLE")) ||
        (stage=="index" && s.starts_with("CREATE UNIQUE INDEX \"by id\"")) ||
        (stage=="rollback" && s=="ROLLBACK" && TableRebuild::status().phase==TableRebuild::Phase::Replacing))
        return SQLITE_IOERR;
    return __real_sqlite3_exec(db,sql,cb,context,err);
}
