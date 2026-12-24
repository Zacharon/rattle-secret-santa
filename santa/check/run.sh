#!/bin/bash
# Checks the source with Rattle's own tools, but without the Rattle compiler. README.md beside this says what that covers.
#
#   check/run.sh WORK [specs|source|program]
#
# WORK is a scratch folder outside this repository, with about 6 GB free. Nothing else is written to, and nothing is installed.
# Set CAP to a command to run the heavy steps under, such as one that limits memory.
set -euo pipefail

here=$(dirname "$(realpath "$0")") santa=$(realpath "$here/..")
upstream=${UPSTREAM:-$santa/../upstream}
mkdir -p "$1" && work=$(realpath "$1") what=${2:-source}
up=$work/up/rattle antt=$work/target/release/antt
export ANTT_CACHE_DIR=$work/antt-cache
antt() { ${CAP:-} "$antt" "$@"; }

# ---- AnTT, from the clone's own source, with the packages that its lock file pins
[ -d "$up" ] || { mkdir -p "$work/up"; tar -C "$upstream" --exclude=.git -cf - . | tar -C "$work/up" -xf -; }
if [ ! -x "$antt" ]; then
  (cd "$work/up/antt" && RUSTUP_TOOLCHAIN=${RUSTUP_TOOLCHAIN:-nightly} CARGO_HOME=$work/cargo-home CARGO_TARGET_DIR=$work/target \
    ${CAP:-} cargo build --release --locked -p antt -j "${JOBS:-2}" \
    --config profile.release.lto=false --config profile.release.codegen-units=16)
fi

# ---- The specs, and each contract clause, as AnTT sees them
if [ "$what" = specs ]; then
  cd "$up"
  mkdir -p ports && cp -r "$santa/draw" ports/
  if ! grep -q '^draw folder' bootstrap/mounts/sources; then
    printf '%s folder %s\n' draw ports/draw core library/core cli examples/zlib/cli >> bootstrap/mounts/sources
    printf '%s\n' draw.Choose draw.Words core.Sequences.Search core.Traits.Cmp cli.Filter std.System.Io >> bootstrap/mounts/modules
  fi
  bootstrap/mounts/generate.sh
  cd build/mounts/draw
  cp "$santa/draw/specs/Lib.antt" src/specs.antt
  python3 "$here/clauses.py" src/Clauses.antt
  ELECTRON_RUN_AS_NODE=1 "${NODE:-node}" "$here/cases.ts" src/Cases.antt
  printf 'pub mod Cases\npub mod Clauses\n' >> src/Lib.antt
  python3 - <<'PY'
import json, os
mine = json.load(open('antt-project.json'))
logic = '../../../logic/generated'
for name, path in json.load(open(logic + '/antt-project.json'))['mounts'].items():
    mine['mounts'].setdefault(name, os.path.normpath(logic + '/' + path))
mine['mounts']['RattleGenerated'] = logic
mine['mounts'].update({'Rattle.' + it: '../' + it for it in ('core', 'cli', 'std')})
json.dump(mine, open('antt-project.json', 'w'), indent=1)
PY
  antt check src 2>&1 | grep -v 'warning: nothing\|warning: .* is brought\|^  \|: note:'
  exit
fi

# ---- The source, through the reference front end: names, types and MIR. It needs `core` and `alloc`, but `std` takes 17 GB.
mkdir -p "$work"/app/{draw,envs,cli,main,trial}
ELECTRON_RUN_AS_NODE=1 "${NODE:-node}" "$here/cases.ts" "$work/app/Cases.antt" "$work/app/cases.json"
python3 "$here/adapt.py" "$work/app" "$work/app/cases.json"
{
  for it in core global bump; do echo "$it $up/library/$it/src/lib.rt"; done
  echo "alloc $up/library/alloc/src/lib.rt global"
  echo "draw $work/app/draw/lib.rt alloc"
  echo "envs $work/app/envs/lib.rt"
  echo "cli $work/app/cli/lib.rt alloc"
  echo "secret_santa $work/app/main/main.rt alloc draw envs cli"
  echo "trial $work/app/trial/main.rt alloc bump draw"
} > "$work/crates"
# Rattle's stage0.sh, but it doesn't first prove its backend, and with ONLY it stops after translating those crates.
python3 - "$up/reference/stage0" <<'PY'
import sys
script = open(sys.argv[1] + '/stage0.sh').read()
def put(old, new):
    global script
    assert script.count(old) == 1, old
    script = script.replace(old, new)
start, end = script.index("# The backend's proof comes first"), script.index('# Writes "104')
script = script[:start] + script[end:]
put('  echo "${cuts[i - 1]} ${cuts[i]} $name"\n',
    '  [[ -z "${ONLY:-}" || " $ONLY " = *" $name "* ]] || continue\n  echo "${cuts[i - 1]} ${cuts[i]} $name"\n')
put('# search LOW HIGH', '[ -z "${ONLY:-}" ] || { echo "translated: $ONLY" >&2; exit 0; }\n\n# search LOW HIGH')
open(sys.argv[1] + '/front.sh', 'w').write(script)
PY
[ "$what" = program ] || export ONLY='draw secret_santa trial'
mkdir -p "$work/steps"
export ANTT=$antt JOBS=${JOBS:-1} JOB_MEMORY=${JOB_MEMORY:-8} WORK=$work/steps
cd "$work"
${CAP:-} bash "$up/reference/stage0/front.sh" --unproved crates trial
[ "$what" != program ] || { code=0; ./trial || code=$?; echo "trial: exit status $code. 100 means that every answer is the expected one."; }
