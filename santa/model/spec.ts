/**
 * draw/specs/*.antt written out by hand in TypeScript, definition by definition, so that it can be run.
 * A slip in copying is possible. `family.ts` checks the program without any of this.
 */
export type Text = number[];
export interface Group { people: Text[]; apart: [Text, Text][]; seed: Text }

export const bytes = (text: string): Text => [...Buffer.from(text)];
const starts_with = (list: Text, needle: Text) => needle.length <= list.length && needle.every((b, i) => list[i] === b);

// ---- Lib.antt: what a fair draw is

export const same = (a: Text, b: Text) => a.length === b.length && a.every((x, i) => x === b[i]);
export const positions = (n: number): number[] => (n === 0 ? [] : [n - 1, ...positions(n - 1)]);
const name_at = (g: Group, i: number) => g.people[i] ?? [];
export const are_apart = (g: Group, one: Text, other: Text) =>
  g.apart.some((p) => (same(p[0], one) && same(p[1], other)) || (same(p[0], other) && same(p[1], one)));
export const may_give = (g: Group, giver: number, receiver: number) =>
  !same(name_at(g, giver), name_at(g, receiver)) && !are_apart(g, name_at(g, giver), name_at(g, receiver));

/** Perm: the same entries, each as often */
export const perm = (a: number[], b: number[]) => {
  const sorted = (l: number[]) => [...l].sort((x, y) => x - y);
  return same(sorted(a), sorted(b));
};
export const once_each = (g: Group, draw: number[]) => perm(draw, positions(g.people.length));
export const all_allowed = (g: Group, draw: number[]) => draw.every((receiver, giver) => may_give(g, giver, receiver));
export const fair = (g: Group, draw: number[]) => once_each(g, draw) && all_allowed(g, draw);

// ---- Lib.antt: what a list file means

export const is_text = (t: Text) => t.length >= 1 && t.every((b) => b >= 32 && b !== 127);
export const is_name = (t: Text) =>
  is_text(t) && !t.some((b) => b === 44) && (t[0] ?? 32) !== 32 && (t[Math.max(0, t.length - 1)] ?? 32) !== 32;
export function split(separator: number, text: Text): Text[] {
  const out: Text[] = [[]];
  for (const b of text) if (b === separator) out.push([]); else out.at(-1)!.push(b);
  return out;
}
const with_pair = (g: Group, names: Text[]): Group | null => {
  if (names.length !== 2) return null;
  const [one, other] = names as [Text, Text];
  return is_name(one) && starts_with(other, [32]) && is_name(other.slice(1))
    ? { ...g, apart: [...g.apart, [one, other.slice(1)]] } : null;
};
export const with_line = (g: Group, line: Text): Group | null =>
  line.length === 0 || line[0] === 35 ? g
  : starts_with(line, bytes('name ')) ? (is_name(line.slice(5)) ? { ...g, people: [...g.people, line.slice(5)] } : null)
  : starts_with(line, bytes('apart ')) ? with_pair(g, split(44, line.slice(6)))
  : starts_with(line, bytes('seed ')) ? (is_text(line.slice(5)) ? { ...g, seed: [...g.seed, ...line.slice(5), 10] } : null)
  : null;
export const is_listed = (g: Group, name: Text) => g.people.some((p) => same(p, name));
const is_sound = (g: Group) => g.seed.length >= 1 && g.apart.every((p) => is_listed(g, p[0]) && is_listed(g, p[1]));
export function read(input: Text): Group | null {
  let g: Group | null = { people: [], apart: [], seed: [] };
  const lines = split(10, input);
  for (const [i, line] of lines.entries()) {
    const text = i < lines.length - 1 && line.at(-1) === 13 ? line.slice(0, -1) : line;
    g = with_line(g, text);
    if (!g) return null;
  }
  return is_sound(g) ? g : null;
}

// ---- Choose.antt

const WORD = 2n ** 64n;
export const stir = (state: bigint, byte: number) =>
  ((((state * 6364136223846793005n) % WORD) + 1442695040888963407n) % WORD + BigInt(byte)) % WORD;
export function shuffled(n: number, state: bigint): [number[], bigint] {
  if (n === 0) return [[], state];
  const [earlier, after] = shuffled(n - 1, state);
  const next = stir(after, 0);
  const place = Number((next / 2n ** 32n) % BigInt(n));
  return [[...earlier.slice(0, place), n - 1, ...earlier.slice(place)], next];
}
export function take_first(test: (x: number) => boolean, list: number[]): [number, number[]] | null {
  if (list.length === 0) return null;
  if (test(list[0]!)) return [list[0]!, list.slice(1)];
  const it = take_first(test, list.slice(1));
  return it && [it[0], [list[0]!, ...it[1]]];
}
type May = (giver: number, receiver: number) => boolean;
export function place(
  may: May, nobody: number, fuel: number, receiver: number, left: number[], draw: number[],
): [number[], number[] | null] {
  if (fuel === 0) return [left, null];
  const it = take_first((giver) => may(giver, receiver), left);
  if (!it) return [left, null];
  const set = (d: number[]) => d.map((x, i) => (i === it[0] ? receiver : x));
  const before = draw[it[0]] ?? nobody;
  if (before === nobody) return [it[1], set(draw)];
  const swap = place(may, nobody, fuel - 1, before, it[1], draw);
  return swap[1] ? [swap[0], set(swap[1])] : place(may, nobody, fuel - 1, receiver, swap[0], draw);
}
export function choose(may: May, count: number, seed: Text): number[] | null {
  const [givers, state] = shuffled(count, seed.reduce(stir, 0n));
  const [receivers] = shuffled(count, state);
  let draw: number[] | null = Array(count).fill(count);
  for (const receiver of receivers) {
    draw = place(may, count, givers.length, receiver, givers, draw)[1];
    if (!draw) return null;
  }
  return draw;
}
export const chosen = (g: Group) => choose((a, b) => may_give(g, a, b), g.people.length, g.seed);

// ---- Words.antt

const you_drew = (giver: Text, receiver: Text) =>
  [...bytes('*<|:-) Ho ho ho, '), ...giver, ...bytes('! You are Secret Santa to '), ...receiver, ...bytes('.\n')];
const ready = (count: number) => bytes(
  `Jingle bells! The sleigh is packed, with a fair draw for ${count} on the list.\n`
  + 'Run it again with one name to open that envelope.\n');
const no_fair_draw = bytes("Not even Santa's sleigh can find a fair draw for this list.\n"
  + 'Keep fewer people apart, or invite another elf.\n');
const unreadable = bytes("Santa checked this list twice and can't read it. Each line is one of these:\n"
  + '  name NAME\n  apart NAME, NAME\n  seed ANY WORDS\n  # a note\n'
  + 'It needs a seed, and both names of each pair have to be on the list.\n');
const not_listed = bytes("Santa looked twice, and that name isn't on the list. Spell it just as the list does.\n");
const one_name = bytes('Santa opens one envelope at a time. Put quotes around a name that has spaces.\n');

// ---- Lib.antt: the claim. `Ends` says which status and output are right, and there is just one of each.

const envelope = (g: Group, name: Text, draw: number[]) =>
  g.people.flatMap((giver, i) => (i < draw.length && same(giver, name) ? you_drew(name, name_at(g, draw[i]!)) : []));

/** `exists` says whether there is any fair draw, and has to come from somewhere else than `choose`. */
export function ends(asked: Text[], g: Group | null, exists: () => boolean): { status: number; output: Text } | string {
  if (asked.length >= 2) return { status: 2, output: one_name };
  if (!g) return { status: 2, output: unreadable };
  if (asked.length === 1 && !is_listed(g, asked[0]!)) return { status: 2, output: not_listed };
  const draw = chosen(g);
  if (!draw) return exists() ? 'the spec cannot be met: `chosen` finds none, but there is one' : { status: 3, output: no_fair_draw };
  if (!fair(g, draw)) return 'the spec cannot be met: `chosen` is not fair';
  return { status: 0, output: asked.length === 0 ? ready(g.people.length) : envelope(g, asked[0]!, draw) };
}
