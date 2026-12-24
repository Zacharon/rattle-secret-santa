# Checking the source without the Rattle compiler

This came first, on a machine that has no compiler. [The proof](../README.md#-the-proof) says more than all of it.

The clone in `../upstream` holds two tools that need only Cargo: AnTT, which is the proof checker, and a second front end for Rattle, which is written in AnTT. `run.sh` builds AnTT in a scratch folder and runs both on the source. It installs nothing.

```sh
export NODE=node   # 24 or later, which runs .ts files
santa/check/run.sh ~/.cache/silver-lanes specs
santa/check/run.sh ~/.cache/silver-lanes source
santa/check/run.sh ~/.cache/silver-lanes program
```

On a shared machine, set `CAP` to a script that ends in `exec systemd-run --user --scope -q -p MemoryMax=4G -p MemorySwapMax=12G nice -n 19 ionice -c3 "$@"`.

| Step | What it checks |
|---|---|
| `specs` | AnTT checks `draw/specs/`. It also checks each of the 41 `requires`, `ensures` and `always` clauses, written out as definitions by `clauses.py`. And it evaluates the spec itself on 62 lists, and compares that with what the source gives in `model/`. |
| `source` | The front end reads both `.rt` files, finds each name in Rattle's own `core` and `alloc`, checks the types and writes MIR. |
| `program` | The same for `core` and `alloc` too, and then makes an executable, `trial`. It runs the draw on the plain ASCII lists among those 62 and compares the answers with the model's. |

`adapt.py` changes three things first, since resolving `std` takes 17 GB. It says which.
