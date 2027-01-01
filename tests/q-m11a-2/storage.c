#define _GNU_SOURCE
#include <dlfcn.h>
#include <unistd.h>
#include <sys/statvfs.h>
#include <errno.h>
#include <stdlib.h>
#include <string.h>
static int fault(const char *name) {return getenv("CSV_FAULT") && !strcmp(getenv("CSV_FAULT"),name);}
ssize_t pwrite(int fd,const void *b,size_t n,off_t off) {
 if(fault("short")) n/=2;
 if(fault("enospc")) {errno=ENOSPC;return -1;}
 if(fault("delay")) usleep(250000);
 return ((ssize_t(*)(int,const void*,size_t,off_t))dlsym(RTLD_NEXT,"pwrite"))(fd,b,n,off);
}
int fstatvfs(int fd,struct statvfs *info){
 int code=((int(*)(int,struct statvfs*))dlsym(RTLD_NEXT,"fstatvfs"))(fd,info);
 if(fault("reserve")) info->f_bavail=1;
 return code;
}
int fdatasync(int fd){
 if(fault("sync")) {errno=EIO;return -1;}
 return ((int(*)(int))dlsym(RTLD_NEXT,"fdatasync"))(fd);
}
