#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd -P)
inc=${1:?supply path to patched bootable/recovery}/tb371fc17
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
"${CXX:-c++}" -std=c++17 -Wall -Wextra -Werror -pedantic -O1 -g -I"$inc" "$here/format_test.cpp" -o "$scratch/test"
"$scratch/test" "$scratch"
