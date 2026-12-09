"""The types of mini-Rust and the predicates on them.

    τ₀ ::= int | Box τ₀                    owned data
    τ  ::= τ₀ | unit | &^Λ τ₀ | &^Λ mut τ₀
    Λ  a set of loans (shr x, mut x) and, from stage 5 on, of lifetime parameters ρ

All the borrows of x of one kind are one loan: shr x for &x, mut x for &mut x.

A type is a tagged tuple, as an expression is (syntax.py).
"""

# --- definition: types
INT, UNIT = ('int',), ('unit',)

def BOX(t):
    return ('box', t)

# A reference type is ('ref', w, Λ, τ₀): w is 'shr' or 'mut', Λ is a frozenset
# of loans and lifetime parameters, τ₀ is the type of the data referred to.
def REF(w, Lambda, t0):
    return ('ref', w, frozenset(Lambda), t0)

# The members of a set Λ: LOAN('shr', 'x') is the loan shr x, LT('a') is the
# lifetime parameter written 'a in Rust and ρ in the rules.
def LOAN(w, x):
    return ('loan', w, x)

def LT(a):
    return ('lt', a)

# --- definition: rejection
# A checker raises Reject where no rule applies. The kind says why:
#   'own'          a premise about ownership or loans fails
#   'shape'        the types do not fit, or a name is unbound
#   'unsupported'  the construct has no rule at this stage, or lies outside mini-Rust
class Reject(Exception):
    def __init__(self, kind, msg):
        super().__init__(msg)
        self.kind, self.msg = kind, msg

# --- definition: equality up to the sets Λ
# shape(τ) erases the sets Λ: τ ≈ τ′ holds when shape(τ) == shape(τ′).
def shape(t):
    if t[0] == 'ref': return ('ref', t[1], shape(t[3]))
    if t[0] == 'box': return ('box', shape(t[1]))
    return t

# --- definition: owned data
# τ₀: int, or a box of owned data. A box never holds a reference.
def is_owned(t):
    return t[0] == 'int' or (t[0] == 'box' and is_owned(t[1]))

# --- definition: copyable types
# Copy(int), Copy(unit), Copy(&^Λ τ₀). A box and an exclusive reference are not Copy.
def is_copy(t):
    return t[0] in ('int', 'unit') or (t[0] == 'ref' and t[1] == 'shr')

# --- definition: the set Λ of a type and its loans
# lam(τ) is Λ for a reference type &^Λ τ₀ or &^Λ mut τ₀, and ∅ for every other type.
# loans(τ) keeps the loans of lam(τ) and drops the lifetime parameters.
def lam(t):
    return t[2] if t[0] == 'ref' else frozenset()

def loans(t):
    return {o for o in lam(t) if o[0] == 'loan'}

# --- code: types as text
# int, Box int, &{shr x} int, &{mut x} mut int, &{'a} int
def fmt_member(o):
    return o[1] + ' ' + o[2] if o[0] == 'loan' else "'" + o[1]

def fmt(t):
    if t[0] == 'box': return 'Box ' + fmt(t[1])
    if t[0] == 'ref':
        inside = ', '.join(sorted(fmt_member(o) for o in t[2]))
        return '&{' + inside + '} ' + ('mut ' if t[1] == 'mut' else '') + fmt(t[3])
    return t[0]
# --- end
