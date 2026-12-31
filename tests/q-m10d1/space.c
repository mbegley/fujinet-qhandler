// Test process only. Simulate seven MiB free without consuming disk space.
#define _GNU_SOURCE
#include <sys/statvfs.h>
#include <dlfcn.h>
#include <string.h>
int statvfs(const char *path, struct statvfs *buf) {
    int (*real)(const char *,struct statvfs *) = dlsym(RTLD_NEXT,"statvfs");
    int rc=real(path,buf);
    if (!rc && strstr(path,"fuji-side.db") && buf->f_frsize)
        buf->f_bavail=7340032/buf->f_frsize;
    return rc;
}
