#!/usr/bin/env bash
# Fetches what the proof needs, beside this folder: Rattle's source at one commit, and a compiler built from it.
# It installs nothing and needs no root. Run it once, then: cd santa && bazel build //filter:secret_santa
#
# Anthropic publishes no compiler, and building one takes hours. This takes an unofficial build by a third party,
# https://github.com/Decryptu/rattle-prebuilt, and stops unless it has the hash that three separate builders reported
# (https://github.com/anthropics/rattle/issues/13 and /43). To trust nobody, build your own with upstream's bootstrap.sh.
set -euo pipefail
commit=3237c1496bb7566637d2bacf51c67d8c984d4e56
archive=90d6f508b55c08c34d7ed2f948891975eb593b5cfc6d047a7a9200d4191fb03c
compiler=f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0

for tool in git curl zstd tar sha256sum gcc; do
  command -v "$tool" > /dev/null || { echo "This needs $tool."; exit 1; }
done
grep -q -m1 avx2 /proc/cpuinfo || { echo "Rattle needs an x86-64 processor with AVX2."; exit 1; }
upstream=$(cd "$(dirname "$0")/.." && pwd)/upstream

if [ ! -e "$upstream" ]; then
  git init -q "$upstream"
  git -C "$upstream" fetch -q --depth 1 https://github.com/anthropics/rattle "$commit"
  git -C "$upstream" checkout -q FETCH_HEAD
fi
[ "$(git -C "$upstream" rev-parse HEAD)" = "$commit" ] || { echo "$upstream is at another commit than $commit."; exit 1; }

target=$upstream/rattle/build/rattle
if [ ! -e "$target" ]; then
  work=$(mktemp -d)
  trap 'rm -rf "$work"' EXIT
  curl -fL --retry 3 -o "$work/archive" \
    https://github.com/Decryptu/rattle-prebuilt/releases/download/build-3237c1496/rattle-bootstrapped.tar.zst
  echo "$archive  $work/archive" | sha256sum -c --quiet
  tar --zstd -xf "$work/archive" -C "$work" rattle/rattle/build/rattle  # nothing else from it is used
  echo "$compiler  $work/rattle/rattle/build/rattle" | sha256sum -c --quiet
  mkdir -p "$(dirname "$target")"
  mv "$work/rattle/rattle/build/rattle" "$target"
fi
echo "$compiler  $target" | sha256sum -c --quiet
echo "Ready. Next: cd santa && bazel build //filter:secret_santa"
