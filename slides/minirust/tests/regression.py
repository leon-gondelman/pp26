"""Regression tests.   python3 -m tests.regression"""
import pathlib, unittest
from tests.examples import *
from checkers.parser import parse, ParseError, KEYWORDS, PRELUDE

CHECKERS = pathlib.Path(__file__).parent.parent / 'checkers'
MARKERS = {
    'v0_types.py': ['rule: variable (simple typing)', 'rule: box', 'rule: dereference',
                    'rule: write through a reference', 'rule: assignment', 'rule: let',
                    'rule: sequence', 'rule: block', 'rule: call (simple typing)',
                    'rule: function definition (simple typing)'],
    'v1_ownership.py': ['premise: bound and not moved', 'rule: copy', 'rule: move'],
    'v2_borrowing.py': ['definition: loans in force (stage 2)', 'permission: readable',
                        'permission: unborrowed', 'rule: borrow', 'premise: scope end'],
    'v3_liveness.py': ['definition: loans in force (stage 3)', 'rule: call (stage 3)'],
    'liveness.py': ['definition: live variables'],
    'syntax.py': ['definition: expressions'],
    'types.py': ['definition: copyable types'],
    'v4_temporaries.py': ['definition: loans in force (stage 4)', 'rule: call (stage 4)'],
    'v5_polymorphism.py': ['rule: call (stage 5)', 'rule: function definition (stage 5)'],
}

def verdict(source, n=5, sigs=SIGS):
    try: STAGES[n](sigs).check(parse(source), {}); return 'A'
    except Reject as err: return VERDICT[err.kind]

class Regression(unittest.TestCase):
    def test_stage_matrix(self):
        for e in EXAMPLES + EXERCISES:
            for n, want in enumerate(e['expected']):
                with self.subTest(example=e['key'], stage=n):
                    self.assertEqual(run(e, n)['verdict'], want)

    def test_parser_round_trip(self):
        for e in EXAMPLES + EXERCISES:
            with self.subTest(example=e['key']):
                again = {**e, 'e': parse(show(e['e']))}
                self.assertEqual(''.join(run(again, n)['verdict'] for n in range(6)), e['expected'])

    def test_function_definitions(self):
        c = STAGES[5](SIGS)
        for name, (_, params, body) in FUNS.items():
            with self.subTest(function=name): c.check_fn(name, params, body)
        # the result type of first mentions ρ; the body returns the second parameter, of lifetime ρ′
        with self.assertRaises(Reject): c.check_fn('first', ['p', 'q'], Var('q'))
        # the result is a borrow of a parameter
        g = STAGES[5]({'g': (['a'], [A, INT], A)})
        with self.assertRaises(Reject) as err: g.check_fn('g', ['p', 'q'], Borrow('shr', 'q'))
        self.assertEqual(err.exception.kind, 'own')
        # a lifetime parameter of the result occurs in a parameter
        with self.assertRaises(Reject): STAGES[5]({'bad': (['a'], [], A)})

    def test_programs_of_the_stages(self):
        # the program that each stage handles differently from the one before it
        for source, expected in [
            ('let p = Box::new(42); consume(p); *p', 'ARRRRR'),
            ('let r = { let x = 42; &x }; *r', 'UURRRR'),
            ('let x = 42; let r = &x; *r; let w = &mut x; *w = 0', 'UURAAA'),
            ('let x = 42; both(&mut x, &mut x)', 'UUUARR'),
            ('let r = { let x = 42; same(&x) }; *r', 'UUUUUR'),
            ('let x = 42; let r = same(&x); *r', 'UUUUUA'),
            ('let x = 42; let r = { let y = 0; first(&x, &y) }; *r', 'UUUUUA'),
        ]:
            with self.subTest(source=source):
                self.assertEqual(''.join(verdict(source, n) for n in range(6)), expected)

    def test_other_cases(self):
        # a copy of a reference carries the loan of the reference
        self.assertEqual(verdict('let x = 1; let r = &x; let s = r; x = 2; *s'), 'R')
        # an assignment makes a moved variable usable again
        self.assertEqual(verdict('let p = Box::new(1); consume(p); p = Box::new(2); *p'), 'A')
        # a variable of type unit can be declared, and cannot be assigned
        self.assertEqual(verdict('let u = (); 1'), 'A')
        self.assertEqual(verdict('let u = (); u = (); 1'), 'S')
        # a write through an exclusive reference, an assignment to a variable of owned type
        self.assertEqual(verdict('let x = 1; let r = &mut x; *r = 2; *r'), 'A')
        self.assertEqual(verdict('let x = 1; x = 2; x'), 'A')
        # a box that is lent cannot be written
        self.assertEqual(verdict('let p = Box::new(1); let r = &mut p; *p = 2; r; 0'), 'R')

    def test_no_assignment_to_a_reference_variable(self):
        for source in ['let x = 1; let y = 2; let r = &x; r = &y; *r',
                       'let x = 1; let y = 2; let r = &mut x; r = &mut y; *r',
                       'let x = 1; let y = 2; let r = &mut x; let s = r; r = &mut y; *r']:
            for n in range(2, 6):
                with self.subTest(source=source, stage=n):
                    self.assertEqual(verdict(source, n), 'U')
        c = STAGES[5]({'f': (['a', 'b'], [A, B], INT)})
        with self.assertRaises(Reject) as err: c.check_fn('f', ['p', 'q'], parse('p = q; *p'))
        self.assertEqual(err.exception.kind, 'unsupported')

    def test_reserved_names(self):
        # the strict and reserved keywords of Rust 2024 (the Rust Reference, chapter Keywords)
        strict = ('_ as async await break const continue crate dyn else enum extern false fn for if impl in '
                  'let loop match mod move mut pub ref return self Self static struct super trait true type '
                  'unsafe use where while').split()
        reserved = 'abstract become box do final gen macro override priv try typeof unsized virtual yield'.split()
        self.assertEqual(KEYWORDS, set(strict + reserved))
        self.assertEqual(PRELUDE, {'None', 'Some', 'Ok', 'Err'})
        # no such name binds, is read, is borrowed, is dereferenced or is assigned
        for x in sorted(KEYWORDS | PRELUDE | set(SIGS)):
            for source in [f'let {x} = 1; 1', f'let mut {x} = 1; 1', f'{x}', f'&{x}', f'&mut {x}',
                           f'*{x}', f'*{x} = 1', f'{x} = 1', f'let y = 1; inspect(&{x})']:
                with self.subTest(source=source), self.assertRaises(ParseError): parse(source)
        # the cases found by the comparison with rustc
        for source in ['let None = 1; None', 'let Some = 1; Some', 'let Ok = 1; Ok', 'let Err = 1; Err',
                       'let self = 1; self', 'let true = 1; 1', 'let _ = 1; 1', 'let loop = 1; loop',
                       'let match = 1; match', 'let while = 1; while',
                       'let consume = 1; let p = Box::new(1); consume(p); ()']:
            with self.subTest(source=source), self.assertRaises(ParseError) as err: parse(source)
            self.assertRegex(str(err.exception), 'keyword of Rust|constructor of the Rust prelude|name of a function')
        # ordinary names, weak keywords, primitive types and other names of the prelude remain variables
        for x in ['x', 'r2', '_x', '__', 'x_1', 'Foo', 'union', 'raw', 'safe', 'macro_rules',
                  'i32', 'bool', 'str', 'Box', 'Vec', 'String', 'Option', 'drop', 'println', 'main', 'p']:
            with self.subTest(name=x): self.assertEqual(verdict(f'let {x} = 1; {x}'), 'A')
        # a function of Σ remains the callee of a call; the functions of Σ are a parameter of parse
        self.assertEqual(parse('let p = Box::new(1); consume(p)'), Let('p', Box(Int(1)), Call('consume', Var('p'))))
        self.assertEqual(parse('let consume = 1; consume', funs=()), Let('consume', Int(1), Var('consume')))
        with self.assertRaises(ParseError): parse('let f = 1; f', funs={'f'})
        with self.assertRaises(ParseError): parse('loop(1)')

    def test_markers(self):
        for name, markers in MARKERS.items():
            lines = (CHECKERS / name).read_text().splitlines()
            for m in markers:
                with self.subTest(file=name, marker=m):
                    self.assertEqual(sum(l.strip() == '# --- ' + m for l in lines), 1)
            self.assertEqual(lines[-1].strip(), '# --- end')

if __name__ == '__main__':
    unittest.main(verbosity=2)
