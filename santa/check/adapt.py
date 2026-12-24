"""Writes the crates that run.sh checks. python3 adapt.py FOLDER CASES.json

The full `std` doesn't fit in this check, so three things change, and each is asserted to be there first:
- `draw` takes `Vec` from `alloc` and `Model` from `core`, which is where `std` gets them.
- `draw` writes its one number with `digits` below, since `to_string` is in `std`.
- `main.rt` gets stand-ins for `env::args` and the `cli` crate, with the same signatures.
`trial` is a main that runs the draw on the lists of CASES.json, which cases.ts writes, with no name and with `Holly`.
It compares each answer with the one there, and first checks that it can tell a wrong answer from a right one.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SANTA = os.path.join(HERE, '..')
out = sys.argv[1]


def read(*path):
    return open(os.path.join(SANTA, *path)).read()


def put(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


draw = read('draw', 'src', 'lib.rt')
draw = put(draw, 'use std::marker::Model;\n', 'use alloc::vec::Vec;\nuse core::marker::Model;\n')
draw = put(draw, 'append(&mut text, count.to_string().as_bytes());', 'append(&mut text, &digits(count));')
draw += '''
fn digits(number: usize) -> Vec<u8> {
    let mut text = Vec::new();
    let mut left = number;
    loop {
        text.insert(0, b'0' + (left % 10) as u8);
        left = left / 10;
        if left == 0 {
            break;
        }
    }
    text
}
'''
main = put(read('filter', 'src', 'main.rt'), 'use std::env;\n', 'use alloc::vec::Vec;\nuse envs::env;\n')


def quoted(text):
    return 'b"' + text.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'


cases = json.load(open(sys.argv[2]))
trial = '''//! Gives 100, and one more for each answer that isn't the expected one. It gives 1 if it can't tell.

use alloc::vec::Vec;
use bump::PerThread;

#[global_allocator]
static HEAP: PerThread = PerThread;

fn is_wrong(answer: (u8, Vec<u8>), status: u8, output: &[u8]) -> u8 {
    let (got, text) = answer;
    let text: &[u8] = &text;
    if got == status && text == output { 0 } else { 1 }
}

fn can_tell() -> bool {
    let right: &[u8] = b"Santa opens one envelope at a time. Put quotes around a name that has spaces.\\n";
    let wrong: &[u8] = b"Santa opens two envelopes at a time. Put quotes around a name that has spaces.\\n";
    is_wrong(draw::too_many_names(), 2, right) == 0
        && is_wrong(draw::too_many_names(), 2, wrong) == 1
        && is_wrong(draw::too_many_names(), 0, right) == 1
}
'''
for i, case in enumerate(cases):
    trial += f'''
fn list_{i}() -> u8 {{
    let list: &[u8] = {quoted(case['list'])};
    is_wrong(draw::pack_the_sleigh(list), {case['all'][0]}, {quoted(case['all'][1])})
        + is_wrong(draw::open_envelope(b"Holly", list), {case['holly'][0]}, {quoted(case['holly'][1])})
}}
'''
trial += '\nfn main() -> u8 {\n    if !can_tell() {\n        return 1;\n    }\n    let mut wrong = 100u8;\n'
trial += ''.join(f'    wrong += list_{i}();\n' for i in range(len(cases))) + '    wrong\n}\n'

for name, text in {
    'draw/lib.rt': draw, 'main/main.rt': main, 'trial/main.rt': trial,
    'envs/lib.rt': read('check', 'stand-ins', 'envs.rt'), 'cli/lib.rt': read('check', 'stand-ins', 'cli.rt'),
}.items():
    path = os.path.join(out, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'w').write(text)
