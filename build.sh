#!/bin/sh
# Local build helper: passes explicit tool paths (ninja otherwise tries to re-download tools).
# Needs: build/tools/{dtk-patched,objdiff-cli,sjiswrap.exe,wibo}, build/binutils, build/compilers.
# dtk-patched = dtk v1.9.0 + patches/dtk-1.9.0-bss-range-warning.patch (needed for the original DOL).
set -e
B="$(cd "$(dirname "$0")" && pwd)/build"
python3 configure.py --binutils "$B/binutils" --compilers "$B/compilers" --dtk "$B/tools/dtk-patched" \
  --objdiff "$B/tools/objdiff-cli" --sjiswrap "$B/tools/sjiswrap.exe" --wrapper "$B/tools/wibo" "$@"
ninja -j1
