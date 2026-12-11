"""Run the selected gate while skipping unnecessary swapped-layout checks."""
from .method import decide


def lazy_gate(candidate, original, check_swapped):
    """Return the final decision and whether the swapped verifier was called."""
    first, reason = decide(candidate, [original])
    if reason != "accepted":
        return (candidate, reason), False
    return decide(candidate, [original, check_swapped()]), True
