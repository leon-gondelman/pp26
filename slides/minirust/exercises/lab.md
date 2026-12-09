# Lab: the mini-Rust type checker

The lab works on the six checkers (simple typing, then stages 1 to 5), in the folder `minirust`. The file
`checkers/READING.md` gives the order of reading and the names of the code; the page
`index.html` shows each rule followed by its code. All commands run from the folder `minirust`.

```sh
python3 -m tests.regression
python3 -m checkers "let p = Box::new(42); consume(p); *p"
python3 serve.py        # then the address it prints: http://127.0.0.1:8000/playground/index.html
```

The playground edits a mini-Rust program, never the checker. A change to the checker is made in
the Python files; the server is restarted after it.

## Exercise 1: environments under copy and move

Given the program below, predict the verdict of simple typing and of stage 1, then write, for each
use of a variable, the environment before it and the environment after it, with `†` on the
moved variables.

```rust
let a = Box::new(1);
let b = a;
let c = b;
*a
```

Given the same program with `*c` as its last line, predict the two verdicts again and explain
why `*c` leaves `c` usable. Given the program with `1` in place of `Box::new(1)` and `a` in
place of `*a`, explain which rule applies to each variable.

The playground shows Γ before and Γ′ after each judgment (button Derivation of a stage).

## Exercise 2: the premise readable of the rule copy

Given the rule copy in `checkers/v1_ownership.py`, with the call to `need_readable` removed,
write a program that stage 5 accepts after the change and rejects before it. Explain what the
program could do at run time if Rust accepted it. Then predict the verdict of the unchanged
stage 5 on the same program with `&x` in place of `&mut x`, and explain the difference.

The call is restored afterwards: `python3 -m tests.regression` fails while it is missing.

## Exercise 3: pending values

Given stage 3 and the program `let x = 42; both(&mut x, &mut x)`, explain why no live variable
carries the loan of the first argument while the second is checked.

Given a new file `checkers/my_stage4.py` that starts as below, write the two methods that make
the class reject that program and accept `let x = 42; let y = 0; both(&mut x, &mut y)`. The
files of the stages stay unchanged: the wrong verdict of stage 3 is part of the tests.

```python
from .v3_liveness import Checker as Previous
from .types import *
from .liveness import live

class Checker(Previous):
    stage = 4
    def in_force(self, G, P, K): ...
    def arguments(self, args, G, P, K): ...
```

```python
from checkers.my_stage4 import Checker
from checkers.parser import parse
from checkers.types import Reject
from tests.examples import SIGS

for source in ["let x = 42; both(&mut x, &mut x)", "let x = 42; let y = 0; both(&mut x, &mut y)"]:
    try:
        Checker(SIGS).check(parse(source), {})
        print("accepted:", source)
    except Reject as err:
        print("rejected:", source, "--", err.msg)
```

Given the alternative that counts every variable of Γ as live, explain why it does not reject
the first program.

## Exercise 4: instantiation of lifetime parameters

Given the two signatures

```
first      : ∀ρ ρ′. (&{ρ} int, &{ρ′} int) → &{ρ} int
first_same : ∀ρ. (&{ρ} int, &{ρ} int) → &{ρ} int
```

and the program `let x = 42; let r = { let y = 0; first(&x, &y) }; *r`, write the instantiation
θ and the type of the call, then the same for `first_same` in place of `first`. Predict the
verdict of stage 5 on each program and name the premise that fails.

Given the signature of `first` and a body that returns the second parameter, predict the
verdict of the function rule, then check it:

```python
from checkers import STAGES
from checkers.syntax import Var
from tests.examples import SIGS

STAGES[5](SIGS).check_fn("first", ["p", "q"], Var("p"))    # the body p
STAGES[5](SIGS).check_fn("first", ["p", "q"], Var("q"))    # the body q
```

Explain why a caller of `first` never needs the body.

## Exercise 5: a rule for a conditional

Given a new expression `if e₀ { e₁ } else { e₂ }`, where `e₀` has type `int` and both branches
have type `unit`, write a typing rule in the judgment of stage 1, Γ ⊢ e : τ ⊣ Γ′. The rule
states in which environment each branch is checked and which environment the conditional
leaves. Write a program that shows why a variable moved in one branch only cannot be usable
after the conditional. Explain what the rule would also have to say about K at stage 3.

The checker has no conditional: the exercise is on paper.

## Exercise 6: comparison with rustc

Given `python3 -m tests.differential` (it needs rustc), write one more example in
`tests/examples.py`, with the verdict expected of each checker, and run the comparison again.
Given a program that stage 5 rejects and rustc accepts, explain which construct left out of
mini-Rust accounts for the difference. Explain why agreement on every tested program is not a
proof that the rules prevent a use after free.
