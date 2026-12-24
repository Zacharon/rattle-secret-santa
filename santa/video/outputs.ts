/** Writes outputs.json: what the code prints for the video's commands. It runs the text of the .rt files, as model/run.ts does. */
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { load } from '../model/run-rt.ts';

const here = dirname(fileURLToPath(import.meta.url)), santa = join(here, '..');
const program = load(readFileSync(join(santa, 'draw/src/lib.rt'), 'utf8'), readFileSync(join(santa, 'filter/src/main.rt'), 'utf8'));
const example = (file: string) => readFileSync(join(santa, 'examples', file));
const run = (file: string, ...names: string[]) =>
  Buffer.from(program.run(names.map((n) => [...Buffer.from(n)]), [...example(file)]).output).toString();
const match = (said: string) => /Santa to (.*)\.$/.exec(said.trim())![1]!;

const list = example('north-pole.txt').toString();
const first = run('north-pole.txt', 'Rudolph'), then = match(first), second = run('north-pole.txt', then);
writeFileSync(join(here, 'outputs.json'), `${JSON.stringify({
  list, names: [...list.matchAll(/^name (.*)$/gm)].map((m) => m[1]),
  check: run('north-pole.txt'), refusal: run('snowed-in.txt'),
  opened: [['Rudolph', then, first], [then, match(second), second]],
  // Not printed by the program. santa/README.md has these numbers.
  facts: [
    ['33,868', 'small groups checked against brute force', 'red'],
    ['19', 'planted bugs, all refused by the prover', 'green'],
    ['0', 'steps of the proof left open', 'gold'],
  ],
  state: 'Rattle has proved that it meets its spec. Checked with a community build of the compiler.',
}, null, 1)}\n`);
