/* Tiny launcher app. launchd starts this app instead of /bin/zsh, so macOS can grant it (once, by a click)
   access to ~/Documents, where the project lives. It runs only this project's own ops scripts.
   OPS_DIR is compiled in by install.sh: clang -DOPS_DIR="\"/path/to/project/ops/\"" */
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#ifndef OPS_DIR
#error "build with install.sh (it sets OPS_DIR)"
#endif
static const char *OK[] = {"publish.sh", "weekly.sh", NULL};
int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: runner publish.sh|weekly.sh\n"); return 2; }
    for (int i = 0; OK[i]; i++) if (strcmp(argv[1], OK[i]) == 0) {
        char path[1024]; snprintf(path, sizeof path, "%s%s", OPS_DIR, OK[i]);
        execl("/bin/zsh", "zsh", path, (char *)NULL);
        perror("exec"); return 1;
    }
    fprintf(stderr, "refused: %s\n", argv[1]); return 2;
}
