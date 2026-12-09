"""Stage 2, borrowing:  Γ ⊢ e : τ ⊣ Γ′, with F(Γ)

A reference lends a variable without moving it. The type of a reference
records the loan that created it: &x has type &{shr x} τ₀ and &mut x has type
&{mut x} mut τ₀. The loans in force, F(Γ), are those carried by every variable
of Γ that is not moved: a loan lasts as long as a variable that carries it is
in scope. Two permissions depend on F: x is readable in F, x is unborrowed in
F. The let rule gains a premise on the end of a scope.

Stage 2 rejects   let r = { let x = 42; &x }; *r
because the block returns a value that carries the loan shr x past the scope of x.

G, P and K are Γ, Π and K, as in every stage; F is self.in_force(G, P, K).
The code computes F from Γ each time a premise needs it.
"""
from .v1_ownership import Checker as Previous
from .types import *

class Checker(Previous):
    stage = 2

    # --- definition: loans in force (stage 2)
    #   F(Γ) = ⋃ { loans(τ) | Γ(y) = τ }
    # The union ranges over every variable y of Γ that is not moved. P and K
    # play no part at this stage.
    def in_force(self, G, P, K):
        F = set()
        for t, moved in G.values():
            if not moved: F |= loans(t)
        return F

    # --- permission: readable
    #   readable(x, F)   when   mut x ∉ F
    # A shared loan of x leaves x readable; an exclusive loan does not.
    def need_readable(self, x, G, P, K):
        F = self.in_force(G, P, K)
        readable = LOAN('mut', x) not in F
        if not self.premise(f'readable({x}, F)', readable):
            raise Reject('own', f'{x} is read while it is lent exclusively')

    # --- permission: unborrowed
    #   unborrowed(x, F)   when   shr x ∉ F and mut x ∉ F
    # No loan of x is in F: x may be moved, lent exclusively, or overwritten.
    def need_unborrowed(self, x, G, P, K):
        F = self.in_force(G, P, K)
        unborrowed = LOAN('shr', x) not in F and LOAN('mut', x) not in F
        if not self.premise(f'unborrowed({x}, F)', unborrowed):
            raise Reject('own', f'{x} is written, moved or lent exclusively while it is lent')

    # --- rule: borrow
    #   Γ(x) = τ₀     readable(x, F(Γ, Π, K))
    #   -----------------------------------------
    #   Γ; Π; K ⊢ &x : &{shr x} τ₀ ⊣ Γ
    #
    #   Γ(x) = τ₀     unborrowed(x, F(Γ, Π, K))
    #   -------------------------------------------
    #   Γ; Π; K ⊢ &mut x : &{mut x} mut τ₀ ⊣ Γ
    # Only a variable of owned type τ₀ can be borrowed. The borrow leaves Γ
    # unchanged: the new loan is recorded in the type of the reference.
    def borrow(self, w, x, G, P, K):
        t = self.lookup(x, G)
        owned = self.premise(f'{fmt(t)} is owned data', is_owned(t))
        if w not in ('shr', 'mut') or not owned:
            raise Reject('shape', f'{x} is not of owned type')
        if w == 'shr': self.need_readable(x, G, P, K)
        else: self.need_unborrowed(x, G, P, K)
        return REF(w, {LOAN(w, x)}, t), G

    # --- premise: scope end
    #   unborrowed(x, loans(τ₂))
    # The third premise of the let rule: at the end of its scope, x is not
    # lent by the value that the block returns; τ₂ is the type of that value.
    # The code checks the general form, unborrowed(x, F(Γ₂, Π + τ₂, K)), which
    # adds to loans(τ₂) the loans in force around the let (Γ₂ is the
    # environment at the end of the scope, without x). On mini-Rust the two
    # forms give the same verdicts: the type of a variable is fixed when the
    # variable is bound, and no reference can be stored into an outer variable.
    def scope_end(self, x, t2, G, P, K):
        G2 = {y: v for y, v in G.items() if y != x}
        F = loans(t2) | self.in_force(G2, P, K)
        unborrowed = LOAN('shr', x) not in F and LOAN('mut', x) not in F
        if not self.premise(f'unborrowed({x}, loans({fmt(t2)}))', unborrowed):
            raise Reject('own', f'{x} does not live long enough')
# --- end
