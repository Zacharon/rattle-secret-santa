/** Plays the program on a list: node run.ts LIST [NAME]. It runs the text of the .rt files, and it is not the program. */
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { load } from './run-rt.ts';

const santa = join(dirname(fileURLToPath(import.meta.url)), '..');
const [file, ...names] = process.argv.slice(2);
const program = load(readFileSync(join(santa, 'draw/src/lib.rt'), 'utf8'), readFileSync(join(santa, 'filter/src/main.rt'), 'utf8'));
const { status, output } = program.run(names.map((n) => [...Buffer.from(n)]), [...readFileSync(file!)]);
process.stdout.write(Buffer.from(output));
process.exitCode = status;
