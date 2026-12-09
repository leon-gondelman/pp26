"""The six checkers of mini-Rust: STAGES[0] is the Checker class of simple typing,
STAGES[n] for n from 1 to 5 the Checker class of stage n."""
from . import v0_types, v1_ownership, v2_borrowing, v3_liveness, v4_temporaries, v5_polymorphism

STAGES = [m.Checker for m in (v0_types, v1_ownership, v2_borrowing,
                              v3_liveness, v4_temporaries, v5_polymorphism)]
STAGE_NAMES = ['simple typing', 'ownership', 'borrowing', 'liveness',
               'pending values', 'lifetime parameters']

def stage_label(n):
    """The name of a checker as the lecture writes it: simple typing, stage 1, ..., stage 5."""
    return 'simple typing' if n == 0 else f'stage {n}'
