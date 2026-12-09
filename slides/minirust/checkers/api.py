"""One entry point for the playground: the local server and the Python of the browser both call check_request."""
from . import STAGES
from .parser import parse
from .types import Reject, fmt
from tests.examples import SIGS

VERDICT = {'own': 'R', 'shape': 'S', 'unsupported': 'U'}

# q is {'stage': n, 'source': text}. The answer holds the verdict (A accepted,
# R rejected by a premise on ownership or loans, S rejected by the types or the
# syntax, U no rule at this stage), a message, and the derivation record.
def check_request(q):
    try:
        n = int(q['stage']); source = q['source']
        if not 0 <= n <= 5 or len(source) > 20000: raise ValueError('invalid request')
        checker = STAGES[n](SIGS)
        e = parse(source)
        try:
            t, _ = checker.check(e, {})
            return {'verdict': 'A', 'message': 'accepted, with type ' + fmt(t), 'trace': checker.trace}
        except Reject as err:
            return {'verdict': VERDICT[err.kind], 'message': err.msg, 'trace': checker.trace}
    except (ValueError, KeyError, TypeError, RecursionError) as err:
        return {'verdict': 'S', 'message': str(err), 'trace': []}
