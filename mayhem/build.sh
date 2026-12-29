#!/usr/bin/env bash
#
# blockdiag/mayhem/build.sh — blockdiag is PURE PYTHON, so there is nothing to sanitize-compile.
# Mayhem needs an ELF as each target's `cmd:`, so this builds one tiny C launcher per Python entry
# point (mayhem/launcher.c: sets PYTHONPATH=/mayhem/src and exec()s `python3 <script>`), and
# generates the egg-info that registers blockdiag's entry points (node shapes, plugins), which
# `import blockdiag` needs. The Python 3.11 venv with the deps (atheris, funcparserlib, Pillow 9.5,
# webcolors, setuptools) lives at /opt/toolchains/python/venv, built by the Dockerfile; this script needs no network and is idempotent.
set -euo pipefail

# clang rejects SOURCE_DATE_EPOCH='' — must be unset or a valid integer.
[ -n "${SOURCE_DATE_EPOCH:-}" ] || unset SOURCE_DATE_EPOCH

SRC="${SRC:-/mayhem}"
cd "$SRC"

: "${CC:=clang}"
# DWARF <= 3 on the launchers (SPEC §6.2 item 10)
: "${DEBUG_FLAGS:=-g -gdwarf-3}"
echo "SANITIZER_FLAGS=${SANITIZER_FLAGS:-<unset>} (pure-Python project; not applied to the exec launchers)"

# entry points -> src/blockdiag.egg-info (gitignored upstream; recreated here after a git clean -ffdX)
/opt/toolchains/python/venv/bin/python -W ignore setup.py -q egg_info

build_launcher() {
  local out="$1" script="$2"
  echo "--- compiling launcher $SRC/$out -> $script ---"
  # Dynamically linked so the verify-repo sabotage oracle's LD_PRELOAD can reach it.
  "$CC" $DEBUG_FLAGS -O1 -DPY_SCRIPT="\"$script\"" -o "$SRC/$out" mayhem/launcher.c
  chmod +x "$SRC/$out"
}

build_launcher fuzz-parse  "$SRC/mayhem/fuzz_parse.py"
build_launcher fuzz-build  "$SRC/mayhem/fuzz_build.py"
build_launcher fuzz-render "$SRC/mayhem/fuzz_render.py"
build_launcher fuzz-config "$SRC/mayhem/fuzz_config.py"
# test oracle runner (driven by mayhem/test.sh through this ELF so the sabotage check can neuter it)
build_launcher blockdiag-tests "$SRC/mayhem/run_tests.py"

echo "build.sh complete:"
ls -la "$SRC"/fuzz-parse "$SRC"/fuzz-build "$SRC"/fuzz-render "$SRC"/fuzz-config "$SRC"/blockdiag-tests
