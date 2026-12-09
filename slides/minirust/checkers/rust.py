"""Translation of mini-Rust to Rust, for the comparison with rustc.

A mini-Rust expression printed by syntax.show is already Rust; a signature
needs Rust's notation for types and for lifetime parameters.
"""
from .syntax import show

# rty(τ): the Rust type. A set Λ made of one lifetime parameter 'a becomes
# the lifetime of the reference; a loan has no Rust notation.
def rty(t):
    if t[0] == 'int': return 'i32'
    if t[0] == 'unit': return '()'
    if t[0] == 'box': return 'Box<' + rty(t[1]) + '>'
    lt = ''.join("'" + o[1] + ' ' for o in sorted(t[2]) if o[0] == 'lt')
    return '&' + lt + ('mut ' if t[1] == 'mut' else '') + rty(t[3])

# rust_fn: the Rust definition of a function, from its signature
# (lifetime parameters, parameter types, result type), its parameter names and its body.
def rust_fn(name, sig, params, body):
    lts, ps, ret = sig
    generics = '<' + ', '.join("'" + a for a in lts) + '>' if lts else ''
    args = ', '.join('mut ' + x + ': ' + rty(t) for x, t in zip(params, ps))
    return 'fn ' + name + generics + '(' + args + ') -> ' + rty(ret) + ' {\n' + show(body) + '\n}\n'
