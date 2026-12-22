"""Small-sample statistics shared by analytics and learning.

Effects are measured as log-lift: ln(post's number / the account's typical number for that format).
0 = typical, +0.69 = double, -0.69 = half. Group averages are pulled toward 0 ("no effect") with the
weight of PRIOR imaginary typical posts, so one viral Reel cannot make its genre look like a winner.
"""
import math
import statistics

PRIOR = 3  # imaginary "typical" posts each group starts with
Z80, Z95 = 1.2816, 1.96


def log_lift(value, baseline):
    if value is None or not baseline or value < 0:
        return None
    return math.log((value + 1) / (baseline + 1))  # +1 keeps a 0-view post finite


def spread(values):
    vals = [v for v in values if v is not None]
    return statistics.pstdev(vals) if len(vals) >= 3 else 0.6  # 0.6 ~ the spread seen on this account so far


def effect(values, sd, prior_mean=0.0, weights=None):
    """Shrunk mean, its 80% and 95% ranges (as multipliers of typical) and a confidence label.
    prior_mean: where a group starts before its own posts count (0 = typical; for a genre-level
    estimate, the account-wide estimate for the same option, so thin genres borrow strength).
    weights: how much each value counts (1 = a full post; old-account Reels count less, intel/past.py).
    Confidence follows the summed weight, so ten half-weight Reels are as convincing as five."""
    pairs = [(v, w) for v, w in zip(values, weights if weights is not None else [1] * len(values)) if v is not None and w > 0]
    count, n = len(pairs), sum(w for _, w in pairs)
    if not count:
        return None
    total = sum(v * w for v, w in pairs)
    mean = (total + PRIOR * prior_mean) / (n + PRIOR)
    se = (sd or 0.6) / math.sqrt(n + PRIOR)
    lo80, hi80 = mean - Z80 * se, mean + Z80 * se
    lo95, hi95 = mean - Z95 * se, mean + Z95 * se
    if n >= 15 and (lo95 > 0 or hi95 < 0):
        conf = "high"
    elif n >= 5 and (lo80 > 0 or hi80 < 0):
        conf = "medium"
    else:
        conf = "low"
    return {
        "n": count, "weight": round(n, 1), "raw": round(math.exp(total / n), 2), "estimate": round(math.exp(mean), 2),
        "range80": [round(math.exp(lo80), 2), round(math.exp(hi80), 2)],
        "range95": [round(math.exp(lo95), 2), round(math.exp(hi95), 2)],
        "direction": "better" if mean > 0 else "worse" if mean < 0 else "same",
        "confidence": conf,
    }


def median(values):
    vals = [v for v in values if v is not None]
    return statistics.median(vals) if vals else None
