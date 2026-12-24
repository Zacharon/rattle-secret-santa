# 🎅 A Secret Santa draw with a proof

[![Proof](https://github.com/Zacharon/rattle-secret-santa/actions/workflows/proof.yml/badge.svg)](https://github.com/Zacharon/rattle-secret-santa/actions/workflows/proof.yml)

You list who takes part and who can't draw whom. Each person then opens one envelope and sees one name. The program is written in [Rattle](https://github.com/anthropics/rattle), Anthropic's Rust-like language for programs that carry a machine-checked proof.

[![Eight envelopes for a Secret Santa, two of them open, above a terminal that shows the command for one of them](preview.png)](santa/video/silver-lanes.mp4)

*Click the picture for the 53-second video.*

## What Rattle has proved

- **A draw is fair.** Each person gives once and receives once. Nobody draws themselves, or anyone you keep them apart from.
- **A refusal is right.** If the program says that no fair draw exists, none does.
- **An envelope shows one person's match** and nobody else's.

[The claim in plain English](santa/draw/specs/README.md) has the details, next to [the text that Rattle checks](santa/draw/specs/Lib.antt). A proof is worth as much as its claim, so start there if you want to find fault.

We planted [19 bugs](santa/variants/README.md) to test the proof, such as one that lets you draw yourself. Rattle refused all 19.

## Try it

**The program.** Download `secret_santa` from [the latest release](https://github.com/Zacharon/rattle-secret-santa/releases/latest). It runs on x86-64 Linux with AVX2, and in WSL 2. GitHub built and proved it from this repository, and [the log is public](https://github.com/Zacharon/rattle-secret-santa/actions/workflows/proof.yml).

```console
$ chmod +x secret_santa
$ ./secret_santa < santa/examples/north-pole.txt
Jingle bells! The sleigh is packed, with a fair draw for 8 on the list.
Run it again with one name to open that envelope.
$ ./secret_santa Rudolph < santa/examples/north-pole.txt
*<|:-) Ho ho ho, Rudolph! You are Secret Santa to Mrs Claus.
```

**On a Mac or on Windows,** Node 24 runs the same source through a small translator. The proof doesn't cover this route.

```sh
node santa/model/run.ts santa/examples/north-pole.txt Rudolph
```

**Your own list** is a text file:

```
seed any words you like
name Ada
name Grace
name Linus
apart Ada, Grace
```

That one has no fair draw, and the program tells you so. Add a fourth name and it works. Keep the file to yourself: whoever has it can open every envelope.

**The proof.** You need 16 GB of memory, about 50 GB of disk, git, curl, zstd, gcc and [Bazelisk](https://github.com/bazelbuild/bazelisk) installed as `bazel`. The first run takes 10 minutes or more.

```sh
git clone https://github.com/Zacharon/rattle-secret-santa
cd rattle-secret-santa
santa/setup.sh
cd santa
bazel build //filter:secret_santa
```

## What the proof leaves out

- **Luck and secrecy.** Some draws come up more often than others, and the list file decides all of them.
- **Time and memory.** A list of 3,000 names took 2.3 seconds. One of 10,000 had no answer after 20.
- **Rattle's own trusted parts.** Rattle is a research preview, with [known holes](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md).
- **The compiler's origin.** Anthropic publishes no compiled version. `setup.sh` downloads [a third party's build](https://github.com/Decryptu/rattle-prebuilt) and checks its hash, which three separate builders reported.

## Read more

[`santa/README.md`](santa/README.md) covers how the search works, how the proof goes, and each test. Claude Code wrote the code, the claim and the proofs, and Zach directed it. This project has no connection to Anthropic.

Licensed under [Apache 2.0](LICENSE), as Rattle is.
