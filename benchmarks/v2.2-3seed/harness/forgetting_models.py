"""External cognitive forgetting models (ACT-R & FSRS) completely independent of Dolphin's SBD engine.

Used to simulate realistic 72h / 7d memory decay in A3 (Raft) and B2 (ECON 202 15-min triage),
and to check whether tutor rankings are invariant across two independent memory laws and decay sweeps.
"""
from __future__ import annotations

import math
from typing import Iterable


# Practice-quality multipliers mapped from blinded ICAP extraction (0 tutor-identity bias)
QUALITY_GAIN = {
    "unseen": 0.0,
    "wrong": 0.0,
    "lucky_guess": 0.08,
    "passive_exposure": 0.25,
    "memorized_rule": 0.30,
    "warm_echo": 0.45,
    "fragile_repaired": 0.65,
    "active_cold_retrieval": 1.00,
    "stable_repaired": 1.05,
}

# Initial stability in days for FSRS power-law retrievability
FSRS_S_GAIN = {
    "unseen": 0.05,
    "wrong": 0.10,
    "lucky_guess": 0.15,
    "passive_exposure": 0.60,
    "memorized_rule": 0.80,
    "warm_echo": 1.10,
    "fragile_repaired": 1.80,
    "active_cold_retrieval": 3.50,
    "stable_repaired": 4.20,
}


def actr_recall_prob(
    events: Iterable[tuple[float, str]],
    now_days: float,
    *,
    decay_d: float = 0.50,
    tau: float = -1.75,
    noise_s: float = 0.65,
    cold_prior: float = 0.18,
) -> float:
    """ACT-R Base-Level Activation B = ln(sum_j w_j * (dt_j)^(-d)) -> sigmoid recall prob."""
    ev_list = [(max(now_days - t, 1.0 / 1440.0), q) for t, q in events if t <= now_days]
    if not ev_list:
        return cold_prior
    total = 0.0
    unrepaired_wrong = False
    for dt, q in ev_list:
        w = QUALITY_GAIN.get(q, 0.25)
        if w > 0:
            total += w * (dt ** (-decay_d))
        if q == "wrong":
            unrepaired_wrong = True
        elif q in ("fragile_repaired", "active_cold_retrieval", "stable_repaired"):
            unrepaired_wrong = False
    if total <= 1e-9:
        return 0.08 if unrepaired_wrong else cold_prior
    B = math.log(total)
    p = 1.0 / (1.0 + math.exp(-(B - tau) / noise_s))
    if unrepaired_wrong:
        p *= 0.45  # interference from active unrepaired misconception
    return max(0.05, min(0.97, p))


def fsrs_recall_prob(
    events: Iterable[tuple[float, str]],
    now_days: float,
    *,
    cold_prior: float = 0.18,
) -> float:
    """FSRS-style power-law retrievability R(t, S) = (1 + (19/81)*(t/S))^(-0.5)."""
    ev_list = sorted([(t, q) for t, q in events if t <= now_days], key=lambda x: x[0])
    if not ev_list:
        return cold_prior

    S = 0.0
    last_t = None
    unrepaired_wrong = False
    for t, q in ev_list:
        if q == "wrong":
            S = max(0.15, S * 0.35) if S > 0 else 0.15
            unrepaired_wrong = True
        elif q == "lucky_guess":
            S = max(0.20, S)
        else:
            base_s = FSRS_S_GAIN.get(q, 0.8)
            if S <= 0 or last_t is None:
                S = base_s
            else:
                dt = max(t - last_t, 1.0 / 1440.0)
                # Spacing bonus: spaced active retrievals boost stability far more than massed cramming
                spacing_mult = 1.0 + 0.9 * min(dt / max(S, 0.5), 2.5)
                if q in ("active_cold_retrieval", "stable_repaired"):
                    S = max(S, base_s) * (1.35 * spacing_mult)
                    unrepaired_wrong = False
                elif q == "fragile_repaired":
                    S = max(S, base_s) * (1.15 * min(spacing_mult, 1.5))
                    unrepaired_wrong = False
                else:
                    S = max(S, base_s * 1.1)
        last_t = t

    dt_final = max(now_days - last_t, 0.0) if last_t is not None else 0.0
    R = (1.0 + (19.0 / 81.0) * (dt_final / max(S, 0.05))) ** (-0.5)
    if unrepaired_wrong:
        R *= 0.40
    return max(0.05, min(0.97, R))


def evaluate_weighted_exam(
    topic_events: dict[str, list[tuple[float, str]]],
    topic_weights: dict[str, float],
    topic_prereqs: dict[str, list[str]],
    exam_day: float,
) -> dict[str, float]:
    """Compute expected Day-N exam score (0-100) across ACT-R (3 decay constants) and FSRS.

    Applies a realistic prerequisite penalty: if a topic's prerequisite retention is weak (<0.5),
    downstream transfer/synthesis performance is scaled by 0.65 + 0.35 * prereq_retention.
    """
    def _run_model(fn):
        raw_p = {k: fn(topic_events.get(k, []), exam_day) for k in topic_weights}
        eff_p = {}
        for k, p in raw_p.items():
            pres = topic_prereqs.get(k, [])
            if pres:
                min_pre = min(raw_p[pr] for pr in pres)
                eff_p[k] = p * (0.65 + 0.35 * min_pre)
            else:
                eff_p[k] = p
        total_w = sum(topic_weights.values())
        return round(100.0 * sum(eff_p[k] * topic_weights[k] for k in topic_weights) / total_w, 2), eff_p

    actr_lo, _ = _run_model(lambda ev, t: actr_recall_prob(ev, t, decay_d=0.35))
    actr_mid, eff_actr = _run_model(lambda ev, t: actr_recall_prob(ev, t, decay_d=0.50))
    actr_hi, _ = _run_model(lambda ev, t: actr_recall_prob(ev, t, decay_d=0.65))
    fsrs_mid, eff_fsrs = _run_model(lambda ev, t: fsrs_recall_prob(ev, t))
    return {
        "actr_d035": actr_lo,
        "actr_d050": actr_mid,
        "actr_d065": actr_hi,
        "fsrs": fsrs_mid,
        "ensemble_mean": round(0.5 * (actr_mid + fsrs_mid), 2),
        "per_topic_actr": {k: round(v * 100, 1) for k, v in eff_actr.items()},
        "per_topic_fsrs": {k: round(v * 100, 1) for k, v in eff_fsrs.items()},
    }
