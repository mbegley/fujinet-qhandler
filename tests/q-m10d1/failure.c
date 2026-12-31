#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <stdio.h>
#include <dlfcn.h>
int fsync(int fd) {
    char link[64],path[4096]={0};
    snprintf(link,sizeof link,"/proc/self/fd/%d",fd);
    if (!strcmp(getenv("FAIL_STAGE"),"sync") && readlink(link,path,sizeof path-1)>0 && strstr(path,"fuji-side.db-journal")) {
        errno=EIO;
        return -1;
    }
    int (*sync_file)(int)=dlsym(RTLD_NEXT,"fsync");
    return sync_file(fd);
}
