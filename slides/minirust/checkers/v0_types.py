"""Simple typing:  Γ ⊢ e : τ

The judgment of an ordinary type system, on mini-Rust: an expression has a
type in an environment, and nothing else is recorded. Simple typing accepts
a program that uses a box after a function has taken it:

    let p = Box::new(42); consume(p); *p

Names in the code, the same in every checker:

    G                       Γ, the environment: a dict from a variable to (τ, moved)
    P                       Π, the types of the pending values: a list
    K                       K, the variables live after e: a set
    self.sigs               Σ, the signatures: a dict from a function name to
                            (lifetime parameters, parameter types, result type)
    self.in_force(G, P, K)  F, the loans in force: a set of loans

check(e, G, P, K) returns the pair (τ, Γ′) or raises Reject. The six checkers
share this one signature. Simple typing returns Γ unchanged and ignores P and K;
a later stage overrides the methods that its rules change.
"""
from .types import *
from .syntax import inline

# The name of the rule that concludes about each kind of expression.
RULE = {'int': 'integer', 'unit': 'unit', 'var': 'variable', 'box': 'box',
        'deref': 'dereference', 'assign': 'assignment',
        'assignd': 'write through a reference', 'let': 'let', 'seq': 'sequence',
        'block': 'block', 'call': 'call'}

class Checker:
    stage = 0

    def __init__(self, sigs=None):
        self.sigs = sigs or {}
        self.trace = []     # one record per judgment, in the order of the checks
        self.open = []      # the records of the judgments under derivation

    # --- code: derivation record
    # check wraps infer: it records each judgment, its premises and its outcome
    # in self.trace, from which the playground draws the derivation tree. The
    # rules are in infer and in the methods that infer calls.
    def check(self, e, G, P=None, K=None):
        P = [] if P is None else P
        K = set() if K is None else K
        record = {'expr': inline(e), 'rule': self.rule_name(e, G), 'depth': len(self.open),
                  'before': self.snapshot(G, P, K), 'premises': []}
        self.trace.append(record); self.open.append(record)
        try:
            t, G1 = self.infer(e, G, P, K)
            record.update(type=fmt(t), after=self.snapshot(G1, P, K))
            return t, G1
        except Reject as err:
            record['error'] = err.msg; record['kind'] = err.kind
            raise
        finally:
            self.open.pop()

    # premise records one premise of the rule under derivation and returns its truth value.
    def premise(self, label, ok):
        if self.open:
            self.open[-1]['premises'].append({'label': label, 'ok': bool(ok)})
        return ok

    def rule_name(self, e, G):
        if e[0] == 'ref': return 'borrow (shared)' if e[1] == 'shr' else 'borrow (exclusive)'
        if e[0] == 'var' and self.stage >= 1 and e[1] in G:
            return 'copy' if is_copy(G[e[1]][0]) else 'move'
        return RULE.get(e[0], e[0])

    def snapshot(self, G, P, K):
        return {'env': {x: {'type': fmt(t), 'moved': moved} for x, (t, moved) in G.items()},
                'pending': [fmt(t) for t in P], 'live': sorted(K),
                'in_force': sorted(fmt_member(o) for o in self.in_force(G, P, K))}

    # --- rule: variable (simple typing)
    #     Γ(x) = τ
    #   -------------
    #    Γ ⊢ x : τ
    # One premise: x is bound in Γ. The rule returns Γ unchanged, so a variable
    # can be used any number of times, whatever its type.
    def lookup(self, x, G):
        label = f'Γ({x}) = {fmt(G[x][0])}' if x in G else f'Γ({x}) = τ'
        if not self.premise(label, x in G):
            raise Reject('shape', f'{x} is unbound')
        return G[x][0]

    def variable(self, x, G, P, K):
        return self.lookup(x, G), G

    # --- code: methods that the later stages define
    # Each method below stands for a premise or a rule that enters at a later
    # stage. Under simple typing the permissions hold always, F is empty, K is
    # not computed, the end of a scope checks nothing, and a borrow has no rule.
    def need_readable(self, x, G, P, K): pass          # stage 2: readable(x, F)
    def need_unborrowed(self, x, G, P, K): pass              # stage 2: unborrowed(x, F)
    def in_force(self, G, P, K): return set()          # stage 2: F
    def scope_end(self, x, t, G, P, K): pass           # stage 2: the scope-end premise
    def live_before(self, e, K): return set()          # stage 3: live(e, K)
    def borrow(self, w, x, G, P, K):                   # stage 2: the borrow rules
        raise Reject('unsupported', 'a borrow has no rule before stage 2')

    # --- rule: call (simple typing)
    #   Σ(f) = (τ₁, …, τₙ) → τ      Γᵢ₋₁ ⊢ eᵢ : τ′ᵢ ⊣ Γᵢ      τ′ᵢ ≈ τᵢ      (1 ≤ i ≤ n)
    #   -------------------------------------------------------------------
    #   Γ₀ ⊢ f(e₁, …, eₙ) : τ ⊣ Γₙ
    # The call is checked against the signature only, the arguments from left
    # to right, each in the environment left by the one before it. A signature
    # that mentions a reference has no rule before stage 3.
    def call(self, f, args, G, P, K):
        if not self.premise(f'{f} ∈ dom(Σ)', f in self.sigs):
            raise Reject('shape', f'unknown function {f}')
        lts, ps, ret = self.sigs[f]
        if lts or any(t[0] == 'ref' for t in ps + [ret]):
            raise Reject('unsupported', 'a signature with references has no rule before stage 3')
        if len(args) != len(ps): raise Reject('shape', f'{f} takes {len(ps)} arguments')
        for a, p in zip(args, ps):
            t, G = self.check(a, G, P, K)
            if not self.premise(f'{fmt(t)} ≈ {fmt(p)}', shape(t) == shape(p)):
                raise Reject('shape', f'argument mismatch in {f}')
        return ret, G

    # --- code: one rule per kind of expression
    # infer finds the rule by the constructor at the root of e: for every
    # expression other than a variable, exactly one rule can conclude about it.
    def infer(self, e, G, P, K):
        k = e[0]
        if k == 'int': return INT, G
        if k == 'unit': return UNIT, G
        if k == 'var': return self.variable(e[1], G, P, K)
        if k == 'ref': return self.borrow(e[1], e[2], G, P, K)
        if k == 'call': return self.call(e[1], e[2], G, P, K)

        # --- rule: box
        #   Γ; Π; K ⊢ e : τ₀ ⊣ Γ′
        #   -------------------------------------
        #   Γ; Π; K ⊢ Box::new(e) : Box τ₀ ⊣ Γ′
        # The content of a box is owned data: an int or a box, never a reference.
        if k == 'box':
            t, G1 = self.check(e[1], G, P, K)
            if not self.premise(f'{fmt(t)} is owned data', is_owned(t)):
                raise Reject('shape', 'a box holds owned data only')
            return BOX(t), G1

        # --- rule: dereference
        #   Γ(x) ∈ {Box τ₀, &^Λ τ₀, &^Λ mut τ₀}     Copy(τ₀)     readable(x, F(Γ, Π, K))
        #   -------------------------------------------------------------------------
        #   Γ; Π; K ⊢ *x : τ₀ ⊣ Γ
        # *x reads a copy of the content, so the content is Copy, and x itself
        # stays usable: Γ is unchanged. The third premise enters at stage 2.
        if k == 'deref':
            x = e[1]
            t = self.lookup(x, G)
            if t[0] not in ('box', 'ref'): raise Reject('shape', f'{x} is not a pointer')
            t0 = t[1] if t[0] == 'box' else t[3]
            if not self.premise(f'Copy({fmt(t0)})', is_copy(t0)):
                raise Reject('shape', f'*{x} is not Copy')
            self.need_readable(x, G, P, K)
            return t0, G

        # --- rule: assignment
        #   Γ(x) = τ₀ or Γ ∋ x : †τ₀     Γ; Π; K \ {x} ⊢ e : τ₀ ⊣ Γ₁     unborrowed(x, F(Γ₁, Π, K \ {x}))
        #   --------------------------------------------------------------------------------------
        #   Γ; Π; K ⊢ x = e : unit ⊣ Γ₁[x : τ₀]
        # Only a variable of owned type can be assigned. The variable may have
        # been moved: Γ₁[x : τ₀] makes it usable again. While e is checked, x is
        # not live, because the assignment overwrites it. The last premise
        # enters at stage 2.
        if k == 'assign':
            x = e[1]
            if not self.premise(f'{x} bound in Γ', x in G):
                raise Reject('shape', f'{x} is unbound')
            if G[x][0][0] == 'ref':
                raise Reject('unsupported', 'assignment to a reference variable is outside mini-Rust')
            if not is_owned(G[x][0]):
                raise Reject('shape', f'{x} is not of owned type')
            t, G1 = self.check(e[2], G, P, K - {x})
            if not self.premise(f'{fmt(t)} ≈ {fmt(G1[x][0])}', shape(t) == shape(G1[x][0])):
                raise Reject('shape', 'assignment type mismatch')
            self.need_unborrowed(x, G1, P, K - {x})
            return UNIT, {**G1, x: (t, False)}

        # --- rule: write through a reference
        #   Γ; Π; K ∪ {x} ⊢ e : τ₀ ⊣ Γ₁     Γ₁(x) = &^Λ mut τ₀
        #   ---------------------------------------------------
        #   Γ; Π; K ⊢ *x = e : unit ⊣ Γ₁
        #
        #   Γ; Π; K ∪ {x} ⊢ e : τ₀ ⊣ Γ₁     Γ₁(x) = Box τ₀     unborrowed(x, F(Γ₁, Π, K))
        #   -------------------------------------------------------------------------
        #   Γ; Π; K ⊢ *x = e : unit ⊣ Γ₁
        # Two rules, one per kind of pointer. While e is checked, x is live:
        # the write that follows uses it. A shared reference has no rule. The
        # permission of the second rule enters at stage 2.
        if k == 'assignd':
            x = e[1]
            t, G1 = self.check(e[2], G, P, K | {x})
            tx = self.lookup(x, G1)
            if tx[0] == 'box':
                if shape(tx[1]) != shape(t): raise Reject('shape', 'assignment type mismatch')
                self.need_unborrowed(x, G1, P, K)
            elif tx[0] == 'ref':
                if shape(tx[3]) != shape(t): raise Reject('shape', 'assignment type mismatch')
                if not self.premise(f'{x} is an exclusive reference', tx[1] == 'mut'):
                    raise Reject('own', f'write through the shared reference {x}')
            else:
                raise Reject('shape', f'{x} is not a pointer')
            return UNIT, G1

        # --- rule: let
        #   Γ; Π; live(e₂, K) \ {x} ⊢ e₁ : τ₁ ⊣ Γ₁
        #   Γ₁ + x : τ₁; Π; K ⊢ e₂ : τ₂ ⊣ Γ₂ + x : _
        #   unborrowed(x, loans(τ₂))
        #   -----------------------------------------
        #   Γ; Π; K ⊢ let x = e₁; e₂ : τ₂ ⊣ Γ₂
        # e₂ is checked in the environment left by e₁, extended with x. The
        # result is the type of e₂, and x leaves the environment: its scope
        # ends. No variable is declared twice. The third premise, on the end
        # of the scope, enters at stage 2; live(e₂, K) enters at stage 3.
        if k == 'let':
            x, e1, e2 = e[1:]
            if x in G: raise Reject('shape', f'{x} is declared twice')
            t1, G1 = self.check(e1, G, P, self.live_before(e2, K) - {x})
            t2, G2 = self.check(e2, {**G1, x: (t1, False)}, P, K)
            self.scope_end(x, t2, G2, P, K)
            return t2, {y: v for y, v in G2.items() if y != x}

        # --- rule: sequence
        #   Γ; Π; live(e₂, K) ⊢ e₁ : τ₁ ⊣ Γ₁     Γ₁; Π; K ⊢ e₂ : τ₂ ⊣ Γ₂
        #   --------------------------------------------------------------
        #   Γ; Π; K ⊢ e₁; e₂ : τ₂ ⊣ Γ₂
        # e₂ is checked in the environment left by e₁; the value of e₁ is dropped.
        if k == 'seq':
            _, G1 = self.check(e[1], G, P, self.live_before(e[2], K))
            return self.check(e[2], G1, P, K)

        # --- rule: block
        #   Γ; Π; K ⊢ e : τ ⊣ Γ′
        #   --------------------------
        #   Γ; Π; K ⊢ { e } : τ ⊣ Γ′
        if k == 'block':
            return self.check(e[1], G, P, K)

        # --- code: no rule
        raise Reject('shape', f'unknown expression {k}')

    # --- rule: function definition (simple typing)
    #   x₁ : τ₁, …, xₙ : τₙ ⊢ e : τ′      τ′ ≈ τ
    #   ---------------------------------------------
    #   ⊢ fn f(x₁ : τ₁, …, xₙ : τₙ) → τ { e }
    # The body is checked once, in the environment of the parameters, and its
    # type is compared with the result type of the signature Σ(f).
    def check_fn(self, name, params, body):
        lts, ps, ret = self.sigs[name]
        if len(params) != len(ps) or len(set(params)) != len(params):
            raise Reject('shape', 'invalid parameter list')
        t, _ = self.check(body, {x: (p, False) for x, p in zip(params, ps)})
        if shape(t) != shape(ret): raise Reject('shape', f'result type mismatch in {name}')
        return t
# --- end
