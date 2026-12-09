"""The six verdicts on one program.

    python3 -m checkers "let p = Box::new(42); consume(p); *p"

The program can call the functions of Σ defined in tests/examples.py.
"""
import sys
from . import STAGES, STAGE_NAMES, stage_label
from .parser import parse, ParseError
from .types import Reject, fmt
from tests.examples import SIGS

WORD = {'own': 'rejected', 'shape': 'rejected (types)', 'unsupported': 'no rule'}

def main(source):
    try:
        e = parse(source)
    except ParseError as err:
        print('syntax error:', err); return 2
    for n, (Checker, name) in enumerate(zip(STAGES, STAGE_NAMES)):
        try:
            t, _ = Checker(SIGS).check(e, {})
            outcome = 'accepted, with type ' + fmt(t)
        except Reject as err:
            outcome = WORD[err.kind] + ': ' + err.msg
        label = stage_label(n) + ('' if n == 0 else ': ' + name)
        print(f'{label:30}{outcome}')
    return 0

if __name__ == '__main__':
    if len(sys.argv) != 2:
        print(__doc__); sys.exit(2)
    sys.exit(main(sys.argv[1]))
