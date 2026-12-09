"""Stage 1, ownership:  Γ ⊢ e : τ ⊣ Γ′

The judgment gains an output: Γ′, the environment left by e. A binding of Γ
is x : τ or x : †τ, and x : †τ says that x has been moved. Using a variable
is now one of two rules: copy leaves Γ unchanged, move marks the variable.

Stage 1 rejects   let p = Box::new(42); consume(p); *p
because the call moves p and *p then finds p : †Box int.

In the code a binding is G[x] = (τ, moved); G, P and K are Γ, Π and K, as in
every stage. Stage 1 has no references: a function that reads a box has to
take it.
"""
from .v0_types import Checker as Previous
from .types import *

class Checker(Previous):
    stage = 1

    # --- premise: bound and not moved
    # From this stage on, Γ(x) = τ says two things: x is bound, and x is not
    # moved. For x : †τ the premise fails: no rule uses a moved variable.
    def lookup(self, x, G):
        t = super().lookup(x, G)
        if not self.premise(f'{x} not moved', not G[x][1]):
            raise Reject('own', f'{x} is used after a move')
        return t

    # --- code: choice between copy and move
    # Both rules conclude about a variable x; the type Γ(x) decides which applies.
    def variable(self, x, G, P, K):
        t = self.lookup(x, G)
        return self.copy(x, t, G, P, K) if is_copy(t) else self.move(x, t, G, P, K)

    # --- rule: copy
    #   Γ(x) = τ     Copy(τ)     readable(x, F(Γ, Π, K))
    #   ---------------------------------------------------
    #   Γ; Π; K ⊢ x : τ ⊣ Γ
    # t is Γ(x), found by variable. The output environment is Γ itself: x
    # stays usable. The third premise enters at stage 2; at stage 1
    # need_readable checks nothing.
    def copy(self, x, t, G, P, K):
        self.premise(f'Copy({fmt(t)})', True)
        self.need_readable(x, G, P, K)
        return t, G

    # --- rule: move
    #   Γ(x) = τ     ¬Copy(τ)     unborrowed(x, F(Γ, Π, K))
    #   ------------------------------------------------
    #   Γ; Π; K ⊢ x : τ ⊣ Γ[x : †τ]
    # The output environment is a new dict in which x is marked as moved; G
    # itself is not modified, since other judgments still refer to it. The
    # third premise enters at stage 2; at stage 1 need_unborrowed checks nothing.
    def move(self, x, t, G, P, K):
        self.premise(f'¬Copy({fmt(t)})', True)
        self.need_unborrowed(x, G, P, K)
        return t, {**G, x: (t, True)}
# --- end
