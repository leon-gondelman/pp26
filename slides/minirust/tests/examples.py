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
    for e in EXAMPLES:
        actual = ''.join(run(e, n)['verdict'] for n in range(6))
        print(f"{e['key']:20} {actual}  expected {e['expected']}  {'ok' if actual == e['expected'] else 'DIFFERENT'}")
