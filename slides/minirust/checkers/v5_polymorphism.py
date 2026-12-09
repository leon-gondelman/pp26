"""Stage 5, lifetime parameters:  Γ; Π; K ⊢ e : τ ⊣ Γ′, signatures ∀ρ̄. (τ₁, …, τₙ) → τ in Σ

The judgment is the one of stage 4. Stage 4 has no rule for a call that
returns a reference: the caller cannot tell which loans the result carries.
A signature now says it with lifetime parameters,

    same  : ∀ρ. (&{ρ} int) → &{ρ} int
    first : ∀ρ ρ′. (&{ρ} int, &{ρ′} int) → &{ρ} int

and a call instantiates each parameter with the sets Λ of the arguments.
From this stage on, a set Λ holds loans and lifetime parameters.
A function body is checked once against its signature.

Stage 5 rejects   let r = { let x = 42; same(&x) }; *r
and accepts       let x = 42; let r = { let y = 0; first(&x, &y) }; *r

G, P and K are Γ, Π and K, as in every stage; theta is θ. In the code a
lifetime parameter ρ is LT('a'), printed 'a as in Rust; lam(τ) is the set Λ
of a reference type τ.
"""
from .v4_temporaries import Checker as Previous
from .types import *

class Checker(Previous):
    stage = 5

    # --- definition: well-formed signatures
    # Checked once, when the checker receives Σ: the lifetime parameters of a
    # signature are distinct; a reference type of a signature refers to owned
    # data and carries exactly one lifetime parameter of that signature; every
    # lifetime parameter of the result occurs in a parameter type.
    def __init__(self, sigs=None):
        super().__init__(sigs)
        for name, (lts, ps, ret) in self.sigs.items():
            if len(set(lts)) != len(lts): raise Reject('shape', f'duplicate lifetime parameter in {name}')
            for t in ps + [ret]:
                if t[0] == 'ref':
                    if (not is_owned(t[3]) or t[1] not in ('shr', 'mut') or len(lam(t)) != 1
                            or any(o[0] != 'lt' or o[1] not in lts for o in lam(t))):
                        raise Reject('shape', f'ill-formed reference type in the signature of {name}')
                elif t != UNIT and not is_owned(t):
                    raise Reject('shape', f'ill-formed type in the signature of {name}')
            in_parameters = set().union(*(lam(p) for p in ps))
            if not lam(ret) <= in_parameters:
                raise Reject('shape', f'a lifetime parameter of the result of {name} occurs in no parameter')

    # --- rule: call (stage 5)
    #   Σ(f) = ∀ρ̄. (τ₁, …, τₙ) → τ
    #   Γᵢ₋₁; Π + τ′₁ + … + τ′ᵢ₋₁; live(eᵢ₊₁, … live(eₙ, K) …) ⊢ eᵢ : τ′ᵢ ⊣ Γᵢ     τ′ᵢ ≈ τᵢ     (1 ≤ i ≤ n)
    #   -----------------------------------------------------------------------------------
    #   Γ₀; Π; K ⊢ f(e₁, …, eₙ) : θτ ⊣ Γₙ
    #
    #   θ(ρ) = ⋃ { Λ′ᵢ | τ′ᵢ = &^Λ′ᵢ …, ρ occurs in τᵢ }        θ(&^Λ τ₀) = &^Λ″ τ₀,  Λ″ = ⋃ { θ(ρ) | ρ ∈ Λ }
    # The arguments are checked as at stage 4. The instantiation θ maps each
    # lifetime parameter ρ to the union of the sets Λ′ᵢ of the arguments whose
    # parameter type mentions ρ, and the type of the call is θτ: the result
    # carries those loans and no others. θ leaves a type that is not a
    # reference unchanged.
    def call(self, f, args, G, P, K):
        if not self.premise(f'{f} ∈ dom(Σ)', f in self.sigs):
            raise Reject('shape', f'unknown function {f}')
        lts, ps, ret = self.sigs[f]
        if len(args) != len(ps): raise Reject('shape', f'{f} takes {len(ps)} arguments')
        ts, G1 = self.arguments(args, G, P, K)
        theta = {a: set() for a in lts}
        for p, t in zip(ps, ts):
            if not self.premise(f'{fmt(t)} ≈ {fmt(p)}', shape(p) == shape(t)):
                raise Reject('shape', f'argument mismatch in {f}')
            for o in lam(p): theta[o[1]] |= lam(t)
        if ret[0] == 'ref':
            Lambda = set().union(*(theta[o[1]] for o in lam(ret)))
            return REF(ret[1], Lambda, ret[3]), G1
        return ret, G1

    # --- rule: function definition (stage 5)
    #   x₁ : τ₁, …, xₙ : τₙ; ∅; ∅ ⊢ e : τ′ ⊣ Γ′      τ′ ≈ τ      Λ′ ⊆ Λ
    #   ------------------------------------------------------------------------------
    #   ⊢ fn f⟨ρ̄⟩(x₁ : τ₁, …, xₙ : τₙ) → τ { e }
    # The first two premises are the rule of simple typing. The third is new: when
    # the body has type τ′ = &^Λ′ τ₀ and the result type of the signature is τ = &^Λ τ₀,
    # Λ′ ⊆ Λ. A loan of a parameter or of a local variable is never in Λ, and
    # neither is a lifetime parameter that τ does not mention.
    def check_fn(self, name, params, body):
        t = super().check_fn(name, params, body)
        ret = self.sigs[name][2]
        if any(o[0] == 'loan' for o in lam(t)):
            raise Reject('own', 'the result refers to a parameter or to a local variable')
        if not lam(t) <= lam(ret):
            raise Reject('own', 'the result carries a lifetime parameter that the result type of the signature does not mention')
        return t
# --- end
