# How the proof was planned

Written on 2026-12-21 and 22, before anything was proved, and kept as it was. **The proof is done now, in [`draw/proofs/`](draw/proofs) and [`filter/proofs/`](filter/proofs), and it differs from this plan in places.** ["How the proof goes"](README.md#-how-the-proof-goes) in the README describes the real one. The sources are those of upstream at commit `3237c1496`. Nothing has checked the `antt` blocks below, which are sketches.

## Why a refusal means that no fair draw exists

`place` looks for a giver for one receiver. It has two laws, and the rest follows from them. `parts` in `model/check.ts` tested both on 200,000 random states, also ones that never come up, and found no counterexample.

**Law 1, if it finds one.** `Perm (nobody ∷ after) (receiver ∷ before)`: one empty entry was traded for the receiver, and nothing else came or went. It needs no condition on `before`.

- An empty entry was filled: this is `set_permutes`.
- After a swap: the inner call gives `Perm (nobody ∷ moved) (previous ∷ before)`. Setting the entry gives `Perm (previous ∷ after) (receiver ∷ moved)`. Put `nobody` in front of the second and join the two, and `previous` stands on both sides. `Perm.cons_inv` takes it away. This needs that the giver's entry in `moved` is still `previous`, since an inner call only changes entries of those who are left to ask.

**Law 2, if it is stuck.** Say `gone` are the givers who were asked. Then each of them holds someone, and nobody who is still left may give to the receiver or to anyone that `gone` holds. Both calls only shrink `left`, so what holds for the longer list holds for the shorter one.

`place_all` starts each search with everyone. So if it is stuck, all who may give to the receiver, or to anyone that `gone` holds, are in `gone`. Those are `length gone + 1` different receivers, by law 1. A fair draw would give each of them its own giver from `gone`, and there is one too few.

After the last receiver, law 1 has been used `count` times on a draw of `count` empty entries. So the draw is a permutation of the receivers, and thus of all positions.

## Lemmas to write

By induction, since no tactic does that. All but the last three are about `Choose.antt` and cite no goal of the code, so they can go in `draw/lemmas/` or `draw/proofs/`.

| Lemma | Says | For |
|---|---|---|
| `shuffled-perm` | `Perm (shuffled n state).0 (positions n)`, from `Perm.perm_middle` and `take-append-drop` | `Fair`, law 2 |
| `take_first-splits` | What it found passes. The input is `front ++ found ∷ back`, the rest is `front ++ back`, and nothing in `front` passes. | Both laws |
| `place-fuel` | Any fuel of at least `length left` gives the same as `length left` | `place`'s own clause: its second call has less left than the twin's fuel |
| `place-leaves` | Entries of those who are not in `left` stay, and the length too | Law 1, bounds |
| `place-allowed` | An entry that isn't `nobody` is one that may be, before and after | `all_allowed` |
| `place-perm` | Law 1 | `once_each` |
| `place-stuck` | Law 2 | `complete` |
| `too-few` | If `d` sends the different receivers `R` to different givers, all in `G`, then `length R ≤ length G` | `complete` |
| `place_all-fair`, `place_all-complete` | The two results above | `choose` |
| `split-found`, `split-none` | Relate `cut` to `split` when it finds a separator, and when it doesn't | `cut` |
| `pair-split` | `with_pair group (split 44 text)` in terms of the first comma. A second one makes both sides `none`, since `is_name` refuses it. | `add_line`. The code cuts once, where the spec splits at all commas. |

## Found upstream

Paths are below `upstream/`, which `setup.sh` fetches.

| What | Where | For |
|---|---|---|
| `set_permutes`, `at_set_same`, `at_set_other`, `take_next`, `drop_next` | `rattle/library/core/specs/Lemmas/Unsafe/Elements.antt` | Law 1, `take_first` |
| `Perm`, `cons_inv`, `perm_middle`, `exists_perm_cons_of_mem`, `nodup` | `antt/lib/src/List/Permutation.antt` | Both laws |
| `Subperm`, with `length-le` | `antt/lib/src/List/Defs/SubpermCore.antt`, `Nodup.antt` | `too-few`. A list with no repeats whose members are all in another is a `Subperm` of it. |
| `Vec::insert`, `Vec::remove` | `rattle/library/alloc/src/vec/editing.rt` | Their clauses are the twin's `take .. ++ n ∷ drop ..`, and `HasAt` with `take .. ++ drop ..` |
| `wrapping_mul`, `wrapping_add` | `rattle/library/core/src/num/unsigned/arithmetic.rt` | `stir`. The spec takes `% 2 ^ 64` at the same three steps, in the same order. |
| `equal_appends`, `equal_clones` | `rattle/library/core/specs/Lemmas/Traits/Clone.antt` | `append`, `copy`, `copy_text`, so that nothing else meets clones |
| `same_if_list_eq`, `list_eq_itself` | `rattle/library/core/specs/Lemmas/Traits/CmpLists.antt` | `same` |
| `only_own` | `rattle/library/std/specs/Lemmas/Claims.antt` | `main` |

For `main`, copy `rattle/examples/zlib/compress`. It has the same shape: it reads its arguments, then all of its input, and then writes once.

## Loop invariants

All but `main` is `#![total]`, so a `while` or a `loop` needs a measure, and `place` a size.

```antt
place-size = the length of `left`

choose = record {
  loop-byte = λ now. foldl stir now.state now.byte-iterator ≡ foldl stir 0 now.group.now.seed;
  -- the entries pushed so far
  loop-_ = λ now. now.draw ≡ replicate (length now.draw) now.count;
  loop-receiver = λ now.
      place_all (specs.may_give now.group.now) now.count now.givers now.receiver-iterator now.draw
      ≡ specs.chosen now.group.now;
}
shuffled = record { loop-i = λ now. (now.order, now.now) ≡ specs.Choose.shuffled now.i now.args.state; }
take_first = record {
  asking = λ now. (now.at ≤ length now.left.old) × "nothing in `take now.at now.left.old` passes";
  asking-measure = λ now. length now.left - now.at;
}
read = record {
  reading = λ now. with_lines now.group (split 10 now.rest.now) ≡ with_lines empty (split 10 now.input.now);
  reading-measure = λ now. length now.rest;
}
envelope = record {
  loop-giver = λ now.
      now.text ++ specs.envelope now.group.now now.name.now
        (drop now.giver now.group.now.people) (drop now.giver now.draw.now)
      ≡ specs.envelope now.group.now now.name.now now.group.now.people now.draw.now;
}
```

- If `cut` finds a newline, there is at least one more piece in `split 10 rest`. Show that the CR check implements `before_newline`. If `cut` finds no newline, `split 10 rest ≡ [ rest ]` by `split-none`, and the final line is passed unchanged.
- `choose`'s loop also has to carry what `place` requires: the length of the draw, and its entries' bound.
- In `are_apart`, `is_listed`, `is_sound`, `is_name` and `is_text`, the invariant says that the test on the whole list equals the test on what is left.

## Which goals are hardest

An estimate, hardest first.

1. **`choose`'s `complete`.** Law 2, and then `too-few` with the right two lists.
2. **Law 1's swap case,** which needs `place-leaves` first.
3. **`place`'s `found` and `stuck`.** Each path is one clause of the twin, but `place-fuel` has to be used at both calls.
4. **`add_line`'s `apart` case.**
5. The rest should be a few lines each.

If law 2 won't close after three approaches, the smaller claim is still worth having: drop `complete` from `choose`, and let `Settles` say only "gives a fair draw or refuses". Say so plainly in the README then, since 07, 08 and 09 would prove.

## Syntax that I was unsure of

AnTT and the reference front end accept all of these, so the syntax and the types are settled. The questions about proofs and invariants are still open: how a loop over `_` is named, and what a model's value looks like in a goal.

| What | Copied from, under `upstream/rattle/` | The doubt |
|---|---|---|
| `mod _ (group : Group) where` with a record inside it, and `Fair group draw` after it | `mod _ {P : Type 0} (text : ..)` in `library/std/specs/System/Env.antt`; records inside a block in `library/std/specs/Concurrency/Scoped.antt` | Whether the parameter comes first in both |
| `specs.Choose` under the name `twin` | `examples/exprc/src/lib.rt` | None |
| A pair next to an `elim` on `Option (ℕ × List ℕ)`, with `it.0` and `swap.1` | `onto_name` and `variables` in `library/std/specs/System/Env.antt` | Whether the pairs' types are found under the `let`s |
| `place`'s two calls inside `elim` and `let`, both on `fuel` | `first_value` in the same file | "Written in the call and not through a `let`". The fuel is the pattern's own variable, so I expect it to pass. |
| `foldl stir 0 seed` | `examples/zlib/cli/specs/Filter.antt` | None |
| `Ends (_ ∷ _ ∷ _) status output _`, and then `Ends _ .. none` | Another draft, unpublished | The order of overlapping clauses counts |
| `(name other : _) (rest : List (List ℕ)) → first ≡ Some name → ..` | Another draft, unpublished | Several names with `_` |
| A model whose struct holds `Vec<Vec<u8>>` and `Vec<(Vec<u8>, Vec<u8>)>` | `Filling` in `examples/zlib/common`; `Vec<Vec<u8>>` in `tests/prover/clones/vectors` | That its value is a list of lists as it is |
| `same(&pair.0, one)`, where a `&Vec<u8>` becomes a `&[u8]` | Another draft, unpublished | That one passes a whole `Vec`, and this a field of a tuple behind a `&` |
| `for &byte in &group.seed`, `for pair in &group.apart` | `for thing in &scene.things` in `examples/ray_tracer/ordinary` | The `&byte` pattern on a `&Vec` |
| `for _ in 0..count` in total code | `examples/zlib/format/src/deflate.rt` | The invariant's name for a loop over `_`. Label it if there is none. |
| `(now >> 32) as usize % (i + 1)` | The `rattle` skill's table | How `as` binds against `%`. It is as in Rust, I expect. |
| `let (givers, state) = shuffled(count, state);`, which hides the first `state` | Another draft, unpublished | None |
| `#[total]` on `answer` in a `#![never_panics]` crate | `encode` in `examples/zlib/compress/src/main.rt` | None |
| `for &byte in text` before `text.len() > 0` in `is_text` | | None. The spec tests the length first, but `&&` is the same either way. |

## Speed

Each search removes a giver from consideration at most once. As the list of remaining givers shrinks, the search can still scan it repeatedly, and each eligibility check may scan every exclusion. For `n` entries and `p` exclusions, this bounds the search by O(n³(p + 1)) name comparisons. In the model, 70 people with 630 pairs took about a quarter of a second. An earlier run with 100 people and 1,275 pairs hit the model's 100-million-step limit.
