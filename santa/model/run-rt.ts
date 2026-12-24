/**
 * Runs the text of the two .rt files, by translating the small part of the language that they use into JavaScript.
 * So a test runs the code that will be compiled, and not a copy of it. It is NOT Rattle: it skips every contract,
 * ghost item, type and borrow, and it can't tell whether the files compile. It stops at what a proof has to rule out:
 * an index or a range out of bounds, a subtraction below 0, a division by 0, and a run that doesn't seem to end.
 */
export class Fault extends Error {}
/** Too many steps. For these small inputs that means a loop or a recursion with no end. */
export class Endless extends Error {}

type Kind = 'name' | 'number' | 'text' | 'life' | 'sign' | 'end';
interface Token { kind: Kind; text: string; value?: unknown }

const TOKEN = new RegExp([
  '\\s+|//[^\\n]*',
  '(?<bytes>b"(?:\\\\.|[^"\\\\])*")', "(?<byte>b'(?:\\\\.|[^'\\\\])')", '(?<text>"(?:\\\\.|[^"\\\\])*")',
  "(?<life>'[a-z_]+\\b(?!'))", '(?<number>\\d[\\d_]*)(?<suffix>u8|u32|u64|usize)?', '(?<name>[A-Za-z_]\\w*)',
  '(?<sign>::|->|=>|==|!=|<=|>=|>>|&&|\\|\\||\\+=|-=|\\.\\.|[-+*/%=<>!&|(){}\\[\\],;:.?#])', '(?<other>[^])',
].join('|'), 'gu');

const escapes = new Map([['n', '\n'], ['r', '\r'], ['t', '\t'], ['0', '\0'], ['\\', '\\'], ['"', '"'], ["'", "'"]]);
const unescape = (t: string) => t.replace(/\\(.)/g, (_, c: string) => {
  const value = escapes.get(c);
  if (value === undefined) throw new Error(`unsupported escape: \\${c}`);
  return value;
});

function lex(source: string): Token[] {
  const out: Token[] = [];
  for (const m of source.matchAll(TOKEN)) {
    const g = m.groups!;
    if (g.bytes) out.push({ kind: 'text', text: g.bytes, value: [...Buffer.from(unescape(g.bytes.slice(2, -1)))] });
    else if (g.byte) out.push({ kind: 'number', text: g.byte, value: unescape(g.byte.slice(2, -1)).charCodeAt(0) });
    else if (g.text) out.push({ kind: 'text', text: g.text, value: [...Buffer.from(unescape(g.text.slice(1, -1)))] });
    else if (g.life) out.push({ kind: 'life', text: g.life });
    else if (g.number) {
      const digits = g.number.replaceAll('_', '');
      const wide = g.suffix === 'u64' || BigInt(digits) >= 2n ** 53n;
      out.push({ kind: 'number', text: g.number, value: wide ? BigInt(digits) : Number(digits) });
    } // JavaScript keeps this one name for itself.
    else if (g.name) out.push({ kind: 'name', text: g.name === 'arguments' ? 'arguments_' : g.name });
    else if (g.sign) out.push({ kind: 'sign', text: g.sign });
    // Any other sign is only in a contract, which is skipped.
    else if (g.other) out.push({ kind: 'sign', text: g.other });
  }
  out.push({ kind: 'end', text: '<end>' });
  return out;
}

const js = (v: unknown): string =>
  typeof v === 'bigint' ? `${v}n` : Array.isArray(v) ? `[${v}]` : String(v);

class Translator {
  at = 0;
  names: string[] = [];
  temporary = 0;
  tokens: Token[];
  constructor(source: string) { this.tokens = lex(source); }

  get now() { return this.tokens[this.at]!; }
  is(text: string) { return this.now.text === text && this.now.kind !== 'text'; }
  take(text: string) { if (!this.is(text)) return false; this.at++; return true; }
  need(text: string) {
    if (!this.take(text))
      throw new Error(`expected ${text}, found ${this.tokens.slice(this.at, this.at + 8).map((t) => t.text).join(' ')}`);
  }
  name() { const t = this.now; if (t.kind !== 'name') throw new Error(`expected a name, found ${t.text}`); this.at++; return t.text; }

  /** Skips one bracketed group */
  group() {
    const close = { '(': ')', '[': ']', '{': '}' }[this.now.text];
    if (!close) throw new Error(`no bracket at ${this.now.text}`);
    this.at++;
    while (!this.is(close)) {
      if (this.now.kind === 'end') throw new Error('unclosed');
      if (['(', '[', '{'].some((b) => this.is(b))) this.group(); else this.at++;
    }
    this.at++;
  }
  /** Skips a type, up to one of these */
  type(...stops: string[]) {
    let depth = 0;
    while (depth > 0 || !stops.some((s) => this.is(s))) {
      if (this.is('<')) depth++;
      else if (this.is('>')) depth--;
      else if (this.is('>>')) depth -= 2;
      if (this.is('(') || this.is('[')) this.group(); else this.at++;
    }
  }

  file(): string {
    let out = '';
    while (this.now.kind !== 'end') {
      if (this.take('#')) { this.take('!'); this.group(); continue; }
      if (this.take('ghost')) { this.group(); this.need(';'); continue; }
      if (this.take('use')) { while (!this.take(';')) this.at++; continue; }
      if (this.take('impl') || this.take('struct')) { while (!this.is('{')) this.at++; this.group(); continue; }
      if (this.take('pub')) continue;
      if (this.take('const')) {
        const name = this.name();
        this.need(':'); this.type('=');
        this.need('='); out += `const ${name} = ${this.expression()};\n`;
        this.need(';'); continue;
      }
      this.need('fn'); out += this.fn();
    }
    return out;
  }

  fn(): string {
    const name = this.name();
    this.names.push(name);
    if (this.is('<')) { let depth = 0; do { if (this.is('<')) depth++; if (this.is('>')) depth--; this.at++; } while (depth); }
    this.need('(');
    const parameters: string[] = [];
    while (!this.take(')')) {
      this.take('mut');
      parameters.push(this.name());
      this.need(':'); this.type(',', ')'); this.take(',');
    }
    if (this.take('->')) this.type('{', 'requires', 'ensures', 'always');
    while (['requires', 'ensures', 'always'].some((c) => this.is(c))) { while (!this.is('{')) this.at++; this.group(); }
    return `function ${name}(${parameters}) { $.tick();\n${this.block(true)}}\n`;
  }

  /** The statements between two braces. In a function's last place, the last expression is what it returns. */
  block(last: boolean): string {
    this.need('{');
    let out = '';
    while (!this.take('}')) out += this.statement(last);
    return out;
  }

  pattern(): string {
    if (this.take('(')) {
      const parts: string[] = [];
      while (!this.take(')')) { parts.push(this.pattern()); this.take(','); }
      return `[${parts}]`;
    }
    this.take('&'); this.take('mut');
    const name = this.name();
    return name === '_' ? `$_${this.temporary++}` : name;
  }

  statement(last: boolean): string {
    if (this.take('let')) {
      if (this.take('Some')) {
        this.need('('); const pattern = this.pattern(); this.need(')'); this.need('=');
        const held = `$t${this.temporary++}`;
        const value = this.expression();
        this.need('else');
        const otherwise = this.block(false); this.need(';');
        return `const ${held} = ${value};\nif (${held} === null) {\n${otherwise}}\n${this.declare(pattern, `${held}.some`)}`;
      }
      const pattern = this.pattern(); this.need('=');
      const value = this.expression(); this.need(';');
      return this.declare(pattern, value);
    }
    if (this.now.kind === 'life') { this.at++; this.need(':'); return this.statement(last); }
    if (this.take('while')) { const test = this.expression(false); return `while (${test}) { $.tick();\n${this.block(false)}}\n`; }
    if (this.take('loop')) return `while (true) { $.tick();\n${this.block(false)}}\n`;
    if (this.take('for')) {
      const pattern = this.pattern(); this.need('in');
      const from = this.expression(false);
      const over = this.take('..') ? `$.range(${from}, ${this.expression(false)})` : from;
      return `for (const ${pattern} of ${over}) { $.tick();\n${this.block(false)}}\n`;
    }
    if (this.is('if')) return this.if(last);
    if (this.take('break')) { this.need(';'); return 'break;\n'; }
    if (this.take('continue')) { this.need(';'); return 'continue;\n'; }
    if (this.take('return')) {
      const value = this.is(';') ? '' : this.expression();
      if (!this.is('}')) this.need(';');
      return `return ${value};\n`;
    }
    const value = this.expression();
    if (this.take('=')) {
      const right = this.expression(); this.need(';');
      const place = /^\$\.at\((.*)\)$/s.exec(value);
      return place ? `$.set(${place[1]}, ${right});\n` : `${value} = ${right};\n`;
    }
    if (this.take('+=')) { const right = this.expression(); this.need(';'); return `${value} = $.add(${value}, ${right});\n`; }
    if (this.is('}')) { if (!last) throw new Error('a value in a block that gives none'); return `return ${value};\n`; }
    this.need(';');
    return `${value};\n`;
  }

  /** `var`, since a second `let` of one name may hide the first */
  declare(pattern: string, value: string) { return `var ${pattern} = ${value};\n`; }

  if(last: boolean): string {
    this.need('if');
    let test: string, before = '';
    if (this.take('let')) {
      this.need('Some'); this.need('('); const pattern = this.pattern(); this.need(')'); this.need('=');
      const held = `$t${this.temporary++}`;
      before = `const ${held} = ${this.expression(false)};\n`;
      test = `${held} !== null`;
      return `${before}if (${test}) {\n${this.declare(pattern, `${held}.some`)}${this.block(last)}}\n`;
    }
    test = this.expression(false);
    let out = `if (${test}) {\n${this.block(last)}}\n`;
    if (this.take('else')) out += this.is('if') ? `else ${this.if(last)}` : `else {\n${this.block(last)}}\n`;
    return out;
  }

  expression(structs = true, level = 0): string {
    const LEVELS = [['||'], ['&&'], ['==', '!=', '<', '>', '<=', '>='], ['>>'], ['+', '-'], ['*', '/', '%']];
    if (level === LEVELS.length) return this.cast(structs);
    let left = this.expression(structs, level + 1);
    for (;;) {
      const sign = LEVELS[level]!.find((s) => this.is(s));
      if (!sign) return left;
      this.at++;
      const right = this.expression(structs, level + 1);
      if (sign === '||' || sign === '&&') left = `(${left} ${sign} ${right})`;
      else if (sign === '==') left = `$.same(${left}, ${right})`;
      else if (sign === '!=') left = `!$.same(${left}, ${right})`;
      else if (['<', '>', '<=', '>='].includes(sign)) left = `(${left} ${sign} ${right})`;
      else left = `$.${{ '>>': 'shift', '+': 'add', '-': 'subtract', '*': 'multiply', '/': 'divide', '%': 'rest' }[sign]}(${left}, ${right})`;
    }
  }
  cast(structs: boolean): string {
    let value = this.unary(structs);
    while (this.take('as')) value = `$.cast(${value}, '${this.name()}')`;
    return value;
  }
  unary(structs: boolean): string {
    if (this.take('!')) return `!${this.unary(structs)}`;
    if (this.take('&')) { this.take('mut'); return this.unary(structs); }
    if (this.take('*')) return this.unary(structs);
    return this.postfix(structs);
  }
  arguments(): string {
    const parts: string[] = [];
    while (!this.take(')')) { parts.push(this.expression()); this.take(','); }
    return parts.join(', ');
  }
  postfix(structs: boolean): string {
    let value = this.primary(structs);
    for (;;) {
      if (this.take('(')) value = `${value}(${this.arguments()})`;
      else if (this.take('[')) {
        if (this.take('..')) { value = `$.slice(${value}, 0, ${this.expression()})`; this.need(']'); continue; }
        const from = this.expression();
        if (this.take('..')) value = this.is(']') ? `$.slice(${value}, ${from})` : `$.slice(${value}, ${from}, ${this.expression()})`;
        else value = `$.at(${value}, ${from})`;
        this.need(']');
      } else if (this.is('.') && this.now.kind === 'sign') {
        this.at++;
        if (this.now.kind === 'number') { value = `${value}[${this.now.value}]`; this.at++; continue; }
        const field = this.name();
        if (this.take('(')) { const given = this.arguments(); value = `$.call('${field}', ${value}${given && ', '}${given})`; }
        else value = `${value}.${field}`;
      } else return value;
    }
  }
  primary(structs: boolean): string {
    const t = this.now;
    if (t.kind === 'number' || t.kind === 'text') { this.at++; return js(t.value); }
    if (this.take('(')) {
      const parts = [this.expression()];
      let tuple = false;
      while (this.take(',')) { tuple = true; if (!this.is(')')) parts.push(this.expression()); }
      this.need(')');
      return tuple ? `[${parts}]` : `(${parts[0]})`;
    }
    const path = [this.name()];
    while (this.take('::')) path.push(this.name());
    const whole = path.join('::');
    if (whole === 'None') return 'null';
    if (whole === 'Some') { this.need('('); const v = this.arguments(); return `{ some: ${v} }`; }
    if (whole === 'Vec::new') { this.need('('); this.need(')'); return '[]'; }
    if (structs && path.length === 1 && /^[A-Z][a-z]/.test(whole) && this.take('{')) {
      const fields: string[] = [];
      while (!this.take('}')) { const f = this.name(); fields.push(this.take(':') ? `${f}: ${this.expression()}` : f); this.take(','); }
      return `{ ${fields.join(', ')} }`;
    }
    return path.length === 1 ? whole : path.join('.');
  }
}

const M = 2n ** 64n;
function runtime(most: number) {
  let steps = 0;
  const ok = (list: unknown[], i: number) => {
    if (!Array.isArray(list) || typeof i !== 'number' || i >= list.length) throw new Fault(`index ${i} of ${list?.length}`);
  };
  return {
    reset() { steps = 0; },
    tick() { if (++steps > most) throw new Endless(`more than ${most} steps`); },
    at(list: unknown[], i: number) { ok(list, i); return list[i]; },
    set(list: unknown[], i: number, v: unknown) { ok(list, i); list[i] = v; },
    slice(list: unknown[], from: number, to = list.length) {
      if (from > to || to > list.length) throw new Fault(`range ${from}..${to} of ${list.length}`);
      return list.slice(from, to);
    },
    *range(from: number, to: number) { for (let i = from; i < to; i++) yield i; },
    same(a: unknown, b: unknown): boolean {
      return Array.isArray(a) && Array.isArray(b) ? a.length === b.length && a.every((x, i) => x === b[i]) : a === b;
    },
    add(a: any, b: any) { return a + b; },
    subtract(a: any, b: any) { if (a < b) throw new Fault('below 0'); return a - b; },
    multiply(a: any, b: any) { return a * b; },
    divide(a: number, b: number) { if (!b) throw new Fault('division by 0'); return Math.floor(a / b); },
    rest(a: number, b: number) { if (!b) throw new Fault('division by 0'); return a % b; },
    shift(a: bigint, by: number) { return a >> BigInt(by); },
    cast(v: number | bigint, to: string) { return to === 'u64' ? BigInt(v) : Number(v); },
    call(name: string, self: any, ...given: any[]): unknown {
      switch (name) {
        case 'len': return self.length;
        case 'push': self.push(given[0]); return;
        case 'extend_from_slice': self.push(...given[0]); return;
        case 'insert': if (given[0] > self.length) throw new Fault('insert out of bounds'); self.splice(given[0], 0, given[1]); return;
        case 'remove': ok(self, given[0]); return self.splice(given[0], 1)[0];
        case 'starts_with': return given[0].every((b: number, i: number) => self[i] === b);
        case 'wrapping_mul': return (self * BigInt(given[0])) % M;
        case 'wrapping_add': return (self + BigInt(given[0])) % M;
        case 'to_string': return [...Buffer.from(String(self))];
        case 'as_bytes': return self;
        // `env::args()` is the list of what is left.
        case 'next_bytes': return self.length ? { some: self.shift() } : null;
        default: throw new Error(`${name} isn't known here`);
      }
    },
  };
}

export interface Outcome { status: number; output: number[]; calls: string[] }
export interface World { failRead?: boolean; failWrite?: boolean }
export interface Program {
  draw: Record<string, (...given: any[]) => any>;
  reset(): void;
  /** `given` is what the command line has after the program's own name. */
  run(given: number[][], input: number[], world?: World): Outcome;
}

/** Both files as one program. `most` is how many steps a run may take. */
export function load(library: string, main: string, most = 200_000): Program {
  const $ = runtime(most);
  const translated = (source: string) => { const t = new Translator(source); return { code: t.file(), names: t.names }; };
  const inner = translated(library);
  const draw = new Function('$', `'use strict';\n${inner.code}\nreturn { ${inner.names}, DRAWN, COAL, NO_FAIR_DRAW };`)($);
  const outer = translated(main);
  const build = new Function('$', 'draw', 'cli', 'env', `'use strict';\n${outer.code}\nreturn main;`);
  return {
    draw,
    reset: () => $.reset(),
    run(given, input, world = {}) {
      $.reset();
      const calls: string[] = [];
      const output: number[] = [];
      const cli = {
        CALL_FAILED: 1,
        read_input: () => { calls.push('read'); return world.failRead ? null : { some: input }; },
        write_output: (bytes: number[]) => {
          calls.push('write');
          // A failed write may have taken some of the bytes.
          output.push(...(world.failWrite ? bytes.slice(0, 3) : bytes));
          return world.failWrite ? 1 : 0;
        },
      };
      const status = build($, draw, cli, { args: () => [[47], ...given.map((g) => [...g])] })();
      return { status, output, calls };
    },
  };
}
