"""Stage 3, liveness:  Γ; K ⊢ e : τ ⊣ Γ′, with F(Γ, K)

Stage 2 keeps a loan in force until the variable that carries it leaves its
scope, and rejects

    let x = 42; let r = &x; *r; let w = &mut x; *w = 0

although r is never used after *r. The judgment gains K, the variables live
after e, and the loans in force become those carried by a live variable.
Stage 3 also gives a rule to a call whose arguments are references.

Stage 3 is wrong on purpose: it accepts both(&mut x, &mut x), where two
exclusive references to x exist at the same time. Stage 4 repairs the call.

G, P and K are Γ, Π and K, as in every stage.
"""
from .v2_borrowing import Checker as Previous
from .types import *
from .liveness import live

class Checker(Previous):
    stage = 3

    # --- code: K from the rules let and sequence
    # The rules let and sequence of simple typing ask live_before for the variables
    # live after e₁, which are the variables live before e₂: live(e₂, K).
    def live_before(self, e, K):
        return live(e, K)

    # --- definition: loans in force (stage 3)
    #   F(Γ, K) = ⋃ { loans(τ) | y ∈ K, Γ(y) = τ }
    # The union ranges over the live variables that are bound and not moved.
    # A reference that is in scope and never used again carries no loan in force.
    def in_force(self, G, P, K):
        F = set()
        for y in K:
            if y in G and not G[y][1]: F |= loans(G[y][0])
        return F

    # --- rule: call (stage 3)
    #   Σ(f) = ∀ρ̄. (τ₁, …, τₙ) → τ     τ is not a reference type
    #   Γᵢ₋₁; live(eᵢ₊₁, … live(eₙ, K) …) ⊢ eᵢ : τ′ᵢ ⊣ Γᵢ     τ′ᵢ ≈ τᵢ     (1 ≤ i ≤ n)
    #   ------------------------------------------------------------------------
    #   Γ₀; K ⊢ f(e₁, …, eₙ) : τ ⊣ Γₙ
    # While eᵢ is checked, the live variables are those that the later
    # arguments or the rest of the program use. The type τ′ᵢ of an argument
    # already checked is compared with τᵢ and then forgotten: no variable
    # holds that argument, so its loans are not in F while the next argument
    # is checked. A call that returns a reference has no rule before stage 5.
    def arguments(self, args, G, P, K):
        ts = []
        for i, a in enumerate(args):
            Ki = K
            for b in reversed(args[i + 1:]): Ki = live(b, Ki)
            t, G = self.check(a, G, P, Ki)
            ts.append(t)
        return ts, G

    def call(self, f, args, G, P, K):
        if not self.premise(f'{f} ∈ dom(Σ)', f in self.sigs):
            raise Reject('shape', f'unknown function {f}')
        lts, ps, ret = self.sigs[f]
        if ret[0] == 'ref':
            raise Reject('unsupported', 'a call that returns a reference has no rule before stage 5')
        if len(args) != len(ps): raise Reject('shape', f'{f} takes {len(ps)} arguments')
        ts, G1 = self.arguments(args, G, P, K)
        for p, t in zip(ps, ts):
            if not self.premise(f'{fmt(t)} ≈ {fmt(p)}', shape(p) == shape(t)):
                raise Reject('shape', f'argument mismatch in {f}')
        return ret, G1
# --- end
