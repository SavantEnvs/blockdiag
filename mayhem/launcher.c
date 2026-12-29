/* launcher.c — a tiny ELF that exec()s a Python script (an Atheris harness or the test runner),
 * forwarding argv.
 *
 * Mayhem requires every fuzz target `cmd:` to be an ELF binary. blockdiag is pure Python, so the
 * Atheris libFuzzer harnesses are `.py` files; this shim is the ELF Mayhem launches. It execs
 * `<venv python> <PY_SCRIPT> <args...>`, handing the libFuzzer/Atheris flags straight through.
 * It points PYTHONPATH at the checked-out source so a patched tree is what runs; the egg-info that
 * build.sh generates under /mayhem/src registers blockdiag's entry points (node shapes, plugins).
 *
 * Built with $DEBUG_FLAGS (DWARF <= 3) and dynamically linked so the verify-repo sabotage oracle
 * (LD_PRELOAD constructor) can neuter it.
 */
#include <stdlib.h>
#include <unistd.h>

/* the pinned Python 3.11 venv the Dockerfile builds (Pillow < 10 needs <= 3.11) */
#define PYTHON "/opt/toolchains/python/venv/bin/python"

#ifndef PY_SCRIPT
#define PY_SCRIPT "/mayhem/mayhem/fuzz_parse.py"
#endif

int main(int argc, char **argv) {
    setenv("PYTHONPATH", "/mayhem/src", 1);
    setenv("PYTHONDONTWRITEBYTECODE", "1", 1);
    char **nv = (char **)malloc((size_t)(argc + 2) * sizeof(char *));
    if (!nv) return 1;
    nv[0] = (char *)PYTHON;
    nv[1] = (char *)PY_SCRIPT;
    for (int i = 1; i < argc; i++) nv[i + 1] = argv[i];
    nv[argc + 1] = NULL;
    execv(PYTHON, nv);
    return 127; /* exec failed */
}
