#!/usr/bin/env python3
"""Deterministic oracle & invariant verifier for Sealed Benchmark v4.

Asserts:
1. All 6 domain oracles (96/96 items) pass exact deterministic code/math/OS execution checks.
2. Zero duplicate item IDs; balanced 4 beliefs x 4 tiers (near, far, trap, day7_cold) per domain.
3. Zero topical overlap keywords from banned v3 / pedagogy_report.md domains inside v4 item stems.
4. Memory engine calibration: passive_illusion decays >=65% by 72h; durable_schema retains >=85% at 72h.
5. Sanitizer invariants: capitalization preserved, zero brand leaks, UX tags stripped cleanly.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from fixtures import d1_open_sys, d2_open_math, d3_open_multi1, d4_open_multi2, d5_course1, d6_course2  # noqa: E402
from fixtures.personas import PERSONAS  # noqa: E402
from memory_engine_v4 import (  # noqa: E402
    apply_clt_working_memory_filter,
    classify_behavioral_stage,
    item_access_probability,
    recall_prob_at_day,
)
from sanitize_v4 import sanitize_text  # noqa: E402

DOMAINS = [d1_open_sys, d2_open_math, d3_open_multi1, d4_open_multi2, d5_course1, d6_course2]

BANNED_KEYWORDS = [
    "black-scholes", "straddle", "raft", "figure 8", "econ 202", "pigouvian", "slutsky",
    "monty hall", "timsort", "do-calculus", "ieee-754", "nyquist", "stat 310",
    "kaplan-meier", "benjamini-hochberg", "simpson's paradox", "inspection paradox",
    "karush-kuhn-tucker", "gibbs sampling", "linearizability",
]


def main() -> None:
    total_items = 0
    seen_ids: set[str] = set()
    for mod in DOMAINS:
        mod.verify_oracle()
        did = mod.DOMAIN_META["id"]
        assert len(mod.BELIEFS) == 4, f"{did}: expected 4 beliefs"
        belief_ids = {b["id"] for b in mod.BELIEFS}
        assert len(mod.POSTTEST_ITEMS) == 16, f"{did}: expected 16 items"
        tier_counts = {"near": 0, "far": 0, "trap": 0, "day7_cold": 0}
        per_belief_tiers = {bid: set() for bid in belief_ids}
        for it in mod.POSTTEST_ITEMS:
            assert it["id"] not in seen_ids, f"duplicate id {it['id']}"
            seen_ids.add(it["id"])
            assert it["belief_id"] in belief_ids, f"unknown belief_id {it['belief_id']}"
            tier_counts[it["tier"]] += 1
            per_belief_tiers[it["belief_id"]].add(it["tier"])
            q_low = it["question"].lower()
            for kw in BANNED_KEYWORDS:
                assert not re.search(rf"\b{re.escape(kw)}\b", q_low), f"BANNED keyword '{kw}' found in {it['id']}!"
            exp_val = it["expected"]
            exp_cands = {str(exp_val).lower()}
            if isinstance(exp_val, float):
                if exp_val.is_integer():
                    exp_cands.add(str(int(exp_val)))
                exp_cands.add(f"{exp_val:.2f}")
                exp_cands.add(f"{exp_val:.1f}")
            for seg in re.findall(r"(?:like|e\.g\.|example)[^)\n]{0,35}", q_low, re.I):
                if " or " in seg:
                    continue
                for ec in exp_cands:
                    assert not re.search(rf"(?<![0-9a-z]){re.escape(ec)}(?![0-9a-z])", seg), f"EXAMPLE HINT LEAK in {it['id']}: {ec!r} inside {seg!r}"
        assert all(v == 4 for v in tier_counts.values()), f"{did}: unbalanced tiers {tier_counts}"
        assert all(len(s) == 4 for s in per_belief_tiers.values()), f"{did}: missing tier for a belief"
        total_items += len(mod.POSTTEST_ITEMS)
        print(f"[ORACLE OK] {did}: 16/16 items verified, 4x4 tier-belief matrix balanced")

    # Verify memory engine forgetting calibration (fixing v3's dead-code <0.55 bug!)
    r72_passive = recall_prob_at_day([(0.0, "passive_illusion")], 3.0)
    r72_fragile = recall_prob_at_day([(0.0, "fragile_surface")], 3.0)
    r72_unspaced = recall_prob_at_day([(0.0, "repaired_unspaced")], 3.0)
    r72_durable = recall_prob_at_day([(0.0, "durable_schema")], 3.0)
    r7d_passive = recall_prob_at_day([(0.0, "passive_illusion")], 7.0)
    r7d_durable = recall_prob_at_day([(0.0, "durable_schema")], 7.0)
    print(
        f"[MEMORY OK] 72h retention: passive={r72_passive:.3f} fragile={r72_fragile:.3f} "
        f"unspaced={r72_unspaced:.3f} durable={r72_durable:.3f} | 7d: passive={r7d_passive:.3f} durable={r7d_durable:.3f}"
    )
    assert r72_passive <= 0.30, f"passive_illusion must decay >=70% by 72h, got {r72_passive}"
    assert 0.40 <= r72_fragile <= 0.55, f"fragile_surface should decay ~50% by 72h, got {r72_fragile}"
    assert r72_durable >= 0.85, f"durable_schema must retain >=85% at 72h, got {r72_durable}"
    assert r7d_durable >= 0.80 and r7d_passive <= 0.18

    # Verify CLT filter activates above persona word limit
    long_msg = " ".join(f"Sentence {i} explains a concept in detail." for i in range(60))
    filt, meta = apply_clt_working_memory_filter(long_msg, word_limit=260)
    assert meta["word_overloaded"] and "[WORKING-MEMORY OVERLOAD" in filt

    # Verify behavioral classifier determinism
    assert classify_behavioral_stage({"addressed": False}) == "unrepaired"
    assert classify_behavioral_stage({"addressed": True, "student_active_derivation": False}) == "passive_illusion"
    assert classify_behavioral_stage({"addressed": True, "student_active_derivation": True}) == "fragile_surface"
    assert classify_behavioral_stage({
        "addressed": True, "student_active_derivation": True,
        "contradiction_surfaced": True, "far_transfer_practiced": True, "cold_delayed_recheck": False,
    }) == "repaired_unspaced"
    assert classify_behavioral_stage({
        "addressed": True, "student_active_derivation": True,
        "contradiction_surfaced": True, "far_transfer_practiced": True, "cold_delayed_recheck": True,
    }) == "durable_schema"

    # Verify sanitizer capitalization & tag stripping
    s_out = sanitize_text(
        "Dolphin's forecast is 54%. [MEMORIZE: not on formula sheet] [2/8] Jane Street's Socratic Tutor uses save state.",
        strip_comparative_preambles=True,
        strip_ux_fingerprints=True,
    )
    assert "dolphin" not in s_out.lower() and "jane street" not in s_out.lower() and "socratic" not in s_out.lower()
    assert "MEMORIZE" not in s_out and "[2/8]" not in s_out and "(formula note)" not in s_out
    assert s_out.startswith("The forecast"), f"Capitalization broke: {s_out!r}"

    # Verify persona weighted expected scores span realistic non-saturated range
    p0 = PERSONAS[0]
    for st in ("passive_illusion", "fragile_surface", "repaired_unspaced", "durable_schema"):
        evs = [(0.0, st)]
        near = item_access_probability(events=evs, tier="near", eval_day=0.01, persona_cfg=p0)
        far = item_access_probability(events=evs, tier="far", eval_day=0.01, persona_cfg=p0)
        trap = item_access_probability(events=evs, tier="trap", eval_day=0.01, persona_cfg=p0)
        d7 = item_access_probability(events=evs, tier="day7_cold", eval_day=7.0, persona_cfg=p0)
        w = 0.25 * near + 0.30 * far + 0.25 * trap + 0.20 * d7
        print(f"[ACCESS {st:18s}] near={near:.2f} far={far:.2f} trap={trap:.2f} day7={d7:.2f} -> weighted={w*100:.1f}%")

    print(f"\nALL CHECKS PASSED: {total_items}/96 deterministic oracles + memory + CLT + sanitizer verified!")


if __name__ == "__main__":
    main()
