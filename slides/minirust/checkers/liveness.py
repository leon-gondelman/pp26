"""Live variables.

live(e, K) is the set of variables whose current value may be used by e or
after it, when K is the set of variables live after e. The definition goes
backwards: from what is live after an expression to what is live before it.
"""

# --- definition: live variables
def live(e, K):
    k = e[0]
    # live(n, K) = live((), K) = K
    if k in ('int', 'unit'): return K
    # live(x, K) = live(*x, K) = K ∪ {x}
    if k in ('var', 'deref'): return K | {e[1]}
    # live(&x, K) = live(&mut x, K) = K ∪ {x}
    if k == 'ref': return K | {e[2]}
    # live(Box::new(e), K) = live({ e }, K) = live(e, K)
    if k in ('box', 'block'): return live(e[1], K)
    # live(x = e, K) = live(e, K \ {x}): the assignment overwrites x, so the
    # value x holds before it is used only if e reads it.
    if k == 'assign': return live(e[2], K - {e[1]})
    # live(*x = e, K) = live(e, K ∪ {x}): the write goes through x and uses it.
    if k == 'assignd': return live(e[2], K | {e[1]})
    # live(let x = e₁; e₂, K) = live(e₁, live(e₂, K) \ {x}): x does not exist before e₁.
    if k == 'let': return live(e[2], live(e[3], K) - {e[1]})
    # live(e₁; e₂, K) = live(e₁, live(e₂, K))
    if k == 'seq': return live(e[1], live(e[2], K))
    # live(f(e₁, …, eₙ), K) = live(e₁, … live(eₙ, K) …): the last argument first.
    if k == 'call':
        for a in reversed(e[2]): K = live(a, K)
        return K
    raise ValueError(k)
# --- end
