#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: %s <path>\n", argv[0]);
        return 1;
    }
    setuid(0);
    setgid(0);
    char cmd[1024];
    snprintf(cmd, sizeof cmd,
             "/usr/bin/stat -c 'owner=%%U name=%%n for request %s'",
             argv[1]);
    return system(cmd);
}
