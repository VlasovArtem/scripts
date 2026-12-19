/* Small app that runs the watcher, so that macOS gives the Input Monitoring
 * permission to "Mac Switch" and not to every Python script.
 * Built by install.sh. Usage: mac-switch <program> [arguments]
 */
#include <signal.h>
#include <spawn.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/types.h>
#include <sys/wait.h>

/* From IOKit, declared here to avoid depending on the SDK header layout. */
extern uint32_t IOHIDCheckAccess(uint32_t request);
extern bool IOHIDRequestAccess(uint32_t request);
enum { LISTEN_EVENT = 1, ACCESS_GRANTED = 0 };

extern char **environ;
static volatile pid_t child;

static void stop(int sig) {
    if (child > 0) kill(child, sig);
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: mac-switch <program> [arguments]\n");
        return 2;
    }
    if (IOHIDCheckAccess(LISTEN_EVENT) != ACCESS_GRANTED)
        IOHIDRequestAccess(LISTEN_EVENT);

    signal(SIGTERM, stop);
    signal(SIGINT, stop);
    pid_t pid;
    int error = posix_spawn(&pid, argv[1], NULL, NULL, argv + 1, environ);
    if (error) {
        fprintf(stderr, "Could not start %s: %s\n", argv[1], strerror(error));
        return 1;
    }
    child = pid;
    int status;
    while (waitpid(pid, &status, 0) < 0) {
        /* interrupted by a signal: keep waiting for the child */
    }
    return WIFEXITED(status) ? WEXITSTATUS(status) : 1;
}
