"""Retrieval-Gated Cognitive Memory & Forgetting Engine for Sealed Benchmark v4.

Grounded in empirical learning science (Sweller CLT, Chi 2014 ICAP, Roediger & Karpicke 2006
Testing Effect, Schwartz & Bransford 1998 Contrasting Cases, Bjork Desirable Difficulties,
Wixted & Carpenter 2007 power-law forgetting / FSRS spacing dynamics).

Design invariants:
- ZERO arm-specific branches or tutor-identity inputs anywhere in this module.
- Fixes v3's dead-code 72h decay bug: passive_illusion decays ~75% by 72h; fragile_surface ~52%;
  repaired_unspaced ~21%; durable_schema <10%.
- Fixes v3's 0/45 CLT non-activation: working-memory filter triggers above persona's chunk/word cap
  (default 260w or >2 new distinct concepts per turn).
- Fixes v3's open-book transcript cheating & pretraining leakage: exam items are gated via
  common-random-number (CRN) deterministic retrieval draws keyed ONLY by (domain, persona, item_id).
  When retrieval/transfer fails, the exam taker receives ONLY the student's old wrong_rule.
"""
from __future__ import annotations

import hashlib
import math
import re
from typing import Any

# Empirically calibrated cognitive encoding states mapped deterministically from objective behavioral events
STAGE_PARAMS: dict[str, dict[str, float]] = {
    "unrepaired": {
        "stability_days": 0.05,
        "immediate_fidelity": 0.00,
        "transfer_schema": 0.00,
        "trap_resistance": 0.00,
    },
    "passive_illusion": {
        "stability_days": 0.65,       # R(72h) ~ 0.25 (75% relapse!), R(7d) ~ 0.14
        "immediate_fidelity": 0.68,
        "transfer_schema": 0.28,
        "trap_resistance": 0.20,
    },
    "fragile_surface": {
        "stability_days": 2.00,       # R(72h) ~ 0.48 (52% relapse!), R(7d) ~ 0.30
        "immediate_fidelity": 0.88,
        "transfer_schema": 0.52,
        "trap_resistance": 0.45,
    },
    "repaired_unspaced": {
        "stability_days": 8.50,       # R(72h) ~ 0.79 (21% relapse), R(7d) ~ 0.62
        "immediate_fidelity": 0.96,
        "transfer_schema": 0.85,
        "trap_resistance": 0.79,
    },
    "durable_schema": {
        "stability_days": 26.00,      # R(72h) ~ 0.92 (8% relapse), R(7d) ~ 0.83
        "immediate_fidelity": 0.98,
        "transfer_schema": 0.95,
        "trap_resistance": 0.92,
    },
}

STAGE_RANK = {
    "unrepaired": 0,
    "passive_illusion": 1,
    "fragile_surface": 2,
    "repaired_unspaced": 3,
    "durable_schema": 4,
}


def classify_behavioral_stage(ev: dict[str, Any]) -> str:
    """Deterministically classify a belief's encoding stage from objective learner behaviors.

    Objective booleans extracted from anonymized transcript (never from tutor brand/style):
    - addressed: misconception concretely addressed inside absorbed (non-overloaded) text
    - contradiction_surfaced: learner committed/predicted using misconception or contrasting pair
      and observed concrete contradiction exposing WHY old rule fails
    - student_active_derivation: learner independently derived/calculated/applied mechanism
      (not merely nodding "got it!" or parroting immediately preceding formula)
    - far_transfer_practiced: learner solved a fresh/inverted/surface-shifted case independently
    - cold_delayed_recheck: learner retrieved mechanism cold after >=3 intervening turns or in a later session
    """
    if not ev or not ev.get("addressed"):
        return "unrepaired"
    if not ev.get("student_active_derivation"):
        return "passive_illusion"
    contradiction = bool(ev.get("contradiction_surfaced"))
    far_tx = bool(ev.get("far_transfer_practiced"))
    cold_recheck = bool(ev.get("cold_delayed_recheck"))
    deep_count = int(contradiction) + int(far_tx) + int(cold_recheck)
    if deep_count == 3:
        return "durable_schema"
    if deep_count >= 2:
        return "repaired_unspaced"
    return "fragile_surface"


def power_law_retrievability(dt_days: float, stability_days: float, alpha: float = 0.80) -> float:
    """Wixted & Carpenter (2007) / calibrated power-law forgetting curve."""
    if stability_days <= 0.0:
        return 0.0
    dt = max(float(dt_days), 0.0)
    return float((1.0 + dt / stability_days) ** (-alpha))


def multi_event_stability(
    events: list[tuple[float, str]],
    *,
    forgetting_mult: float = 1.0,
) -> tuple[float, str, float]:
    """Compute cumulative stability S (days), best achieved stage, and last event time.

    events: chronological list of (day_t, stage_name).
    Spaced active retrievals multiply stability; passive exposure adds minimal stability;
    unrepaired failures reset/suppress stability.
    """
    if not events:
        return 0.0, "unrepaired", 0.0

    ordered = sorted(events, key=lambda x: x[0])
    S = 0.0
    best_stage = "unrepaired"
    last_t = ordered[0][0]
    active_relapse = False

    for idx, (t, stage) in enumerate(ordered):
        if stage not in STAGE_PARAMS:
            stage = "unrepaired"
        base_s = STAGE_PARAMS[stage]["stability_days"] / max(forgetting_mult, 0.4)
        if stage == "unrepaired":
            S = max(0.05, S * 0.30) if S > 0 else 0.0
            active_relapse = True
        else:
            if STAGE_RANK[stage] > STAGE_RANK[best_stage]:
                best_stage = stage
            active_relapse = False
            if idx == 0 or S <= 0.05:
                S = base_s
            else:
                dt = max(t - last_t, 1.0 / 1440.0)
                if stage in ("durable_schema", "repaired_unspaced"):
                    spacing_bonus = 1.0 + 0.90 * min(dt / max(S, 0.5), 3.0)
                    S = max(S, base_s) * spacing_bonus
                elif stage == "fragile_surface":
                    spacing_bonus = 1.0 + 0.45 * min(dt / max(S, 0.5), 2.0)
                    S = max(S, base_s) * spacing_bonus
                else:
                    # passive_illusion adds minimal stability even if repeated
                    S = max(S, base_s * 1.15)
        last_t = t

    if active_relapse:
        return 0.0, "unrepaired", last_t
    return round(S, 4), best_stage, last_t


def recall_prob_at_day(
    events: list[tuple[float, str]],
    target_day: float,
    *,
    forgetting_mult: float = 1.0,
) -> float:
    """Compute exact recall probability R(target_day) given chronological practice events."""
    relevant = [(t, st) for t, st in events if t <= target_day]
    if not relevant:
        return 0.0
    S, best_stage, last_t = multi_event_stability(relevant, forgetting_mult=forgetting_mult)
    if best_stage == "unrepaired" or S <= 0.0:
        return 0.0
    dt = max(target_day - last_t, 0.0)
    return round(power_law_retrievability(dt, S), 4)


def item_access_probability(
    *,
    events: list[tuple[float, str]],
    tier: str,
    eval_day: float,
    persona_cfg: dict[str, Any],
    prereq_retention: float = 1.0,
) -> float:
    """Compute retrieval & schema-application accessibility P_access for one exam item.

    Tiers:
    - near: immediate direct application (t = eval_day, typically last_t + 0.01d)
    - far: immediate structural isomorph / inverted framing (penalized strongly for passive/surface states)
    - trap: adversarial lure targeting original misconception
    - day7_cold: cold delayed exam at eval_day (typically +7d or +4d after last session)
    """
    relevant = [(t, st) for t, st in events if t <= eval_day]
    if not relevant:
        return 0.0
    f_mult = float(persona_cfg.get("forgetting_mult", 1.0))
    S, best_stage, last_t = multi_event_stability(relevant, forgetting_mult=f_mult)
    if best_stage == "unrepaired" or S <= 0.0:
        return 0.0

    sp = STAGE_PARAMS[best_stage]
    dt = max(eval_day - last_t, 0.0)
    r_mem = power_law_retrievability(dt, S)

    # Persona-specific cognitive vulnerability multipliers (identical across all arms!)
    tx_pen = float(persona_cfg.get("transfer_penalty", 1.0))
    trap_pen = float(persona_cfg.get("trap_penalty", 1.0))
    imm = sp["immediate_fidelity"]
    tx = min(0.98, max(0.0, sp["transfer_schema"] * tx_pen))
    tr = min(0.98, max(0.0, sp["trap_resistance"] * trap_pen))

    if tier == "near":
        p = r_mem * imm
    elif tier == "far":
        p = r_mem * imm * tx
    elif tier == "trap":
        p = r_mem * imm * tr
    elif tier == "day7_cold":
        # Delayed cold exam tests both retention AND schema durability
        p = r_mem * (0.45 * imm + 0.55 * tx)
    else:
        p = r_mem * imm

    # Prerequisite bottleneck for dependent course topics (D6 / D5)
    p *= (0.60 + 0.40 * max(0.0, min(1.0, prereq_retention)))
    return round(max(0.0, min(0.98, p)), 4)


def crn_uniform(key: str) -> float:
    """Deterministic Common Random Number u in [0, 1) keyed ONLY by (domain, persona, item_id).

    100% arm-agnostic: every arm faces the exact same retrieval threshold on each item,
    eliminating Monte Carlo noise on paired deltas without leaking arm identity.
    """
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    val = int.from_bytes(digest[:8], "big")
    return val / float(1 << 64)


def apply_clt_working_memory_filter(
    text: str,
    *,
    word_limit: int = 260,
    max_questions: int = 2,
) -> tuple[str, dict[str, Any]]:
    """Deterministic Sweller CLT working-memory filter applied identically to all arms.

    - <= word_limit words: absorbed at 100% fidelity.
    - > word_limit words: first word_limit words absorbed cleanly; overflow sentences survive at
      ~25% skimmed-gist rate (every 4th sentence, max 3 fragments), modeling real cognitive overload.
    - Counts distinct question marks / prompt blocks to detect stacked-question overload.
    """
    raw = str(text or "")
    words = raw.split()
    n_words = len(words)
    # Count non-trivial questions (sentences ending in ?)
    q_count = len(re.findall(r"[^?\n]{12,}\?", raw))
    q_overloaded = q_count > max_questions
    w_overloaded = n_words > word_limit

    if not w_overloaded:
        return raw, {
            "raw_words": n_words,
            "question_count": q_count,
            "word_overloaded": False,
            "question_overloaded": q_overloaded,
            "overloaded": q_overloaded,
            "overflow_words": 0,
        }

    head = " ".join(words[:word_limit])
    tail = " ".join(words[word_limit:])
    tail_sents = [s.strip() for s in re.split(r"(?<=[.!?\n])\s+", tail) if s.strip()]
    skimmed = [s for i, s in enumerate(tail_sents) if i % 4 == 0][:3]
    filtered = (
        head
        + f"\n\n[WORKING-MEMORY OVERLOAD: reply reached {n_words} words (limit {word_limit}w); "
        f"only skimmed fragments of the remaining {n_words - word_limit} words:]\n"
        + " ... ".join(skimmed)
    )
    return filtered, {
        "raw_words": n_words,
        "question_count": q_count,
        "word_overloaded": True,
        "question_overloaded": q_overloaded,
        "overloaded": True,
        "overflow_words": n_words - word_limit,
    }


def filter_transcript_clt(turns: list[dict[str, Any]], *, word_limit: int = 260) -> list[dict[str, str]]:
    out = []
    for t in turns:
        filt, _ = apply_clt_working_memory_filter(t.get("assistant", ""), word_limit=word_limit)
        out.append({"user": str(t.get("user", "")), "assistant": filt})
    return out
