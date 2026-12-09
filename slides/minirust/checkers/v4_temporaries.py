"""Stage 4, pending values:  Γ; Π; K ⊢ e : τ ⊣ Γ′, with F(Γ, Π, K)

Stage 3 accepts   let x = 42; both(&mut x, &mut x)
because the first argument, once computed, is held by no variable: no live
variable carries its loan. The judgment gains Π, the types of the values
already computed and waiting to be used, and the loans of Π are in force.

G, P and K are Γ, Π and K, as in every stage.
"""
from .v3_liveness import Checker as Previous
from .types import *
from .liveness import live

class Checker(Previous):
    stage = 4

    # --- definition: loans in force (stage 4)
    #   F(Γ, Π, K) = loans(Π) ∪ ⋃ { loans(τ) | y ∈ K, Γ(y) = τ }
    # The loans of stage 3, and the loans carried by a pending value. Every
    # premise that reads F changes with this one definition: readable,
    # unborrowed, and the end of a scope.
    def in_force(self, G, P, K):
        F = super().in_force(G, P, K)
        for t in P: F |= loans(t)
        return F

    # --- rule: call (stage 4)
    #   Γᵢ₋₁; Π + τ′₁ + … + τ′ᵢ₋₁; live(eᵢ₊₁, … live(eₙ, K) …) ⊢ eᵢ : τ′ᵢ ⊣ Γᵢ     (1 ≤ i ≤ n)
    # The premise on the arguments changes; the rest of the rule is the one of
    # stage 3. While eᵢ is checked, the arguments before it are pending: their
    # types are added to Π. In both(&mut x, &mut x) the second argument is
    # checked with Π = &{mut x} mut int, and x is not unborrowed in F.
    def arguments(self, args, G, P, K):
        ts, Pi = [], list(P)
        for i, a in enumerate(args):
            Ki = K
            for b in reversed(args[i + 1:]): Ki = live(b, Ki)
            t, G = self.check(a, G, Pi, Ki)
            ts.append(t); Pi.append(t)
        return ts, G
# --- end
