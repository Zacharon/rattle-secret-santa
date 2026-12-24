/** Tests the source without Rattle: node check.ts small|random|big|lists|parts|spread|variants [count]. It exits with 1 if anything is unexpected. */
import { spawnSync } from 'node:child_process';
import { cpSync, mkdtempSync, readFileSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { type Family, allowed, broken, count_fair, list } from './family.ts';
import { Endless, Fault, type Program, load } from './run-rt.ts';
import * as spec from './spec.ts';

const santa = join(dirname(fileURLToPath(import.meta.url)), '..');
const from = (folder: string, most?: number) =>
  load(readFileSync(join(folder, 'draw/src/lib.rt'), 'utf8'), readFileSync(join(folder, 'filter/src/main.rt'), 'utf8'), most);
let failures = 0;
const fail = (text: string) => { if (++failures < 20) console.log('UNEXPECTED', text); };

let state = 20261224;
const random = (n: number) => {
  state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
  return Math.floor((state / 2 ** 32) * n);
};
const pick = <T>(l: readonly T[]): T => l[random(l.length)]!;

const NAMES = ['Rudolph', 'Holly', 'Mrs Claus', 'Pepper', 'Tinsel', 'Noël', 'Blitzen', 'Jingle', 'Nutmeg', 'Ivy', 'Snowball', 'Comet'];
const words = () => Array.from({ length: 1 + random(3) }, () => pick(['silver', 'candy', 'canes', 'lanes', 'aglow', 'sleigh', String(random(1000))])).join(' ');

/** Up to `most` places, now and then with one name twice, and with few to many pairs kept apart */
function family(least: number, most: number): Family {
  const people = NAMES.slice(0, least + random(most - least + 1));
  for (let i = 0; i < people.length; i++) if (random(12) === 0) people[i] = pick(people);
  const often = random(100);
  const apart: [string, string][] = [];
  for (const a of people) for (const b of people) if (random(200) < often) apart.push([a, b]);
  // One person kept apart from nearly everyone is where a draw most often fails.
  if (people.length && random(3) === 0) { const one = pick(people); for (const p of people) if (random(8)) apart.push([one, p]); }
  return { people, apart, seed: words() };
}

/** The whole program against the spec, for one command line */
function against_spec(program: Program, asked: spec.Text[], input: spec.Text, exists: () => boolean): string | null {
  const want = spec.ends(asked, spec.read(input), exists);
  if (typeof want === 'string') return want;
  const got = program.run(asked, [...input]);
  if (got.status !== want.status) return `status ${got.status} and not ${want.status}`;
  if (!spec.same(got.output, want.output)) return `other output, with status ${got.status}`;
  return got.calls.join() === 'read,write' ? null : `calls: ${got.calls}`;
}

function one_family(program: Program, f: Family, tally: Record<string, number>) {
  const ways = count_fair(f);
  tally[ways ? 'a fair draw exists' : 'none exists']!++;
  const bad = broken(program, f);
  if (bad.length) fail(`${bad} on ${JSON.stringify(f)}`);
  const input = list(f);
  for (const asked of [[], ...(f.people.length ? [[spec.bytes(pick(f.people))]] : [])]) {
    const differs = against_spec(program, asked, input, () => ways > 0);
    if (differs) fail(`${differs} on ${JSON.stringify(f)}`);
  }
}

/** Every way to keep pairs apart, for each size up to `most` */
function small(program: Program, most: number) {
  for (let n = 0; n <= most; n++) {
    const people = NAMES.slice(0, n);
    const pairs = people.flatMap((a, i) => people.slice(i + 1).map((b): [string, string] => [a, b]));
    const tally = { 'a fair draw exists': 0, 'none exists': 0 };
    for (let set = 0; set < 2 ** pairs.length; set++)
      one_family(program, { people, apart: pairs.filter((_, i) => set & (1 << i)), seed: words() }, tally);
    console.log(`${n} people, every set of pairs:`, tally);
  }
}

/** Big groups whose answer is known without a search. A search that only backtracks would never finish the second. */
function big(folder: string) {
  const program = from(folder, 1_000_000_000);
  for (const n of [20, 40, 70]) {
    const people = Array.from({ length: n }, (_, i) => `Elf ${i}`);
    const couples = people.filter((_, i) => i % 2 === 0).map((p, i): [string, string] => [p, people[2 * i + 1]!]);
    // Half of them and one more are all kept apart from each other, so each needs one of the others. That is one too few.
    const crowd = people.slice(0, n / 2 + 1);
    const crowded = crowd.flatMap((a, i) => crowd.slice(i + 1).map((b): [string, string] => [a, b]));
    for (const [what, apart, status] of [['couples', couples, 0], ['one too few', crowded, 3], ['just enough', crowded.filter(([, b]) => b !== crowd.at(-1)), 0]] as const) {
      const began = Date.now();
      const got = program.run([], list({ people, apart: [...apart], seed: 'silver lanes' })).status;
      if (got !== status) fail(`${n} people, ${what}: status ${got}`);
      console.log(`${n} people, ${what}, ${apart.length} pairs apart: status ${got}, ${Date.now() - began} ms here`);
    }
  }
}

/** `Fair` of the spec against the plain meaning, on every list of n positions. This is every draw, fair or not. */
function every_draw(rounds: number) {
  let draws = 0, fair = 0;
  for (let i = 0; i < rounds; i++) {
    const f = family(0, 5), n = f.people.length, group = spec.read(list(f))!;
    let found = 0;
    for (let code = 0; code < n ** n; code++) {
      const draw = Array.from({ length: n }, (_, at) => Math.floor(code / n ** at) % n);
      const plain = new Set(draw).size === n && draw.every((r, g) => allowed(f, f.people[g]!, f.people[r]!));
      if (spec.fair(group, draw) !== plain) fail(`Fair on ${draw} of ${JSON.stringify(f)}`);
      draws++; if (plain) found++;
    }
    if (found !== count_fair(f)) fail(`count_fair gives ${count_fair(f)} and not ${found}`);
    fair += found;
  }
  console.log(`every draw of ${rounds} random groups: ${draws} compared with Fair, ${fair} of them fair`);
}

/** Made-up files, most of them damaged, and made-up names */
function lists(program: Program, rounds: number) {
  const example = readFileSync(join(santa, 'examples/north-pole.txt'), 'utf8');
  for (const asked of [[], [spec.bytes('Rudolph')], [spec.bytes('Mrs Claus')]]) {
    const expected = program.run(asked, spec.bytes(example));
    for (const text of [example.replaceAll('\n', '\r\n'), example.trimEnd().replaceAll('\n', '\r\n')]) {
      const actual = program.run(asked, spec.bytes(text));
      if (expected.status !== 0 || actual.status !== 0 || !spec.same(actual.output, expected.output)) {
        fail('CRLF or missing final newline changes the North Pole draw');
      }
      const differs = against_spec(program, asked, spec.bytes(text), () => true);
      if (differs) fail(`CRLF list: ${differs}`);
    }
  }
  for (const text of ['seed x\r', 'seed x\nname Holly\rIvy\nname Pepper\n']) {
    const input = spec.bytes(text);
    if (spec.read(input) !== null || program.run([], input).status !== 2) fail('accepted a bare CR in a directive');
  }
  const punctuation = { people: ['Holly', 'Ivy! You are Secret Santa to Spruce', 'Pepper|Tinsel'], apart: [], seed: 'snow' };
  const bad = broken(program, punctuation);
  if (bad.length) fail(`name with punctuation: ${bad.join(', ')}`);
  const tally: Record<string, number> = {};
  for (let i = 0; i < rounds; i++) {
    const f = family(0, 5);
    let text = Buffer.from(list(f)).toString('latin1');
    for (let n = random(4); n > 0; n--) {
      const at = random(text.length + 1);
      text = pick([
        () => text.slice(0, at) + pick(['\n', ' ', ',', '#', '\r', '\t', '\x7f', '\0', ', ', '\n\n', 'name ', '\nname \n', '\napart Holly, Holly\n', '\nseed \n', '\n# a note, \x01\n']) + text.slice(at),
        () => text.slice(0, at) + text.slice(at + 1 + random(3)),
        () => text.slice(0, at),
        () => text.replace(/^seed .*\n/, ''),
        () => text.split('\n').sort(() => random(3) - 1).join('\n'),
      ])();
    }
    const input = [...Buffer.from(text, 'latin1')];
    const group = spec.read(input);
    const asked = Array.from({ length: pick([0, 1, 1, 1, 2, 3]) }, () => spec.bytes(random(4) ? pick([...f.people, 'Holly']) : pick(['', 'holly', 'Holly ', 'Grinch'])));
    const exists = () => count_fair({
      people: group!.people.map((p) => Buffer.from(p).toString('latin1')), seed: '',
      apart: group!.apart.map((p) => p.map((q) => Buffer.from(q).toString('latin1')) as [string, string]),
    }) > 0;
    const differs = against_spec(program, asked, input, exists);
    if (differs) fail(`${differs} on ${JSON.stringify(text)} for ${asked.map((a) => Buffer.from(a))}`);
    const what = asked.length > 1 ? 'two names or more' : !group ? "can't be read" : asked.length && !spec.is_listed(group, asked[0]!) ? 'name not listed' : exists() ? 'drawn' : 'no fair draw';
    tally[what] = (tally[what] ?? 0) + 1;
  }
  console.log(`made-up files: ${rounds}`, tally);
  // A read or a write that fails: status 1, and nothing written that a right answer doesn't start with.
  let failed = 0;
  for (let i = 0; i < 2000; i++) {
    const f = family(0, 5), input = list(f);
    const asked = random(2) ? [] : [spec.bytes('Holly')];
    const right = program.run(asked, input).output;
    const read = program.run(asked, input, { failRead: true }), write = program.run(asked, input, { failWrite: true });
    if (read.status !== 1 || read.output.length) fail('a failed read');
    if (write.status !== 1 || !write.output.every((b, at) => b === right[at])) fail('a failed write');
    failed += 2;
  }
  console.log(`runs with a failed read or write: ${failed}`);
}

/** Each inner function against its own clause, and the two laws of `place` that the proofs rest on */
function parts(program: Program, rounds: number) {
  const { draw: rt } = program;
  let found = 0, stuck = 0;
  for (let i = 0; i < rounds; i++) {
    program.reset();
    const f = family(1, 8), group = spec.read(list(f))!, n = group.people.length;
    const may = (a: number, b: number) => spec.may_give(group, a, b);
    const [a, b] = [random(n), random(n)];
    if (rt.may_give!(group, a, b) !== may(a, b)) fail('may_give');
    const from_state = BigInt(state) * 4294967311n % 2n ** 64n;
    const both = [rt.shuffled!(n, from_state), spec.shuffled(n, from_state)];
    if (both[0][1] !== both[1]![1] || !spec.same(both[0][0], both[1]![0])) fail('shuffled');
    if (!spec.perm(both[0][0], spec.positions(n))) fail('shuffled is no permutation');
    // Any draw at all with entries up to n, and any part of the givers, in any order
    const before = Array.from({ length: n }, () => random(n + 1));
    const asked: number[] = both[0][0].slice(random(n));
    const left = [...asked], draw = [...before];
    const it = rt.place!(group, a, left, draw) as boolean;
    const twin = spec.place(may, n, asked.length, a, asked, before);
    if (!spec.same(left, twin[0]) || it !== (twin[1] !== null) || !spec.same(draw, twin[1] ?? before)) fail('place and its twin');
    if (it) {
      found++;
      // Law 1: one `nobody` was traded for the receiver, and nothing else came or went.
      if (!spec.perm([n, ...draw], [a, ...before])) fail(`law 1 on ${before} for ${a}`);
      if (draw.some((r, g) => r !== before[g] && !may(g, r))) fail('place put someone where they may not be');
    } else {
      stuck++;
      // Law 2: each giver who was asked holds someone, and nobody still left could give to any of those, or to `a`.
      const gone = asked.filter((g) => !left.includes(g));
      if (gone.some((g) => before[g] === n)) fail('law 2: an empty place was passed over');
      if ([a, ...gone.map((g) => before[g]!)].some((r) => left.some((g) => may(g, r)))) fail('law 2: a giver was passed over');
    }
  }
  console.log(`inner functions: ${rounds} random states. place found one ${found} times, and was stuck ${stuck} times`);
}

/** How often each fair draw comes up over many seeds. No claim rests on this. */
function spread(program: Program, seeds: number) {
  const couples: [string, string][] = [['Rudolph', 'Holly'], ['Mrs Claus', 'Pepper']];
  for (const [what, f] of [
    ['4 people', { people: NAMES.slice(0, 4), apart: [], seed: '' }],
    ['5 people', { people: NAMES.slice(0, 5), apart: [], seed: '' }],
    ['5 people, 1 couple', { people: NAMES.slice(0, 5), apart: couples.slice(0, 1), seed: '' }],
    ['6 people, 2 couples', { people: NAMES.slice(0, 6), apart: couples, seed: '' }],
  ] as [string, Family][]) {
    const seen = new Map<string, number>();
    for (let i = 0; i < seeds; i++) {
      program.reset();
      const draw = program.draw.choose!(spec.read(list({ ...f, seed: `silver lanes ${i}` }))).some as number[];
      seen.set(draw.join(), (seen.get(draw.join()) ?? 0) + 1);
    }
    const ways = count_fair(f), even = seeds / ways, counts = [...seen.values()];
    console.log(`${what}: ${seen.size} of ${ways} fair draws came up in ${seeds} seeds. An even share is ${even.toFixed(0)}, `
      + `the rarest came up ${seen.size < ways ? 0 : Math.min(...counts)} times and the commonest ${Math.max(...counts)}`);
  }
}

/** What shows a patched copy wrong. The families come first, since they use nothing from the spec. */
function why(program: Program): { by: string; parts: string[]; on: string } | null {
  const seen = new Map<string, string>();
  for (let i = 0; i < 1500; i++) {
    const f = family(0, i < 400 ? 4 : 7);
    let bad: string[];
    try { bad = broken(program, f); } catch (e) {
      if (!(e instanceof Endless || e instanceof Fault)) throw e;
      bad = [e instanceof Endless ? 'never ends' : `fault: ${e.message}`];
    }
    for (const b of bad) if (!seen.has(b)) seen.set(b, `${f.people.join(', ')}${f.apart.length ? ` / apart ${[...new Set(f.apart.map((p) => p.join('+')))].join(' ')}` : ''}`);
    if (bad.includes('never ends') && i > 50) break;
  }
  if (seen.size) return { by: 'families', parts: [...seen.keys()], on: [...seen.values()][0]! };
  for (const [text, asked] of EDGES) {
    const input = spec.bytes(text), group = spec.read(input);
    const differs = against_spec(program, asked.map(spec.bytes), input, () => true) ;
    if (differs && group !== undefined) return { by: 'files', parts: [differs], on: `${JSON.stringify(text)} for [${asked}]` };
  }
  const input = list({ people: ['Holly', 'Ivy'], apart: [], seed: 'x' });
  if (program.run([], input, { failRead: true }).status !== 1) return { by: 'failures', parts: ['a failed read'], on: '' };
  if (program.run([], input, { failWrite: true }).status !== 1) return { by: 'failures', parts: ['a failed write'], on: '' };
  return null;
}
const EDGES: [string, string[]][] = [
  ['seed x\nname Holly\nname Ivy\napart Holly, Ivi\n', []],
  ['name Holly\nname Ivy\n', []],
  ['seed x\nname Holly\nname Holly \n', []],
  ['seed x\nname Holly\nname Ivy\nnmae Comet\n', []],
  ['seed x\nname Holly\nname Ivy\n', ['Grinch']],
  ['seed x\nname Holly\nname Ivy\n', ['Holly', 'Ivy']],
];

function variants() {
  const patches = readdirSync(join(santa, 'variants')).filter((n) => n.endsWith('.patch')).sort();
  for (const patch of patches) {
    const copy = mkdtempSync(join(tmpdir(), 'santa-'));
    try {
      for (const part of ['draw', 'filter']) cpSync(join(santa, part), join(copy, 'santa', part), { recursive: true });
      const done = spawnSync('git', ['apply', join(santa, 'variants', patch)], { cwd: copy, encoding: 'utf8' });
      if (done.status !== 0) { fail(`${patch} doesn't apply: ${done.stderr}`); continue; }
      const it = why(from(join(copy, 'santa'), 20_000));
      if (!it) fail(`nothing shows that ${patch} is wrong`);
      else console.log(`${patch}\n    ${it.by}: ${it.parts.join('; ')}\n    first on: ${it.on}`);
    } finally { rmSync(copy, { recursive: true }); }
  }
  console.log(`patches: ${patches.length}`);
}

const [what = 'small', count] = process.argv.slice(2);
const program = from(santa);
const started = Date.now();
if (what === 'small') { small(program, Number(count ?? 6)); every_draw(300); }
else if (what === 'random') {
  const tally = { 'a fair draw exists': 0, 'none exists': 0 };
  for (let i = 0; i < Number(count ?? 20000); i++) one_family(program, family(0, i % 4 ? 7 : 12), tally);
  console.log('random groups of up to 12:', tally);
} else if (what === 'big') big(santa);
else if (what === 'lists') lists(program, Number(count ?? 50000));
else if (what === 'parts') parts(program, Number(count ?? 100000));
else if (what === 'spread') spread(program, Number(count ?? 20000));
else if (what === 'variants') variants();
else throw new Error(`what is ${what}?`);
console.log(`${failures ? `${failures} unexpected` : 'nothing unexpected'}, ${((Date.now() - started) / 1000).toFixed(0)} s`);
process.exit(failures ? 1 : 0);
