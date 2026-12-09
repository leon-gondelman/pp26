# Reading the checkers

## Order of reading

1. `syntax.py`: an expression is a tree of tagged tuples. `Let('x', Int(42), Deref('x'))` is the
   tree of `let x = 42; *x`.
2. `types.py`: the types, the predicate `is_copy`, and `loans(τ)`. A reference type is
   `REF(w, Λ, τ₀)`, with `w` equal to `'shr'` or `'mut'` and Λ a set whose members are loans,
   `LOAN('shr', 'x')` or `LOAN('mut', 'x')`, and lifetime parameters, `LT('a')`.
3. The six checkers, in order: simple typing, then stages 1 to 5. Each file opens with its
   judgment and with the program that the checker before it handles wrongly.

| checker | file | blocks to read first |
|---|---|---|
| simple typing | `v0_types.py` | `rule: variable (simple typing)`, then the rules of `infer` |
| stage 1: ownership | `v1_ownership.py` | `premise: bound and not moved`, `rule: copy`, `rule: move` |
| stage 2: borrowing | `v2_borrowing.py` | `definition: loans in force (stage 2)`, `permission: readable`, `permission: unborrowed`, `rule: borrow`, `premise: scope end` |
| stage 3: liveness | `liveness.py`, `v3_liveness.py` | `definition: live variables`, `definition: loans in force (stage 3)`, `rule: call (stage 3)` |
| stage 4: pending values | `v4_temporaries.py` | `definition: loans in force (stage 4)`, `rule: call (stage 4)` |
| stage 5: lifetime parameters | `v5_polymorphism.py` | `rule: call (stage 5)`, `rule: function definition (stage 5)` |

A block begins at a line `# --- kind: name` and runs to the next line that contains `# ---`.
The comment under the marker states the rule; the code under the comment implements it.

The other files: `parser.py` reads the text of a program, `rust.py` translates a program to Rust
for the comparison with rustc, `api.py` serves the playground, `__main__.py` is the command
`python3 -m checkers`.

## Names in the code

| in the rules | in the code |
|---|---|
| Γ, the environment | `G`: a dict from a variable to `(τ, moved)` |
| x : †τ, the variable x has been moved | `G[x] == (τ, True)` |
| Γ′, the environment left by e | the second component of the result of `check` |
| Π, the types of the pending values | `P`: a list of types |
| K, the variables live after e | `K`: a set of names |
| live(e, K), the variables live before e | `live(e, K)` in `liveness.py` |
| F, the loans in force | `self.in_force(G, P, K)`: a set of loans |
| readable(x, F), unborrowed(x, F) | `self.need_readable(x, G, P, K)`, `self.need_unborrowed(x, G, P, K)`: each raises `Reject` when the permission fails |
| Σ, the signatures | `self.sigs`: a dict from a name to (lifetime parameters, parameter types, result type) |
| θ, the instantiation | `theta`: a dict from a lifetime parameter to a set |
| the set Λ of a reference type | `lam(τ)` |
| τ ≈ τ′, equal up to the sets Λ | `shape(τ) == shape(τ′)` |

## From the rules to the code

A stage is a subclass of the checker before it and overrides the methods that its rules change.
The method `infer` of simple typing holds one block per kind of expression, and calls methods
that later stages define: under simple typing, `need_readable`, `need_unborrowed` and `scope_end` check
nothing, `in_force` returns the empty set, `live_before` returns the empty set, and `borrow`
rejects.

The code differs from the rules in form at two places. One method, `check(e, G, P, K)`, serves
the six checkers: a checker whose judgment has no Π or no K receives them and ignores them. And
the code computes F from Γ, Π and K each time a premise needs it, where the rules write F
beside the judgment.

`check` wraps `infer`: it records each judgment and its premises in `self.trace`, from which
the playground draws the derivation tree. The rules are in `infer` and in the methods it calls.
