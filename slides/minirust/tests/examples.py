"""The functions of Σ and the example programs, with the verdict expected of each checker.

    python3 -m tests.examples      prints the table of verdicts

A verdict is one letter per checker, simple typing first, then stages 1 to 5:
    A  accepted
    R  rejected: a premise on ownership or on loans fails
    S  rejected: the types do not fit
    U  no rule at this stage for a construct of the program
"""
from checkers.types import *
from checkers.syntax import *
from checkers import STAGES

# --- definition: the functions of Σ
# name: (signature, parameter names, body); a signature is
# (lifetime parameters, parameter types, result type).
A = REF('shr', {LT('a')}, INT);  B = REF('shr', {LT('b')}, INT)
M = REF('mut', {LT('a')}, INT);  N = REF('mut', {LT('b')}, INT)
FUNS = {
    'consume':    (([], [BOX(INT)], UNIT),    ['p'],      Seq(Var('p'), Unit())),
    'inspect':    ((['a'], [A], INT),         ['p'],      Deref('p')),
    'both':       ((['a', 'b'], [M, N], UNIT), ['p', 'q'], Seq(SetDeref('p', Int(1)), SetDeref('q', Int(2)))),
    'same':       ((['a'], [A], A),           ['p'],      Var('p')),
    'first':      ((['a', 'b'], [A, B], A),   ['p', 'q'], Var('p')),
    'first_same': ((['a'], [A, A], A),        ['p', 'q'], Var('p')),
}
SIGS = {name: sig for name, (sig, _, _) in FUNS.items()}
# --- end

def ex(key, title, e, expected, why, ret=INT, sigs=()):
    return dict(key=key, title=title, e=e, expected=expected, why=why, ret=ret, sigs=sigs)

x42 = lambda body: Let('x', Int(42), body)
EXAMPLES = [
    ex('copy', 'Copy of an integer',
       x42(Let('y', Var('x'), Var('x'))), 'AAAAAA',
       'int is Copy: the rule copy leaves x usable.'),
    ex('move', 'Use after a move',
       Let('x', Box(Int(42)), Let('y', Var('x'), Deref('x'))), 'ARRRRR',
       'Box int is not Copy: the rule move leaves x : †Box int, and *x has no rule.'),
    ex('call_move', 'Use after a call that takes the box',
       Let('p', Box(Int(42)), Seq(Call('consume', Var('p')), Deref('p'))), 'ARRRRR',
       'The argument p is checked by the rule move; simple typing has no such rule and accepts.', sigs=('consume',)),
    ex('read_shared', 'Read under a shared loan',
       x42(Let('r', Borrow('shr', 'x'), Let('y', Var('x'), Deref('r')))), 'UUAAAA',
       'shr x is in force and leaves x readable.'),
    ex('read_mut', 'Read under an exclusive loan',
       x42(Let('r', Borrow('mut', 'x'), Let('y', Var('x'), Deref('r')))), 'UURRRR',
       'mut x is in force: x is not readable, although int is Copy.'),
    ex('write_shared', 'Assignment under a shared loan',
       x42(Let('r', Borrow('shr', 'x'), Seq(Set('x', Int(0)), Deref('r')))), 'UURRRR',
       'shr x is in force: x is not unborrowed.'),
    ex('last_use', 'Assignment after the last use of a reference',
       x42(Let('r', Borrow('shr', 'x'), Seq(Deref('r'), Seq(Set('x', Int(0)), Var('x'))))), 'UURAAA',
       'At the assignment r is in scope and not live: stage 2 keeps shr x in force, stage 3 does not.'),
    ex('last_use_exclusive', 'Exclusive borrow after the last use of a shared reference',
       x42(Let('r', Borrow('shr', 'x'), Seq(Deref('r'), Let('w', Borrow('mut', 'x'), SetDeref('w', Int(0)))))), 'UURAAA',
       'At &mut x the reference r is in scope and not live: stage 2 keeps shr x in force, stage 3 does not.', UNIT),
    ex('move_after', 'Move after the last use of a reference',
       Let('x', Box(Int(42)), Let('r', Borrow('shr', 'x'), Seq(Var('r'), Let('y', Var('x'), Deref('y'))))), 'UURAAA',
       'At the move of x the reference r is not live: x is unborrowed from stage 3 on.'),
    ex('dangling', 'Reference returned past the scope of its variable',
       Let('r', Block(x42(Borrow('shr', 'x'))), Deref('r')), 'UURRRR',
       'The block returns a value of type &{shr x} int: x is lent by the value that the block returns.'),
    ex('temp', 'Two exclusive borrows of one variable in one call',
       x42(Call('both', Borrow('mut', 'x'), Borrow('mut', 'x'))), 'UUUARR',
       'While the second argument is checked, the first is pending and carries mut x; stage 3 has no pending values and accepts.',
       UNIT, ('both',)),
    ex('temp_ok', 'Exclusive borrows of two variables in one call',
       x42(Let('y', Int(0), Call('both', Borrow('mut', 'x'), Borrow('mut', 'y')))), 'UUUAAA',
       'The pending value carries mut x, and y is unborrowed.', UNIT, ('both',)),
    ex('same_dangling', 'Reference returned by a call, past the scope of its variable',
       Let('r', Block(x42(Call('same', Borrow('shr', 'x')))), Deref('r')), 'UUUUUR',
       'θ(ρ) = {shr x}: the call has type &{shr x} int, and x is lent by the value that the block returns.', sigs=('same',)),
    ex('same_ok', 'Reference returned by a call, inside the scope of its variable',
       x42(Let('r', Call('same', Borrow('shr', 'x')), Deref('r'))), 'UUUUUA',
       'θ(ρ) = {shr x}: r carries shr x while x is in scope.', sigs=('same',)),
    ex('independent', 'Call with two lifetime parameters',
       x42(Let('r', Block(Let('y', Int(0), Call('first', Borrow('shr', 'x'), Borrow('shr', 'y')))), Deref('r'))), 'UUUUUA',
       'θ(ρ) = {shr x} and θ(ρ′) = {shr y}: the result carries shr x only, and y is not lent at the end of its scope.', sigs=('first',)),
    ex('first_same', 'Call with one lifetime parameter for two arguments',
       x42(Let('r', Block(Let('y', Int(0), Call('first_same', Borrow('shr', 'x'), Borrow('shr', 'y')))), Deref('r'))), 'UUUUUR',
       'θ(ρ) = {shr x, shr y}: the result carries shr y, and y is lent at the end of its scope.', sigs=('first_same',)),
    ex('mut_write', 'Write through an exclusive reference',
       x42(Let('r', Borrow('mut', 'x'), Seq(SetDeref('r', Int(0)), Deref('r')))), 'UUAAAA',
       'r has type &{mut x} mut int: the write has a rule.'),
    ex('shared_write', 'Write through a shared reference',
       x42(Let('r', Borrow('shr', 'x'), Seq(SetDeref('r', Int(0)), Deref('r')))), 'UURRRR',
       'r has type &{shr x} int: no rule writes through a shared reference.'),
]

# The programs of the exercise sheet (exercises/statements.tex), in its order, each under the title of
# its exercise (the key 'group'). Exercise 3 a) gives an
# expression with x free: it is closed here by let x = 42. Exercises 5 b), 5 c) and 6 are function
# definitions or Rust programs, which a program of the playground cannot hold.
abc = lambda first, last: Let('a', first, Let('b', Var('a'), Let('c', Var('b'), last)))
pq = lambda body: Let('p', Box(Int(1)), Let('r', Borrow('shr', 'p'), Let('q', Var('p'), body)))
EXERCISES = [
    ex('x1_a', '1, with *a',
       abc(Box(Int(1)), Deref('a')), 'ARRRRR',
       'let b = a moves a: Γ holds a : †Box int, and the premise Γ(a) = Box int of the rule deref fails.'),
    ex('x1_c', '1, with *c',
       abc(Box(Int(1)), Deref('c')), 'AAAAAA',
       'c holds the box: *c copies the integer and leaves c in Γ.'),
    ex('x1_int', '1, with integers',
       abc(Int(1), Var('a')), 'AAAAAA',
       'int is Copy: every use of a variable is typed by the rule copy, and nothing is moved.'),
    ex('x2_a', '2 a)',
       x42(Let('r', Borrow('mut', 'x'), Let('y', Var('x'), Deref('r')))), 'UURRRR',
       'F(Γ) = {mut x} at the copy of x: the premise readable(x, F) fails.'),
    ex('x2_b', '2 b)',
       x42(Let('r', Borrow('shr', 'x'), Let('y', Var('x'), Deref('r')))), 'UUAAAA',
       'F(Γ) = {shr x} at the copy of x: x is readable under a shared loan.'),
    ex('x2_c', '2 c)',
       pq(Deref('q')), 'UURAAA',
       'F(Γ) = {shr p} at the move of p: at stage 2 the premise unborrowed(p, F) fails. From stage 3 on the program is accepted (exercise 3 b).'),
    ex('x2_d', '2 d)',
       x42(Let('r', Borrow('shr', 'x'), SetDeref('r', Int(0)))), 'UURRRR',
       'r has type &{shr x} int: the rule write asks for an exclusive reference.', UNIT),
    ex('x3_a', '3 a), after let x = 42',
       x42(Let('r', Borrow('shr', 'x'), Seq(Deref('r'), Let('w', Borrow('mut', 'x'), SetDeref('w', Int(0)))))), 'UURAAA',
       'live(e, ∅) = {x} for the expression of the exercise; at &mut x the reference r is in scope and not live.', UNIT),
    ex('x3_b', '3 b)',
       pq(Deref('q')), 'UURAAA',
       'At the move of p, K = ∅ and F(Γ, K) = ∅: the move is accepted at stage 3. Stage 2 keeps shr p in force and rejects.'),
    ex('x3_c', '3 c)',
       pq(Let('s', Var('r'), Deref('q'))), 'UURRRR',
       'At the move of p, K = {r} and F(Γ, K) = {shr p}: one later use of r keeps the loan in force at stage 3.'),
    ex('x4_a', '4 a)',
       x42(Seq(Call('inspect', Borrow('shr', 'x')), Let('w', Borrow('mut', 'x'), SetDeref('w', Int(0))))), 'UUUAAA',
       'At &mut x, Π = ∅ and K = ∅: no loan is in force.', UNIT, ('inspect',)),
    ex('x4_b', '4 b)',
       x42(Let('r', Borrow('mut', 'x'), Call('both', Var('r'), Borrow('mut', 'x')))), 'UUUARR',
       'While &mut x is checked, the first argument is pending with type &{mut x} mut int: at stage 4, F = {mut x}.',
       UNIT, ('both',)),
    ex('x4_c', '4 c)',
       x42(Let('y', Int(0), Let('r', Borrow('mut', 'x'), Call('both', Var('r'), Borrow('mut', 'y'))))), 'UUUAAA',
       'The pending value carries mut x; the borrow is of y, which is unborrowed.', UNIT, ('both',)),
    ex('x5_a', '5 a)',
       x42(Let('r', Call('same', Borrow('shr', 'x')), Let('w', Borrow('mut', 'x'), Deref('r')))), 'UUUUUR',
       'θ(ρ) = {shr x}: r has type &{shr x} int and is live at &mut x, so F = {shr x}.', sigs=('same',)),
]
EXERCISE_TITLES = {'1': 'Exercise 1: environments along a sequence of moves', '2': 'Exercise 2: the first failing premise',
                   '3': 'Exercise 3: live variables and loans in force', '4': 'Exercise 4: pending values',
                   '5': 'Exercise 5: signatures'}
for e in EXERCISES: e['group'] = EXERCISE_TITLES[e['key'][1]]

VERDICT = {'own': 'R', 'shape': 'S', 'unsupported': 'U'}

def run(example, n):
    """The verdict of stage n on an example, with the message and the derivation record."""
    checker = STAGES[n]({name: SIGS[name] for name in example['sigs']})
    try:
        t, _ = checker.check(example['e'], {})
        if shape(t) != shape(example['ret']): raise Reject('shape', 'the example has another type than stated')
        verdict, message = 'A', 'accepted, with type ' + fmt(t)
    except Reject as err:
        verdict, message = VERDICT[err.kind], err.msg
    return {'verdict': verdict, 'message': message, 'trace': checker.trace}

if __name__ == '__main__':
    for e in EXAMPLES + EXERCISES:
        actual = ''.join(run(e, n)['verdict'] for n in range(6))
        print(f"{e['key']:20} {actual}  expected {e['expected']}  {'ok' if actual == e['expected'] else 'DIFFERENT'}")
