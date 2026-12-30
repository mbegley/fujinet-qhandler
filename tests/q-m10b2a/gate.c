// Test process only. Pause one real sync until the CIO fixture releases it.
#define _GNU_SOURCE
#include <dlfcn.h>
#include <unistd.h>
#include <stdlib.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
int fsync(int fd) {
    int (*sync_file)(int) = dlsym(RTLD_NEXT,"fsync");
    const char *gate = getenv("SYNC_GATE");
    char link[64], path[4096] = {0};
    snprintf(link,sizeof link,"/proc/self/fd/%d",fd);
    if (gate && readlink(link,path,sizeof path-1)>0 && (strstr(path,".ini.sql.intent") || strstr(path,".ini.sql.new")) && !unlink(gate)) {
        int signal = open("held", O_WRONLY|O_CREAT|O_EXCL, 0600);
        if (signal < 0) abort();
        close(signal);
        for (int i=0; i<5000 && !access("held", F_OK); ++i) usleep(1000);
    }
    return sync_file(fd);
}
