"""Feature-wise recent-activity interactions without discarding observed history."""
from __future__ import annotations

import math

from reddit_sna.evaluation.temporal_protocol import FIELDS

BASE_FIELDS = tuple(FIELDS["dynamic"])
STATIC_FIELDS = tuple(FIELDS["static"])
OBSERVATION_FIELDS = ("past_window_fraction", "context_history_missing", "previous_reply_missing")
INTERACTION_BASES = ("returning_member_fraction", "past_active_month_fraction",
                     "record_log_growth", "reply_log_growth")
INTERACTION_FIELDS = tuple("recent_activity_absent_x_" + name for name in INTERACTION_BASES)
EXTENDED_FIELDS = BASE_FIELDS + INTERACTION_FIELDS


def extend_history(row):
    """Keep original values and add exactly four cutoff-safe numeric products.

    The flag denotes absent activity in either of two adjacent months. It is
    not proof that every older historical aggregate is missing. Metadata and
    labels are preserved but never used to calculate the four products.
    """
    raw_gate = row.get("context_history_missing")
    if isinstance(raw_gate, bool):
        raise ValueError("history gate must be numeric 0 or 1")
    try:
        values = {name: float(row[name]) for name in BASE_FIELDS}
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("all original finite feature fields are required") from error
    if not all(math.isfinite(v) for v in values.values()):
        raise ValueError("nonfinite feature")
    gate = values["context_history_missing"]
    if gate not in (0., 1.):
        raise ValueError("history gate must be numeric 0 or 1")
    return {**row, **dict(zip(INTERACTION_FIELDS,
                             (gate * values[name] for name in INTERACTION_BASES)))}
