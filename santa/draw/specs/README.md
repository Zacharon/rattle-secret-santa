# What the Secret Santa draw promises, in plain English

**Rattle has proved that the program keeps this promise,** as [the README](../../README.md) says in detail. This page describes [`Lib.antt`](Lib.antt), which is the text that the prover holds the program to. If the two disagree, `Lib.antt` counts and this page is wrong.

## The promise

You run `secret_santa < list`, or `secret_santa NAME < list`. One of these happens.

| Exit status | Meaning | What was written |
|---|---|---|
| 0 | A fair draw exists | With no name: how many are on the list. With a name: whom that person gives to. |
| 3 | **No fair draw exists** | A refusal |
| 2 | The list can't be read, the name isn't on it, or there were two names or more | Which of the three |
| 1 | A read or a write failed, such as a full disk | Nothing, or the start of the right text. Ignore it. |

If the status is 0, there is a draw in which:

1. **Each entry gives once and receives once.**
2. **Nobody draws themselves.**
3. **Nobody draws someone they are kept apart from.** A pair on the list holds in both directions.

And:

4. **It only refuses for a reason.** Status 3 means that no draw at all meets 1 to 3. A program that gives up too early breaks this.
5. **Every run on the same list uses the same draw.** So the envelopes, opened one at a time, fit together.
6. **It shows only what was asked for.** A run with a name writes the matches for that name. A run with no name writes no pairings.
7. **The pure computation terminates.** The code uses `#[total]` for the parsing, matching and formatting. The input and output have their own contract and may wait indefinitely.

## A name listed twice

Such a name takes part twice: it gives two presents and gets two. It never draws itself, since the rule compares names and not places on the list. Its envelope has two lines.

So two different people called Holly need two names, such as `Holly B` and `Holly K`.

## What a list may hold

| Line | Meaning |
|---|---|
| `name NAME` | Someone takes part |
| `apart NAME, NAME` | These two never draw each other |
| `seed WORDS` | Words that pick the draw. At least one such line, and all of them count. |
| Empty, or starting with `#` | Nothing |

Files can use LF or CRLF line endings, and the final newline is optional. A name must have no commas, ASCII control characters or spaces at either end. Both names of a pair have to be on the list, spelled the same way, so a typo in a pair is reported. One malformed directive rejects the list.

A list with a seed and zero names has one empty draw. A list with one name has no valid draw.

## Not promised

- **That every draw is equally likely.** It isn't so. See "The seed" in [the README](../../README.md) for what was measured.
- **That access to an envelope is restricted to its giver.** Whoever has the seeded list can open every envelope.
- **That nobody can work a match out.** With three people, knowing your own gives you the rest.
- **That names are what they seem.** They are compared byte by byte, so `holly` and `Holly` are two people.
- **That it never runs out of memory or stack,** or that it is fast.

## Reading `Lib.antt`

| Name | Meaning |
|---|---|
| `Group` | What a list says: names, pairs, seed |
| `may_give` | The rule: different names, and no pair on the list |
| `Fair` | Claims 1 to 3. `Perm draw (positions n)` says that the draw's entries are all the places on the list, once each. |
| `chosen` | The draw for this list. Claim 5 is that this is a function of the list alone. |
| `read`, and what it uses | What a list may hold |
| `envelope` | Claim 6: the lines for one name |
| `Settles` | Status 0 with a fair draw, or status 3 because **every** draw fails to be fair |
| `Ends` | All of the table above except status 1 |

You needn't read the other two files to trust the claim. [`Words.antt`](Words.antt) has the exact texts. [`Choose.antt`](Choose.antt) has how the draw is found, and the claim holds it to `Fair` whatever it does.

The wording about reads and writes, and status 1, comes from `OnCourse` and `Exits` in Rattle's own [`Filter.antt`](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/examples/zlib/cli/specs/Filter.antt). [`main.rt`](../../filter/src/main.rt) applies it. Claim 7 is `#[total]` on all but `main`.

## Choices you may disagree with

- A name that is listed twice counts as two places. It could be refused instead.
- `apart` holds in both directions.
- One bad line refuses the whole list.
