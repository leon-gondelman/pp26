"""The syntax tree of mini-Rust.

    e ::= n | () | x | *x | Box::new(e) | &x | &mut x
        | x = e | *x = e | let x = e; e | e; e | { e } | f(e, …, e)

An expression is a tagged tuple, the Python counterpart of a value of an
OCaml variant type: Let('x', Int(42), Deref('x')) is the tree of
`let x = 42; *x`. A let holds its body: the body is the rest of the block.
Every variable can be assigned; variable names are all distinct.
"""

# --- definition: expressions
def Int(n): return ('int', n)
def Unit(): return ('unit',)
def Var(x): return ('var', x)
def Deref(x): return ('deref', x)                 # *x
def Box(e): return ('box', e)                     # Box::new(e)
def Borrow(w, x): return ('ref', w, x)            # &x is Borrow('shr', 'x'), &mut x is Borrow('mut', 'x')
def Set(x, e): return ('assign', x, e)            # x = e
def SetDeref(x, e): return ('assignd', x, e)      # *x = e
def Let(x, e, body): return ('let', x, e, body)   # let x = e; body
def Seq(a, b): return ('seq', a, b)               # a; b
def Block(e): return ('block', e)                 # { e }
def Call(f, *args): return ('call', f, list(args))

# --- code: expressions as text
# show(e) prints a tree in the concrete syntax that parser.py reads and that
# rustc compiles: one line per let and per step of a sequence.
def show(e):
    k = e[0]
    if k == 'let': return 'let mut ' + e[1] + ' = ' + inline(e[2]) + ';\n' + show(e[3])
    if k == 'seq': return inline(e[1]) + ';\n' + show(e[2])
    return inline(e)

# inline(e) prints on one line; a let or a sequence inside an expression becomes a block.
def inline(e):
    k = e[0]
    if k == 'let' or k == 'seq': return '{ ' + show(e).replace('\n', ' ') + ' }'
    if k == 'block': return '{ ' + show(e[1]).replace('\n', ' ') + ' }'
    if k == 'int': return str(e[1])
    if k == 'unit': return '()'
    if k == 'var': return e[1]
    if k == 'deref': return '*' + e[1]
    if k == 'box': return 'Box::new(' + inline(e[1]) + ')'
    if k == 'ref': return '&' + ('mut ' if e[1] == 'mut' else '') + e[2]
    if k == 'assign': return e[1] + ' = ' + inline(e[2])
    if k == 'assignd': return '*' + e[1] + ' = ' + inline(e[2])
    if k == 'call': return e[1] + '(' + ', '.join(map(inline, e[2])) + ')'
    raise ValueError(k)
# --- end
