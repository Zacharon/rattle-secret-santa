/**
 * Plays a whole family: one run with no name, then one run for each name, as people would. It reads what was printed
 * and checks the promise on that alone, with brute force for "no fair draw exists". It uses nothing from spec.ts.
 */
import type { Program } from './run-rt.ts';

export interface Family { people: string[]; apart: [string, string][]; seed: string }
export const list = (f: Family) =>
  [...Buffer.from([`seed ${f.seed}`, ...f.people.map((p) => `name ${p}`), ...f.apart.map((p) => `apart ${p.join(', ')}`), ''].join('\n'))];

export const allowed = (f: Family, giver: string, receiver: string) =>
  giver !== receiver && !f.apart.some(([a, b]) => (a === giver && b === receiver) || (a === receiver && b === giver));

/** How many fair draws there are, by going through all of them. Sets of receivers that are taken are remembered. */
export function count_fair(f: Family): number {
  const n = f.people.length;
  let ways = new Map<number, number>([[0, 1]]);
  for (let giver = 0; giver < n; giver++) {
    const next = new Map<number, number>();
    for (const [taken, count] of ways)
      for (let r = 0; r < n; r++)
        if (!(taken & (1 << r)) && allowed(f, f.people[giver]!, f.people[r]!))
          next.set(taken | (1 << r), (next.get(taken | (1 << r)) ?? 0) + count);
    ways = next;
  }
  return n === 0 ? 1 : ways.get((1 << n) - 1) ?? 0;
}

/** Which parts of the promise the printed text breaks. Empty means none. */
export function broken(program: Program, f: Family): string[] {
  const input = list(f);
  const bad = new Set<string>();
  const ways = count_fair(f);
  const check = (status: number) => {
    if (status === 0 && ways === 0) bad.add('claims a draw where none exists');
    else if (status === 3 && ways > 0) bad.add('refuses though a draw exists');
    else if (status !== 0 && status !== 3) bad.add(`status ${status}`);
  };
  const first = program.run([], input);
  check(first.status);
  const said = Buffer.from(first.output).toString();
  const ready = `Jingle bells! The sleigh is packed, with a fair draw for ${f.people.length} on the list.\n`
    + 'Run it again with one name to open that envelope.\n';
  if (first.status === 0 && said !== ready) bad.add('unexpected summary');
  if (first.status === 3 && !said.startsWith("Not even Santa's sleigh can find a fair draw for this list.\n")) bad.add('no clear refusal');
  const pairs: [string, string][] = [];
  for (const name of new Set(f.people)) {
    const { status, output } = program.run([[...Buffer.from(name)]], input);
    check(status);
    if (status !== first.status) bad.add('two runs disagree');
    if (status !== 0) continue;
    const lines = Buffer.from(output).toString().split('\n');
    if (lines.pop() !== '') bad.add('missing final newline');
    if (lines.length !== f.people.filter((p) => p === name).length) bad.add('someone gives too often or not at all');
    const prefix = `*<|:-) Ho ho ho, ${name}! You are Secret Santa to `;
    for (const line of lines) {
      if (!line.startsWith(prefix) || !line.endsWith('.')) {
        bad.add('unexpected envelope text');
        continue;
      }
      pairs.push([name, line.slice(prefix.length, -1)]);
    }
  }
  if (first.status === 0) {
    const received = pairs.map((p) => p[1]).sort();
    const expected = [...f.people].sort();
    if (received.length !== expected.length || received.some((name, i) => name !== expected[i])) {
      bad.add('someone receives twice or not at all');
    }
    if (pairs.some(([a, b]) => a === b)) bad.add('someone draws themselves');
    if (pairs.some(([a, b]) => a !== b && !allowed(f, a, b))) bad.add('a pair that is kept apart');
  }
  return [...bad];
}
