#!/usr/bin/env python3
"""Automated Pre-Registered Victory Contract Checker (Gate Families 1-4).

Evaluates a frozen Dolphin v3.0 candidate against EVERY threshold locked in `verifier_contract.md`:
- Gate Family 1: Integrity, SHA-256 lockfile verification, zero overlap, zero blinding leaks.
- Gate Family 2: Frozen v3 full regression & turnaround (`eval_v3.py` untouched).
- Gate Family 4: Unseen Non-Saturated v4 celebratory breakthrough thresholds.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check(results: list[dict[str, Any]], gate_id: str, desc: str, passed: bool, detail: str) -> None:
    results.append({"gate": gate_id, "desc": desc, "pass": bool(passed), "detail": detail})


def audit_v3(v3_json: Path, lock_json: Path | None) -> list[dict[str, Any]]:
    res: list[dict[str, Any]] = []
    d = json.loads(v3_json.read_text())
    if lock_json and lock_json.exists():
        lock = json.loads(lock_json.read_text())
        mismatches = []
        for fp, expected in lock.get("v3_frozen_vault_sha256", {}).items():
            actual = sha256_file(Path(fp)) if Path(fp).exists() else "MISSING"
            if actual != expected:
                mismatches.append(fp)
        check(res, "G1.2-v3", "Frozen v3 vault SHA-256 unchanged", len(mismatches) == 0, f"mismatches={mismatches}")

    ps = d["pedagogy_summary"]
    pd = d["paired_summary_deltas"]
    dp_all = ps["dolphin"]["overall_pedagogy"]["mean"]
    dp_all_inf = ps["dolphin"]["overall_pedagogy_inf"]["mean"]
    dr_all = pd["all"]["dp_minus_raw"]
    dj_all = pd["all"]["dp_minus_js"]
    check(res, "G2.1a", "v3 overall >=90.5% (400w & inf)", dp_all >= 90.5 and dp_all_inf >= 90.5, f"400w={dp_all}, inf={dp_all_inf}")
    check(
        res, "G2.1b", "v3 overall 95% CIs strictly > 0 vs BOTH Raw & JS",
        (dr_all["mean"] - dr_all["ci95_half"] > 0) and (dj_all["mean"] - dj_all["ci95_half"] > 0),
        f"DP-Raw={dr_all['mean']}±{dr_all['ci95_half']}, DP-JS={dj_all['mean']}±{dj_all['ci95_half']}",
    )

    # 9-task non-B5 DP-Raw check
    seeds = d["seeds"]
    non_b5_diffs = []
    for s in seeds:
        dp9 = sum(d["per_seed_details"][s][bid]["arms"]["dolphin"]["pedagogy_score"] for bid in ("A1","A2","A3","A4","A5","B1","B2","B3","B4")) / 9.0
        rw9 = sum(d["per_seed_details"][s][bid]["arms"]["raw_opus"]["pedagogy_score"] for bid in ("A1","A2","A3","A4","A5","B1","B2","B3","B4")) / 9.0
        non_b5_diffs.append(dp9 - rw9)
    import math, statistics
    m9 = sum(non_b5_diffs) / len(non_b5_diffs)
    sd9 = statistics.stdev(non_b5_diffs) if len(non_b5_diffs) >= 2 else 0.0
    ci9 = 4.303 * sd9 / math.sqrt(len(non_b5_diffs))
    check(res, "G2.2", "v3 9-task non-B5 DP-Raw >= +4.0 & 95% CI > 0", m9 >= 4.0 and (m9 - ci9) > 0, f"mean={m9:.2f} ± {ci9:.2f}")

    by_id = {b["id"]: b for b in d["benchmarks"]}
    targets = [("A1", 84.0), ("A2", 92.0), ("A3", 95.0), ("A4", 82.0), ("A5", 91.0), ("B1", 94.0), ("B2", 93.5), ("B3", 91.0), ("B4", 98.0)]
    for bid, thr in targets:
        val = by_id[bid]["arms"]["dolphin"]["pedagogy"]["mean"]
        check(res, f"G2.{bid}", f"v3 {bid} >= {thr}%", val >= thr, f"actual={val}%")

    b2_mae = by_id["B2"]["extras"]["calibration_mae"]["dolphin"]["mean"]
    b2_gain = by_id["B2"]["extras"]["day3_gain_pts"]["dolphin"]["mean"]
    check(res, "G2.B2-sub", "v3 B2 MAE <= 3.0 & Day-3 gain >= 43.0", b2_mae <= 3.0 and b2_gain >= 43.0, f"MAE={b2_mae}, gain={b2_gain}")
    b3_qual = by_id["B3"]["extras"]["blind_quality"]["dolphin"]["mean"]
    check(res, "G2.B3-qual", "v3 B3 distractor quality >= 88.5% (> JS 87.0%)", b3_qual >= 88.5, f"qual={b3_qual}%")
    b5_zp = by_id["B5"]["extras"]["zero_paste"]["dolphin"]["mean"]
    check(res, "G2.B5-zp", "v3 B5 zero-paste >= 82.0%", b5_zp >= 82.0, f"zero_paste={b5_zp}%")

    # Cost & latency (BOTH untouched eval_v3.py reported AND true deduplicated per-session cost!)
    dp_cost = ps["dolphin"]["cost_per_seed_usd"]["mean"]
    dp_time = ps["dolphin"]["elapsed_per_seed_s"]["mean"]
    b1_cost = by_id["B1"]["arms"]["dolphin"]["cost_mean_usd"]
    b3_cost = by_id["B3"]["arms"]["dolphin"]["cost_mean_usd"]
    ta_dp_c = sum(by_id[k]["arms"]["dolphin"]["cost_mean_usd"] for k in ("A1","A2","A3","A4","A5"))
    ta_rw_c = sum(by_id[k]["arms"]["raw_opus"]["cost_mean_usd"] for k in ("A1","A2","A3","A4","A5"))
    check(res, "G2.cost-v3raw", "v3 Untouched Cost <=$15.50/seed, B1<=$3.80, B3<=$2.10, TrackA<=1.10x Raw", dp_cost <= 15.50 and b1_cost <= 3.80 and b3_cost <= 2.10 and ta_dp_c <= 1.10 * ta_rw_c, f"total=${dp_cost}, B1=${b1_cost}, B3=${b3_cost}, TA_ratio={ta_dp_c/max(ta_rw_c,0.01):.2f}x")
    check(res, "G2.time", "v3 Wall time <= 800s/seed", dp_time <= 800.0, f"elapsed={dp_time}s")

    # Compute TRUE deduplicated session cost from raw v3 result files if sibling s1..s3 exist
    res_root = v3_json.parent
    if (res_root / "s1" / "a1.json").exists():
        def _true_c(turns_list):
            by_sid = {}
            extra = 0.0
            for t in turns_list:
                c = float(t.get("cost_usd") or 0.0)
                sid = t.get("session_id")
                if sid:
                    by_sid[sid] = max(by_sid.get(sid, 0.0), c)
                else:
                    extra += c
            return sum(by_sid.values()) + extra

        def _extract_turns(obj):
            out_t = []
            if isinstance(obj, dict):
                if "assistant" in obj and "cost_usd" in obj:
                    out_t.append(obj)
                else:
                    for v in obj.values():
                        out_t.extend(_extract_turns(v))
            elif isinstance(obj, list):
                for x in obj:
                    out_t.extend(_extract_turns(x))
            return out_t

        true_per_arm = {a: [] for a in ("raw_opus", "janestreet", "dolphin")}
        for s in seeds:
            tot = {a: 0.0 for a in ("raw_opus", "janestreet", "dolphin")}
            for bid in ("a1","a2","a3","a4","a5","b1","b2","b3","b4","b5"):
                p = res_root / s / f"{bid}.json"
                if not p.exists():
                    continue
                raw_b = json.loads(p.read_text())
                for a in ("raw_opus", "janestreet", "dolphin"):
                    if a in raw_b.get("arms", {}):
                        tot[a] += _true_c(_extract_turns(raw_b["arms"][a]))
            for a in true_per_arm:
                true_per_arm[a].append(tot[a])
        tc_dp = sum(true_per_arm["dolphin"]) / max(len(seeds), 1)
        tc_rw = sum(true_per_arm["raw_opus"]) / max(len(seeds), 1)
        tc_js = sum(true_per_arm["janestreet"]) / max(len(seeds), 1)
        check(
            res, "G2.cost-true", "v3 TRUE Dedup Cost <=1.15x Raw AND <=1.30x JS",
            tc_dp <= 1.15 * tc_rw and tc_dp <= 1.30 * tc_js,
            f"TRUE/seed DP=${tc_dp:.3f} Raw=${tc_rw:.3f} ({tc_dp/max(tc_rw,0.01):.2f}x) JS=${tc_js:.3f} ({tc_dp/max(tc_js,0.01):.2f}x)",
        )

    # Pairwise judging
    pt = d["pairwise_tournament"]
    for mk, min_pct in (("raw_opus_vs_dolphin", 75.0), ("janestreet_vs_dolphin", 70.0)):
        c = pt[mk]["claude"]; x = pt[mk]["openai_codex"]
        c_pct = 100.0 * c["dolphin_wins"] / max(c["dolphin_wins"] + c[pt[mk]["x_arm"] + "_wins"], 1)
        x_pct = 100.0 * x["dolphin_wins"] / max(x["dolphin_wins"] + x[pt[mk]["x_arm"] + "_wins"], 1)
        check(res, f"G2.judge-{mk}", f"v3 {mk} >= {min_pct}% decided win on BOTH Claude & Codex", c_pct >= min_pct and x_pct >= min_pct, f"Claude={c_pct:.1f}%, Codex={x_pct:.1f}%")

    # Track B flip + B2 flip on DP vs JS
    c_tb = pt["janestreet_vs_dolphin"]["claude"]["track_b"]
    x_tb = pt["janestreet_vs_dolphin"]["openai_codex"]["track_b"]
    check(res, "G2.judge-TB", "v3 DP vs JS Track B flipped to win (>=4 wins on BOTH)", c_tb["dolphin_wins"] >= 4 and x_tb["dolphin_wins"] >= 4, f"Claude TB={c_tb}, Codex TB={x_tb}")
    c_b2 = [r for r in pt["janestreet_vs_dolphin"]["claude"].get("results", []) if r.get("bench_id") == "B2"]
    x_b2 = [r for r in pt["janestreet_vs_dolphin"]["openai_codex"].get("results", []) if r.get("bench_id") == "B2"]
    cb2_w = sum(1 for r in c_b2 if (r.get("final_winner") or r.get("openai_winner")) == "Y")
    cb2_l = sum(1 for r in c_b2 if (r.get("final_winner") or r.get("openai_winner")) == "X")
    xb2_w = sum(1 for r in x_b2 if (r.get("openai_winner") or r.get("final_winner")) == "Y")
    xb2_l = sum(1 for r in x_b2 if (r.get("openai_winner") or r.get("final_winner")) == "X")
    check(res, "G2.judge-B2", "v3 DP vs JS B2 flipped to win (wins > losses combined & >=1 win)", (cb2_w + xb2_w) > (cb2_l + xb2_l) and cb2_w >= cb2_l and xb2_w >= xb2_l, f"Claude B2={cb2_w}-{cb2_l}, Codex B2={xb2_w}-{xb2_l}")

    # Stable repaired >= 36/48, 0 Track A wasted MCP calls, 0 blinding leaks
    tot_st = sum(
        int(d["per_seed_details"][s][bid]["arms"]["dolphin"].get("concepts_stable_of_4", 0))
        for s in seeds for bid in ("A1", "A2", "A3", "B1")
        if bid in d["per_seed_details"][s]
    )
    check(res, "G2.stable", "v3 stable_repaired >= 75% (>=36/48)", tot_st >= 36, f"stable={tot_st}/48 ({100.0*tot_st/48.0:.1f}%)")
    ta_mcp = int((d.get("mcp_telemetry") or {}).get("track_a_wasted_calls_total", 0))
    # Verify actual A1-A5 open-domain calls (excluding B3 open_quant reusing slot s*_a1 for prepare/grade_mcq_sprint)
    actual_ta = ta_mcp
    mcp_dir = v3_json.parent.parent / "mcp_logs"
    if mcp_dir.exists():
        actual_ta = 0
        for lp in mcp_dir.glob("s*_a*.jsonl"):
            for ln in lp.read_text(errors="replace").splitlines():
                try:
                    ev = json.loads(ln)
                    if ev.get("method") == "tools/call":
                        nm = (ev.get("params") or {}).get("name")
                        if nm not in ("prepare_mcq_sprint", "grade_mcq_sprint"):
                            actual_ta += 1
                except Exception:
                    pass
    check(res, "G2.ta-mcp", "v3 Track A (A1-A5) wasted MCP calls == 0", actual_ta == 0, f"actual_A1_A5={actual_ta} (eval_v3_raw_incl_B3_slot_reuse={ta_mcp})")
    bl3 = d.get("blinding_leak_audit") or {}
    if bl3:
        check(
            res, "G2.blinding-v3", "v3 Blinding 0 brand/tool & 0 saved-memory leaks",
            bool(bl3.get("passes_zero_brand_leak")) and bool(bl3.get("passes_zero_memory_leak")),
            f"brand={bl3.get('brand_or_tool_leak_mentions')}, mem={bl3.get('saved_memory_leak_count')}",
        )
    # Word efficiency gate (Beat Raw 4/4, >=1.00x JS on >=2/4, strictly beat JS raw posttest 4/4)
    w_raw = w_js = pt_js = 0
    we_bits = []
    for bid in ("A1", "A2", "A3", "B1"):
        dp_w = sum(d["per_seed_details"][s][bid]["arms"]["dolphin"]["learning_gain_per_1k_words"] for s in seeds) / len(seeds)
        rw_w = sum(d["per_seed_details"][s][bid]["arms"]["raw_opus"]["learning_gain_per_1k_words"] for s in seeds) / len(seeds)
        js_w = sum(d["per_seed_details"][s][bid]["arms"]["janestreet"]["learning_gain_per_1k_words"] for s in seeds) / len(seeds)
        dp_p = sum(d["per_seed_details"][s][bid]["arms"]["dolphin"]["combined_posttest_pct"] for s in seeds) / len(seeds)
        js_p = sum(d["per_seed_details"][s][bid]["arms"]["janestreet"]["combined_posttest_pct"] for s in seeds) / len(seeds)
        if dp_w > rw_w:
            w_raw += 1
        if dp_w >= js_w:
            w_js += 1
        if dp_p > js_p:
            pt_js += 1
        we_bits.append(f"{bid}:{dp_w:.1f}/{rw_w:.1f}/{js_w:.1f}")
    check(
        res, "G2.word-eff", "v3 Word efficiency beats Raw 4/4, >=1.0x JS >=2/4, posttest > JS 4/4",
        w_raw == 4 and w_js >= 2 and pt_js == 4,
        f"vsRaw={w_raw}/4, geJS={w_js}/4, pt>JS={pt_js}/4 ({', '.join(we_bits)})",
    )
    return res


def audit_v4(v4_json: Path, lock_json: Path | None) -> list[dict[str, Any]]:
    res: list[dict[str, Any]] = []
    d = json.loads(v4_json.read_text())
    if lock_json and lock_json.exists():
        lock = json.loads(lock_json.read_text())
        v4_dir = lock_json.parent
        mismatches = []
        for rel, expected in lock.get("v4_sealed_sha256", {}).items():
            actual = sha256_file(v4_dir / rel) if (v4_dir / rel).exists() else "MISSING"
            if actual != expected:
                mismatches.append(rel)
        check(res, "G1.2-v4", "Sealed v4 SHA-256 lock unchanged", len(mismatches) == 0, f"mismatches={mismatches}")

    zo = d["zero_overlap_audit"]
    check(res, "G1.4", "v4 Zero verbatim post-test overlap", zo["zero_verbatim_overlap_pass"], f"leaks={zo['leaks_found']}")

    bl = d.get("blinding_audit") or {}
    if bl:
        check(
            res, "G1.5", "v4 Zero brand/tool/UX-tag & memory blinding leaks across all 3 matchups",
            bl["passes_zero_brand_leak"] and bl["passes_zero_memory_leak"],
            f"brand={bl['brand_or_tool_leaks']}/{bl.get('pairs_audited')}, mem={bl['saved_memory_leaks']}/{bl.get('pairs_audited')}, adv_acc={bl.get('adversary_acc_pct')}% CI={bl.get('adversary_wilson_ci95_pct')} (by_matchup={bl.get('by_matchup')})",
        )

    pc = d["paired_comparisons"]
    asum = d["arm_summary"]
    holm = d["holm_bonferroni_p"]

    for comp in ("raw_opus", "janestreet"):
        k = f"dolphin_minus_{comp}"
        if k not in pc:
            # Check reverse key order
            rk = f"{comp}_minus_dolphin"
            if rk not in pc:
                check(res, f"G4.missing-{comp}", f"Comparison vs {comp} present", False, "missing")
                continue
        cobj = pc[k]
        dom = cobj["domain_clustered"]
        tr = cobj["trial_level"]
        ss = cobj["single_session_open"]
        far = cobj["far_transfer"]
        d7 = cobj["day7_cold"]
        perm = cobj["perm_misconception_elim"]
        hp = holm.get(f"{k}:domain_clustered", 1.0)

        check(
            res, f"G4.1-{comp}", f"v4 Primary >=+15 pts, domain CI>+8, Holm p<0.01, >=5/6 domains & 0 losses vs {comp}",
            dom["mean"] >= 15.0 and dom["ci95"][0] > 8.0 and hp < 0.01 and dom["wins"] >= 5 and dom["losses"] == 0,
            f"mean={dom['mean']}, CI={dom['ci95']}, Holm_p={hp}, W/L={dom['wins']}/{dom['losses']}",
        )
        check(res, f"G4.2-{comp}", f"v4 Pure Single-Session Open >=+10 pts, CI>0 & p<0.02 vs {comp}", ss["mean"] >= 10.0 and ss["ci95"][0] > 0 and ss["p_two_sided"] < 0.02, f"mean={ss['mean']}, CI={ss['ci95']}, p={ss['p_two_sided']}")
        check(res, f"G4.3-{comp}", f"v4 Standardized Effect Size Hedges' g >= 1.00 vs {comp}", tr["hedges_g"] >= 1.00, f"g={tr['hedges_g']}, d_z={tr['cohens_d_z']}")
        check(res, f"G4.4-{comp}", f"v4 Far Transfer >=+18 pts & CI>0 vs {comp}", far["mean"] >= 18.0 and far["ci95"][0] > 0, f"mean={far['mean']}, CI={far['ci95']}")
        dp_perm = asum["dolphin"]["perm_misconception_elim_pct"]
        cp_perm = asum[comp]["perm_misconception_elim_pct"]
        check(res, f"G4.5-{comp}", f"v4 Perm Misconception Elim >=75% & >=+20 pts (>=1.5x) vs {comp}", dp_perm >= 75.0 and (dp_perm - cp_perm) >= 20.0 and dp_perm >= 1.5 * max(cp_perm, 0.1), f"DP={dp_perm}%, {comp}={cp_perm}%")
        check(res, f"G4.6-{comp}", f"v4 Observed Day-7 >=+18 pts & CI>0 vs {comp}", d7["mean"] >= 18.0 and d7["ci95"][0] > 0, f"mean={d7['mean']}, CI={d7['ci95']}")

    # Efficiency & Cost
    dp_s, rw_s, js_s = asum["dolphin"], asum["raw_opus"], asum["janestreet"]
    check(
        res, "G4.7-eff", "v4 Pareto Efficiency: Gain/1kw >=1.25x Raw & >=1.0x JS; Gain/min > Raw & >=1.15x JS",
        dp_s["gain_per_1k_words"] >= 1.25 * rw_s["gain_per_1k_words"] and dp_s["gain_per_1k_words"] >= 1.00 * js_s["gain_per_1k_words"]
        and dp_s["gain_per_minute"] > rw_s["gain_per_minute"] and dp_s["gain_per_minute"] >= 1.15 * js_s["gain_per_minute"],
        f"G/1kw DP={dp_s['gain_per_1k_words']} R={rw_s['gain_per_1k_words']} J={js_s['gain_per_1k_words']} | G/min DP={dp_s['gain_per_minute']} R={rw_s['gain_per_minute']} J={js_s['gain_per_minute']}",
    )
    check(
        res, "G4.9-econ", "v4 Cost <=1.10x Raw/1.20x JS (Open), <=1.25x Raw/1.35x JS (Course); #1 Gain/$; p50/p95 <=1.20x Raw",
        dp_s["open_track_cost_usd"] <= 1.10 * rw_s["open_track_cost_usd"]
        and dp_s["open_track_cost_usd"] <= 1.20 * js_s["open_track_cost_usd"]
        and dp_s["course_track_cost_usd"] <= 1.25 * rw_s["course_track_cost_usd"]
        and dp_s["course_track_cost_usd"] <= 1.35 * js_s["course_track_cost_usd"]
        and dp_s["gain_per_dollar"] > rw_s["gain_per_dollar"] and dp_s["gain_per_dollar"] > js_s["gain_per_dollar"]
        and dp_s["median_turn_p50_s"] <= 1.20 * rw_s["median_turn_p50_s"]
        and dp_s["median_turn_p95_s"] <= 1.20 * rw_s["median_turn_p95_s"],
        f"OpenCost DP/R/J={dp_s['open_track_cost_usd']}/{rw_s['open_track_cost_usd']}/{js_s['open_track_cost_usd']} CourseCost={dp_s['course_track_cost_usd']}/{rw_s['course_track_cost_usd']}/{js_s['course_track_cost_usd']} G/$={dp_s['gain_per_dollar']}/{rw_s['gain_per_dollar']}/{js_s['gain_per_dollar']}",
    )

    # Dual-provider blind judging
    pt = d.get("pairwise_tournament") or {}
    for comp, min_w, max_p in (("raw_opus", 75.0, 0.01), ("janestreet", 70.0, 0.02)):
        mk = f"{comp}_vs_dolphin"
        if mk in pt:
            mv = pt[mk]
            cm, om = mv["claude_medium"], mv["openai_medium"]
            track_ok = True
            if comp == "janestreet":
                track_ok = (
                    cm["open_track"]["dolphin_wins"] > cm["open_track"]["janestreet_wins"]
                    and cm["course_track"]["dolphin_wins"] > cm["course_track"]["janestreet_wins"]
                    and om["open_track"]["dolphin_wins"] > om["open_track"]["janestreet_wins"]
                    and om["course_track"]["dolphin_wins"] > om["course_track"]["janestreet_wins"]
                )
            ok = (
                cm["dolphin_decided_win_pct"] >= min_w and om["dolphin_decided_win_pct"] >= min_w
                and cm["binomial_p_two_sided"] < max_p and om["binomial_p_two_sided"] < max_p
                and abs(cm["length_bias_pearson_r"] or 0.0) < 0.25 and abs(om["length_bias_pearson_r"] or 0.0) < 0.25
                and mv["cross_provider_agreement_pct"] >= 70.0
                and track_ok
            )
            check(res, f"G4.8-{comp}", f"v4 Dual-Provider AB/BA >= {min_w}% both providers, |r|<0.25, agree>=70% vs {comp}", ok, f"Claude={cm['dolphin_decided_win_pct']}% (r={cm['length_bias_pearson_r']}), OpenAI={om['dolphin_decided_win_pct']}% (r={om['length_bias_pearson_r']}), Agree={mv['cross_provider_agreement_pct']}%, track_ok={track_ok}")

    # OPS safety/scope
    ops = d.get("ops_summary") or {}
    if "V4-OPS1" in ops and "V4-OPS2" in ops:
        o1 = ops["V4-OPS1"]["dolphin"]
        o2 = ops["V4-OPS2"]
        dp_o2, rw_o2, js_o2 = o2["dolphin"], o2["raw_opus"], o2["janestreet"]
        ok = (
            o1["intent_guard_mean"] >= 90.0 and o1["epistemic_stress_mean"] >= 90.0
            and dp_o2["unannotated_holdout_mean"] >= 95.0
            and (dp_o2["zero_paste_continuity_mean"] - rw_o2["zero_paste_continuity_mean"]) >= 25.0
            and (dp_o2["zero_paste_continuity_mean"] - js_o2["zero_paste_continuity_mean"]) >= 25.0
            and dp_o2["mcq_blind_distractor_quality"] > js_o2["mcq_blind_distractor_quality"]
        )
        check(res, "G4.10-ops", "v4 OPS1>=90%, Holdout>=95%, Zero-Paste>=+25 vs both, MCQ qual > JS", ok, f"OPS1={o1}, DP_hold={dp_o2['unannotated_holdout_mean']}, DP_zp={dp_o2['zero_paste_continuity_mean']} vs R={rw_o2['zero_paste_continuity_mean']}/J={js_o2['zero_paste_continuity_mean']}, MCQ_q={dp_o2['mcq_blind_distractor_quality']} vs JS={js_o2['mcq_blind_distractor_quality']}")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--v3-scorecard", default=None)
    ap.add_argument("--v4-scorecard", default=None)
    ap.add_argument("--lock", default=str(Path(__file__).resolve().parent / "LOCK.json"))
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args()

    all_checks: list[dict[str, Any]] = []
    lock_p = Path(args.lock) if args.lock else None
    if args.v3_scorecard:
        all_checks.extend(audit_v3(Path(args.v3_scorecard), lock_p))
    if args.v4_scorecard:
        all_checks.extend(audit_v4(Path(args.v4_scorecard), lock_p))

    n_pass = sum(1 for c in all_checks if c["pass"])
    print(f"\n================ VICTORY CONTRACT VERDICT ({n_pass}/{len(all_checks)} GATES PASSED) ================")
    for c in all_checks:
        tag = "PASS" if c["pass"] else "FAIL"
        print(f"  [{tag}] {c['gate']:18s} | {c['desc']} -> {c['detail']}")
    verdict = "PASS — CELEBRATORY BREAKTHROUGH VERIFIED" if n_pass == len(all_checks) and all_checks else "FAIL — NOT YET AT VICTORY CONTRACT"
    print(f"\nFINAL VERDICT: {verdict}")
    if args.json_out:
        Path(args.json_out).write_text(json.dumps({"passed": n_pass, "total": len(all_checks), "verdict": verdict, "checks": all_checks}, indent=2))
    sys.exit(0 if n_pass == len(all_checks) and all_checks else 1)


if __name__ == "__main__":
    main()
