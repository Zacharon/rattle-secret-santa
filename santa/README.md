# 🎄 Silver Lanes: a Secret Santa draw

*Candy canes and silver lanes aglow.* One list, one sleigh, and one envelope at a time.

🎬 [Watch the 53-second video](video/silver-lanes.mp4).

Dated 2026-12-24. **Proved against its stated contract, on Rattle's model of x86 and Linux.** If the program gives a draw, the draw is fair. If it says that no fair draw exists, none does. It was checked with a community build of Rattle's compiler, since there is no official one to download, and Rattle is a research preview. [What the proof rests on](#-what-the-proof-rests-on) has the rest.

## 🦌 How it works

Write the guest list:

```
# The North Pole workshop party
seed candy canes and silver lanes aglow
name Rudolph
name Santa
name Mrs Claus
name Pepper
apart Santa, Mrs Claus
```

Check it once. This shows nothing about who has whom:

```
$ secret_santa < north-pole.txt
Jingle bells! The sleigh is packed, with a fair draw for 8 on the list.
Run it again with one name to open that envelope.
```

Then each person opens their own envelope:

```
$ secret_santa Rudolph < north-pole.txt
*<|:-) Ho ho ho, Rudolph! You are Secret Santa to Mrs Claus.
```

If the list can't work, it says so and exits with 3:

```
$ secret_santa < snowed-in.txt
Not even Santa's sleigh can find a fair draw for this list.
Keep fewer people apart, or invite another elf.
```

These outputs are real, for the two lists in [`examples/`](examples). The list shown above is shortened.

## 🎁 What it promises

Each entry gives once and receives once. Nobody draws their own name or a name they are kept apart from. **For a valid list, status 3 means no allowed draw exists.** The [plain-English contract](draw/specs/README.md) explains duplicate names, input rules and other exit statuses.

## 📦 What is in the sack

| Path | What it is | State |
|---|---|---|
| [`draw/specs/`](draw/specs/README.md) | The claim, with a plain-English version | Proved |
| [`draw/src/lib.rt`](draw/src/lib.rt) | The list, the draw and the words | Proved |
| [`filter/src/main.rt`](filter/src/main.rt) | The program `secret_santa` | Proved |
| [`draw/proofs/`](draw/proofs), [`filter/proofs/`](filter/proofs) | The proofs, about 1,500 lines | Checked by the prover |
| [`variants/`](variants/README.md) | Nineteen planted bugs that must fail to prove | All 19 refused by the prover |
| [`model/`](model/check.ts) | Runs the text of the two `.rt` files in TypeScript, against the spec and against brute force | Run, see below |
| [`check/`](check/README.md) | Checks the source without a Rattle compiler, which came first | Run, see below |
| [`video/`](video/README.md) | The video, and what draws it | |
| [`setup.sh`](setup.sh) | Fetches Rattle and a compiler, with their hashes checked | |
| [`NOTES.md`](NOTES.md) | The plan for the proofs, from before they were written | |

## ❄️ The three design choices

### The seed

The seed lines determine the order in which the matching search considers people. Reusing the same list and seed gives the same assignments. Reading the seed from the list also fits Rattle's filter contract, which permits only standard input and output calls.

Finish the guest list and exclusions, then generate the seed once. Keep that version of the list for every envelope. Run this command and copy its output into the list as a new line.

```sh
printf 'seed %s\n' "$(head -c 16 /dev/urandom | base64)"
```

**The odds change as matches become known.** With three people and no exclusions, learning that Rudolph gives to Holly forces Holly to give to Ivy and Ivy to give to Rudolph. Silver Lanes computes the whole assignment from the saved list. Opening envelopes reveals it one match at a time.

The search also favors some complete draws over others before anyone opens an envelope. The model measured this over 100,000 numbered seeds for each group:

| Group | Fair draws | An even share | Rarest | Commonest |
|---|---|---|---|---|
| 4 people | 9 | 11,111 | 5,461 | 14,053 |
| 5 people | 44 | 2,273 | 1,652 | 2,792 |
| 5 people, 1 couple | 24 | 4,167 | 4,069 | 4,250 |
| 6 people, 2 couples | 116 | 862 | 296 | 1,346 |

Each valid draw came up in these samples. The contract covers valid assignments and repeatability. It makes no probability guarantee.

### The secret

A run with a name prints only the assignments for that name. A run without a name prints a summary. Anyone who has the seeded list can request any envelope or try different seeds. Adding seed lines from several people still lets whoever controls the final list choose what goes into it.

The program creates no files and checks no identities. The organiser can run it for each name and hand off each result separately. Anyone who handles those results can see the matches they contain.

### The search

A shuffle that starts over until it fits never ends if nothing fits. A search that tries every draw does end, but a big list could take it longer than until next Christmas.

This search places receivers one by one. It can move an earlier match to another giver to make room. During each search for a new match, each giver is considered for a swap at most once. If the search gets stuck, the receivers it reached have too few eligible givers between them. [How the proof goes](#-how-the-proof-goes) turns that into a proof.

## 🎅 The proof

Run on 2026-12-24 on an Intel i5-1240P with Ubuntu 24.04 in WSL 2, with upstream at `3237c1496`.

| What | Result |
|---|---|
| `bazel build //filter:secret_santa`, from clean, with no option that relaxes a check | Exit status 0, every goal closed, in 10 minutes |
| The source and the claim | Unchanged. Only files in `proofs/` were added, and later some comments corrected. |
| The proved program on 400 random lists, against brute force | All right: 251 with a fair draw, 149 without |
| The 19 variants, each built with the prover | [All 19 refused](variants/README.md) |
| A second agent, told to prove the result wrong | It read every proof, rebuilt the same program byte for byte from its own clone, and had four more bugs refused, along with an open goal, a hole and an axiom |

The program's SHA-256 is `3fb1340b6df91a58935c3e62952e2285d592e1b016b62b3ad206c597f79c5802`. Claude wrote the code, the claim and the proofs.

### 🧵 How the proof goes

The hard part is that a refusal is always right. A search that gets stuck leaves a list: the receiver it was placing, and everyone whom the givers it asked already have. Nobody who wasn't asked may give to anyone on that list. Now suppose there were a fair draw. Wherever it gives someone on the list, our draw does so at the same place. So ours has at least as many of them as the fair one, which has them all. But ours still lacks the receiver, so it has one too few.

[`Asking.antt`](draw/proofs/Asking.antt) has one search, and [`Drawing.antt`](draw/proofs/Drawing.antt) has the whole draw.

### 🧱 What the proof rests on

- **Rattle's own trusted parts:** AnTT, whose documentation lists open soundness problems, the front end that turns source into MIR, and the model of x86 and Linux. See [the threat model](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md).
- **A compiler from a stranger.** It is [Decryptu/rattle-prebuilt](https://github.com/Decryptu/rattle-prebuilt), whose SHA-256 `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0` three separate builders reported.
- **The claim itself.** The proof says that the program does what [`Lib.antt`](draw/specs/Lib.antt) states, and no more.

It doesn't promise that the program finishes in any given time, or has enough memory or stack. A list of 3,000 names took 2.3 seconds, and one of 10,000 had no answer after 20. It doesn't promise that a draw is random or secret either.

## 🔔 What was tested before the proof

On 2026-12-21, with Node 24.23.0, from the top folder:

```sh
node santa/model/check.ts small 6
node santa/model/check.ts random 60000
node santa/model/check.ts big
node santa/model/check.ts lists 100000
node santa/model/check.ts parts 200000
node santa/model/check.ts spread 100000
node santa/model/check.ts variants
node santa/model/run.ts santa/examples/north-pole.txt Rudolph
```

| Run | Compared | Result |
|---|---|---|
| `small` | **Every** way to keep pairs apart among 0 to 6 people: 33,868 lists. A fair draw exists for 25,256 of them, by brute force. | Nothing unexpected, 25 s |
| | The spec's `Fair` with its plain meaning, on 180,382 draws, both fair and unfair | No difference |
| `random` | 60,000 random groups, three in four with up to 7 people and the rest with up to 12, some with a name listed twice. A fair draw exists for 24,526, by brute force. | Nothing unexpected, 39 s |
| `big` | 20, 40 and 70 people, with an answer that is known without a search | Nothing unexpected, 1 s |
| `lists` | 100,000 made-up files and command lines, 4,000 read or write failures, plus line endings and names with punctuation | Nothing unexpected |
| `parts` | 200,000 random states of `place`, with its function in the spec and with the two laws in `NOTES.md` | Nothing unexpected, 13 s |
| `variants` | Each of the 19 patches, applied to a copy | All 19 caught, 6 s |

In `small` and `random` each list is played as a family would: one run with no name, then one for each name. The printed lines alone are checked, by [`family.ts`](model/family.ts), which uses nothing from the spec.

**This is testing, and no proof.** [`run-rt.ts`](model/run-rt.ts) reads the real source, but it is a small translator written for these two files, and it skips types, borrows and contracts. It can't tell whether they compile. [`spec.ts`](model/spec.ts) is a hand copy of the spec.

## 🧊 Checked without a compiler

On 2026-12-22, before there was a compiler to use, with AnTT and the reference front end built from the pinned clone. [`check/`](check/README.md) repeats it.

| What | Result |
|---|---|
| The three files of `draw/specs/`, in AnTT | All 37 declarations accepted |
| The 41 `requires`, `ensures` and `always` clauses of both `.rt` files, in AnTT | All accepted |
| The spec evaluated by AnTT on 62 lists, against what the source gives in the model | No difference. So the hand copy was right on these. |
| Names and types of `draw/src/lib.rt`, against Rattle's own `core` and `alloc` | No errors |
| The same for `filter/src/main.rt`, with stand-ins for `env::args` and `cli` | No errors |
| Every function body of the 19 variants | All parse |
| **The draw as an executable, on 41 lists, with and without a name** | **All 82 answers are the expected ones** |

Each kind of check was also given planted mistakes, and refused them: a wrong type, a misspelt name, a missing method, a missing argument, a syntax error, a wrong answer and a badly typed clause.

**What this leaves out.** That front end doesn't check borrows, moves, missing `match` arms or contracts, and it proves nothing. Two lines of `draw` were changed to fit without `std`, and [`check/adapt.py`](check/adapt.py) says how. AnTT was built with a newer Rust than the one it pins. The proof above settles what this left open.

## 🧣 Check the proof yourself

You need x86-64 Linux with AVX2 (WSL 2 works), 16 GB of memory, about 50 GB of disk, git, curl, zstd, gcc, and [Bazelisk](https://github.com/bazelbuild/bazelisk) installed as `bazel`. From the top folder:

```sh
santa/setup.sh
cd santa
bazel build //filter:secret_santa
bazel-bin/filter/secret_santa Rudolph < examples/north-pole.txt
```

[`setup.sh`](setup.sh) puts Rattle's source and the compiler in `upstream/`, next to `santa/`, and stops if a hash is wrong. The first build proves Rattle's library too. It took 10 minutes and 10 GB of memory on a laptop with 16 GB. On a machine that is short of memory, add `--jobs=2`.

An exit status of 0 is the evidence. Bazel prints no word like "proved", and a refused build leaves an older executable where it was. While you change the code or the proofs, `bazel run //filter:secret_santa.dev` shows the open goals.
