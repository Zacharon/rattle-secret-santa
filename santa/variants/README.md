# Broken versions that must fail to prove

**The prover refused all 19 on 2026-12-24,** while the real version proves. Each patch plants one bug. One that proves would mean that the claim is too weak.

Apply from the top folder, build from `santa/`, then undo:

```sh
git apply santa/variants/01-self-draw-allowed.patch
(cd santa && bazel build //filter:secret_santa)
git apply -R santa/variants/01-self-draw-allowed.patch
```

`check.ts variants` applies each patch to a copy of the source and runs it. It caught all 19 on 2026-12-21. "Shown wrong by" is what the run saw. The numbers are those of the promise in [`draw/specs/README.md`](../draw/specs/README.md). The last column is the function whose own clause stays open.

| Patch | Bug | Shown wrong by | Breaks | Clause of |
|---|---|---|---|---|
| 01-self-draw-allowed | Nothing stops a self-draw | Someone draws themselves | 2 | `may_give` |
| 02-exclusions-ignored | `apart` is ignored | A pair that is kept apart | 3 | `may_give` |
| 03-apart-one-way-only | `apart` holds in one direction | A pair that is kept apart | 3 | `are_apart` |
| 04-twice-listed-draws-self | Compares places and not names | Holly, listed twice, draws Holly | 2 | `may_give` |
| 05-receives-twice | After a swap, the giver keeps the old receiver too | Someone receives twice, and someone never | 1 | `place`, `found` |
| 06-retry-with-no-bound | Shuffles again until it fits | A list with no fair draw: it never ends | 7 | `choose`: no measure can exist for its loop. Also `chosen`. |
| 07-never-asks-for-a-swap | Passes over a giver who is taken | Refuses, though a draw exists | 4 | `place`, `found` and `stuck` |
| 08-gives-up-after-one-swap | If the first swap fails, asks nobody else | Refuses, though a draw exists | 4 | `place`, `stuck` |
| 09-refuses-everything | Refuses each list with a name on it | Refuses, though a draw exists | 4 | `choose`, `complete` |
| 10-new-draw-for-each-name | The name asked for goes into the seed | Two envelopes hold the same person | 5 | `open_envelope` |
| 11-shows-every-pairing | Prints all of the matches | Someone else's match | 6 | `envelope` |
| 12-shows-the-first-match-only | Stops after one line | A name listed twice gets one line | 1 | `envelope` |
| 13-misspelt-pair-ignored | One name of a pair may be unknown | `apart Holly, Ivi` is accepted | Status 2 | `is_sound` |
| 14-no-seed-needed | A list with no seed is fine | Status 0 and not 2 | Status 2 | `is_sound` |
| 15-skips-unreadable-lines | Skips a line that it can't read | `nmae Comet` is accepted | Status 2 | `add_line` |
| 16-space-at-the-end-of-a-name | `Holly` and `Holly ` are two people | Status 0 and not 2 | Status 2 | `is_name` |
| 17-refusal-exits-with-0 | The refusal has status 0 | Status 0 where no draw exists | Status 3 | `pack_the_sleigh`, `open_envelope` |
| 18-failed-write-ignored | A failed write is ignored | Status 0 after a failed write | Status 1 | `main` |
| 19-second-name-ignored | Uses the first of two names | Status 0 and not 2 | Status 2 | `answer` |

07, 08 and 09 meet claims 1 to 3 whenever they give a draw. Only "it only refuses for a reason" rules them out. 10 gives a fair draw in every single run, and only claim 5 rules it out.

## Refused for the right reason

A build can also fail for a dull reason: the proofs name things in the code, so they may no longer fit the changed code. That was so for 05, 06, 07, 08 and 18. For those five, the proofs were fitted to the changed code in a scratch copy and built again, until only the bug's own goals were open. For 06 and 08 the first build alone would have been no evidence at all.

For each variant there is also a small case in which its function's contract is false, and not only unproved. For all but 18, the prover checked what the claim says in that case. What the changed code gives was read from the source.
