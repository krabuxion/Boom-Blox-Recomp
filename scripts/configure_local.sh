#!/bin/sh
# Configure using locally provided tools (avoids the template's download rules, e.g. when
# files.decomp.dev is unreachable). Expected layout, all under build/:
#   build/compilers/   (pinned compilers zip, extracted)    build/binutils/  (gc-wii-binutils)
#   build/tools/dtk-patched  (dtk 1.9.0 + patches/dtk-1.9.0-bss-range-warning.patch)
#   build/tools/objdiff-cli, build/tools/sjiswrap.exe, build/tools/wibo
set -e
B="$(cd "$(dirname "$0")/.." && pwd)/build"
python3 configure.py \
  --binutils "$B/binutils" --compilers "$B/compilers" \
  --dtk "$B/tools/dtk-patched" --objdiff "$B/tools/objdiff-cli" \
  --sjiswrap "$B/tools/sjiswrap.exe" --wrapper "$B/tools/wibo" "$@"
