/**
 * Writes an AnTT file that asks AnTT itself to evaluate the spec on lists, and to compare that with the .rt text's answers.
 * node cases.ts OUT.antt [OUT.json]. The second is for the compiled trial. Unlike model/spec.ts, this uses the spec as it stands.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { load } from '../model/run-rt.ts';

const santa = join(dirname(fileURLToPath(import.meta.url)), '..');
const program = load(readFileSync(join(santa, 'draw/src/lib.rt'), 'utf8'), readFileSync(join(santa, 'filter/src/main.rt'), 'utf8'));
let state = 77;
const random = (n: number) => { state = (Math.imul(state, 1664525) + 1013904223) >>> 0; return Math.floor((state / 2 ** 32) * n); };
const NAMES = ['Rudolph', 'Holly', 'Mrs Claus', 'Pepper', 'Tinsel', 'Noël', 'Ivy'];

const files = ['north-pole.txt', 'snowed-in.txt'].map((f) => [...readFileSync(join(santa, 'examples', f))]);
for (let i = 0; i < 60; i++) {
  const people = NAMES.slice(0, random(8)).map((p) => (random(9) ? p : 'Holly'));
  const lines = [`seed s${random(999)}`, ...people.map((p) => `name ${p}`)];
  for (const a of people) for (const b of people) if (random(100) < 16) lines.push(`apart ${a}, ${b}`);
  let text = lines.join(random(6) ? '\n' : '\r\n') + (random(3) ? '\n' : '');
  if (random(5) === 0) {
    const at = random(text.length);
    text = text.slice(0, at) + ['', ',', ' ', '\n', '\r', '#'][random(6)] + text.slice(at + random(2));
  }
  files.push([...Buffer.from(text)]);
}

const show = (l: number[]) => (l.length ? `[ ${l.join(', ')} ]` : '[]');
const HOLLY = [...Buffer.from('Holly')];
let out = `from Prim.Native.Nat use ℕ
from Rattle.draw.specs use chosen, envelope, read
from RattleLanguage.Options use bind
from std.List use List, [], ◌∷◌
from std.Option use Option, none, some
from std.Path use refl, ◌≡◌

-- none if the list can't be read. Else the draw, if there is one, and what Holly is told.
abbrev seen : List ℕ → Option (Option (List ℕ) × List ℕ)
seen input = bind (read input) λ group. some (chosen group,
  elim (chosen group) [ | none ↦ [] | some draw ↦ envelope group ${show(HOLLY)} group.people draw ])
`;
const json: unknown[] = [];
const tally = { unreadable: 0, 'no fair draw': 0, drawn: 0 };
files.forEach((input, i) => {
  let want = 'none';
  if (program.run([], [...input]).status === 2) tally.unreadable++;
  else {
    program.reset();
    const it = program.draw.choose!(program.draw.read!([...input]).some);
    const said = program.run([HOLLY], [...input]);
    want = `some (${it ? `some ${show(it.some)}` : 'none'}, ${show(said.status === 0 ? said.output : [])})`;
    tally[it ? 'drawn' : 'no fair draw']++;
  }
  // The trial takes the plain ASCII ones, to keep its strings simple.
  const all = program.run([], [...input]), holly = program.run([HOLLY], [...input]);
  if (input.every((b) => b === 10 || (b >= 32 && b < 127)))
    json.push({ list: Buffer.from(input).toString(), all: [all.status, Buffer.from(all.output).toString()], holly: [holly.status, Buffer.from(holly.output).toString()] });
  out += `\ncase${i} : seen ${show(input)} ≡ ${want}\nunfolding native.List.replicate\ncase${i} = refl\n`;
});
writeFileSync(process.argv[2]!, out);
if (process.argv[3]) writeFileSync(process.argv[3], JSON.stringify(json));
console.log(files.length, 'lists:', tally);
