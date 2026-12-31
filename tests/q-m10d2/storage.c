// Test child only. Affect one designated fixture read or journal write.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <unistd.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int armed(int fd, const char *suffix) {
    char link[64], path[4096] = {0};
    snprintf(link,sizeof link,"/proc/self/fd/%d",fd);
    if (readlink(link,path,sizeof path-1)<=0) return 0;
    size_t n=strlen(path), m=strlen(suffix);
    return n>=m && !strcmp(path+n-m,suffix) && unlink("arm")==0;
}

ssize_t pread64(int fd,void *buf,size_t count,off64_t offset) {
    ssize_t (*read_file)(int,void *,size_t,off64_t)=dlsym(RTLD_NEXT,"pread64");
    if (offset>=32768 && getenv("DELAY_US") && (armed(fd,"/fuji-side.db") || armed(fd,"/fuji-orchard.db")))
        usleep(atoi(getenv("DELAY_US")));
    return read_file(fd,buf,count,offset);
}

ssize_t pwrite64(int fd,const void *buf,size_t count,off64_t offset) {
    ssize_t (*write_file)(int,const void *,size_t,off64_t)=dlsym(RTLD_NEXT,"pwrite64");
    if (!getenv("DELAY_US") && armed(fd,"/fuji-side.db-journal")) {
        errno=ENOSPC;
        return -1;
    }
    return write_file(fd,buf,count,offset);
}
