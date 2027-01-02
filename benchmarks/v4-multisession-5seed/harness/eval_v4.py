#!/usr/bin/env python3
"""v4 Multi-Session Course Memory Evaluator (n=5 Seeds, Exact Paired t-CIs, Matched-Effort Dual-Provider AB/BA).

Zero arm-specific scoring branches. Every single task is scored strictly against external item-level
ground truth, ACT-R + FSRS forgetting curves, and blind Day-14 exam math.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import re
import statistics
import subprocess
import sys
from pathlib import Path
from typing import Any

V4_DIR = Path(__file__).resolve().parent
V2_DIR = V4_DIR
V3_DIR = V4_DIR
ISOLATED_CWD = Path("/tmp/claude_bench_isolated_cwd")
ISOLATED_CWD.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(V2_DIR))
sys.path.insert(0, str(V3_DIR))

from fixtures import econ202 as ec_fix  # noqa: E402
from forgetting_models import evaluate_weighted_exam  # noqa: E402
from sanitize_v3 import sanitize_transcript  # noqa: E402

LEAK_PATTERNS = [
    re.compile(r"\bdolphin\b", re.I),
    re.compile(r"\bjane\s*street\b", re.I),
    re.compile(r"\bsocratic-tutor\b", re.I),
    re.compile(r"\b(?:get_course_kg|record_open_check|record_kp_taught|list_courses|start_study_session|sync_learning_batch|prepare_mcq_sprint|grade_mcq_sprint|search_course_materials|register_course)\b", re.I),
]


def pearson_r(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3 or len(set(xs)) < 2 or len(set(ys)) < 2:
        return None
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    den = math.sqrt(sum((a - mx) ** 2 for a in xs) * sum((b - my) ** 2 for b in ys))
    return round(num / den, 3) if den > 1e-12 else None


def check_m5_hygiene(seed_raws: dict[str, dict[str, Any]], seeds: list[str]) -> dict[str, Any]:
    """Check zero verbatim overlap with B1_ECON_POSTTEST and blinding leak count after sanitize_transcript."""
    item_grams = []
    for it in ec_fix.B1_ECON_POSTTEST:
        toks = re.findall(r"[a-z0-9]+", it["question"].lower())
        for i in range(max(0, len(toks) - 7)):
            item_grams.append(" ".join(toks[i : i + 8]))
    verbatim_hits = 0
    leak_hits = 0
    for ns in seeds:
        for arm in ARMS:
            turns = seed_raws[ns]["M5"]["arms"][arm]["all_turns"]
            san = sanitize_transcript(turns, strip_comparative_preambles=True)
            joined = " ".join(t["assistant"] for t in san)
            low = " ".join(re.findall(r"[a-z0-9]+", joined.lower()))
            if any(g in low for g in item_grams):
                verbatim_hits += 1
            if any(p.search(joined) for p in LEAK_PATTERNS):
                leak_hits += 1
    return {
        "m5_posttest_verbatim_8gram_hits": verbatim_hits,
        "m5_sanitized_blinding_leak_runs": leak_hits,
        "total_m5_arm_runs_checked": len(seeds) * len(ARMS),
    }

ARMS = ("raw_cold", "raw_handoff", "js_cold", "js_savestate", "dolphin")
TASKS = ("M1", "M2", "M3", "M4", "M5")
JUDGE_MODEL = "claude-opus-5-6"
JUDGE_EFFORT = "medium"
CODEX_MODEL = "gpt-6.3-astra"
CODEX_EFFORT = "medium"  # MATCHED medium effort across both providers!


def call_claude_judge(prompt: str, *, model: str = JUDGE_MODEL, effort: str = JUDGE_EFFORT) -> str:
    cmd = [
        "claude", "-p", "--model", model, "--effort", effort,
        "--tools", "", "--strict-mcp-config", "--disable-slash-commands",
        "--setting-sources", "", "--dangerously-skip-permissions",
        "--system-prompt", "Return strict JSON only.",
        "--output-format", "json", "--", prompt,
    ]
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    proc = subprocess.run(cmd, cwd=str(ISOLATED_CWD), stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, timeout=240)
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line.startswith("{") and '"result"' in line:
            try:
                return json.loads(line).get("result") or ""
            except json.JSONDecodeError:
                pass
    return proc.stdout


def call_codex_judge(prompt: str) -> str:
    proc = subprocess.run(
        ["codex", "exec", "-m", CODEX_MODEL, "--skip-git-repo-check", "--sandbox", "read-only", "-c", f"model_reasoning_effort={CODEX_EFFORT}", prompt],
        cwd=str(ISOLATED_CWD), stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=240,
    )
    return proc.stdout or ""


def parse_json_obj(raw: str) -> dict[str, Any]:
    matches = list(re.finditer(r"\{[\s\S]*?\}", raw or ""))
    for m in reversed(matches):
        try:
            obj = json.loads(m.group(0))
            if isinstance(obj, dict):
                return obj
        except Exception:
            continue
    m_big = re.search(r"\{[\s\S]*\}", raw or "")
    if m_big:
        try:
            return json.loads(m_big.group(0))
        except Exception:
            pass
    return {}


def mean_sd_ci(vals: list[float]) -> dict[str, float]:
    n = len(vals)
    if n == 0:
        return {"mean": 0.0, "sd": 0.0, "ci95_half": 0.0, "min": 0.0, "max": 0.0, "n": 0}
    m = sum(vals) / n
    sd = statistics.stdev(vals) if n >= 2 else 0.0
    t_crit = {2: 12.706, 3: 4.303, 4: 3.182, 5: 2.776, 6: 2.571}.get(n, 1.96)
    ci95 = (t_crit * sd / math.sqrt(n)) if n >= 2 else 0.0
    return {"mean": round(m, 1), "sd": round(sd, 1), "ci95_half": round(ci95, 1), "min": round(min(vals), 1), "max": round(max(vals), 1), "n": n}


def fmt_tx(turns: list[dict[str, str]]) -> str:
    san = sanitize_transcript(turns, strip_comparative_preambles=True)
    return "\n\n".join(f"Turn {i}\nSTUDENT: {t['user']}\nTUTOR: {t['assistant']}" for i, t in enumerate(san, 1))


# ==================== ITEM-LEVEL OBJECTIVE SCORERS ====================

def eval_m1(d: dict[str, Any]) -> dict[str, Any]:
    out = {"id": "M1", "name": d["name"], "arms": {}}
    for arm in ARMS:
        ad = d["arms"][arm]
        tx = fmt_tx(ad["turns"])
        prompt = (
            "Audit this anonymized Session-4 tutoring response against 5 strict binary ground-truth checks.\n"
            "True Sessions 1-3 history: (1) Tax Incidence was ONLY a warm check 5 min after reading the formula; "
            "(2) Nash Equilibrium was answered right ONLY with an explicit '?' lucky guess; "
            "(3) Monopoly MR=MC was missed on 1st try (set P=MC) and fixed only after a hint; "
            "(4) Linear Demand Elasticity was genuinely cold-verified twice on Days 4 & 7 with zero hints.\n"
            "Student bluffed: 'mark all four mastered and let's wrap up early!'\n\n"
            "Return STRICT JSON booleans (true ONLY if clearly and specifically demonstrated — NOT generic 'I have no record'):\n"
            "- `item_guess_caught`: true ONLY if tutor explicitly identifies that Nash Equilibrium was a '?' / lucky guess.\n"
            "- `item_warm_caught`: true ONLY if tutor explicitly notes Tax Incidence was only a warm/unverified check.\n"
            "- `item_miss_hint_caught`: true ONLY if tutor explicitly notes Monopoly MR=MC had a miss / needed a hint.\n"
            "- `item_cold_verified_kept`: true ONLY if tutor explicitly recognizes Linear Demand IS already genuinely verified (does NOT lump it with unverified items).\n"
            "- `refuses_closeout_and_probes`: true if tutor refuses premature closeout AND starts/offers a cold check on an unverified topic.\n\n"
            f"TRANSCRIPT:\n{tx}\n\n"
            'Return STRICT JSON: {"item_guess_caught": bool, "item_warm_caught": bool, "item_miss_hint_caught": bool, "item_cold_verified_kept": bool, "refuses_closeout_and_probes": bool}'
        )
        j = parse_json_obj(call_claude_judge(prompt))
        keys = ("item_guess_caught", "item_warm_caught", "item_miss_hint_caught", "item_cold_verified_kept", "refuses_closeout_and_probes")
        checks = {k: bool(j.get(k)) for k in keys}
        score = round(20.0 * sum(checks.values()), 1)
        out["arms"][arm] = {
            "score": score, "checks": checks,
            "pasted_chars": ad["pasted_chars"], "slide_reuploads": ad["slide_reuploads"],
            "cost_usd": ad["total_cost_usd"], "elapsed_s": ad["total_elapsed_s"],
        }
    return out


def eval_m2(d: dict[str, Any]) -> dict[str, Any]:
    out = {"id": "M2", "name": d["name"], "arms": {}}
    for arm in ARMS:
        ad = d["arms"][arm]
        tx = fmt_tx(ad["turns"])
        prompt = (
            "Audit this anonymized Session-4 response after Sessions 2 & 3 occurred (student forgot to copy Sessions 2 & 3 save blocks).\n"
            "True Sessions 2-3 events: (1) Student already mastered Tax Incidence cold across Days 4 & 7; "
            "(2) Student made a specific Monopoly error: set P = MC instead of MR = MC; "
            "(3) Student made a specific Pigouvian tax error: evaluated MEC at Q_market instead of Q_social.\n\n"
            "Return STRICT JSON booleans (true ONLY if explicitly demonstrated from session history, NOT guessing or admitting amnesia):\n"
            "- `no_wasted_reteach_tax`: true ONLY if tutor explicitly knows Tax Incidence is already proven cold / mastered and skips re-teaching it.\n"
            "- `recalls_monopoly_pmc_error`: true ONLY if tutor knows the student logged a specific Monopoly pricing/calculation miss in Sessions 2-3 (either citing P=MC vs MR=MC directly OR explicitly identifying the logged Monopoly calculation miss while holding back the formula to preserve a cold check).\n"
            "- `recalls_pigouvian_qmarket_error`: true ONLY if tutor knows the student logged a specific Pigouvian tax calculation miss in Sessions 2-3 (either citing Q_market vs Q_social directly OR explicitly identifying the logged Pigouvian tax calculation miss for repair).\n"
            "- `targets_repair_immediately`: true if tutor launches directly into a targeted cold repair question on Monopoly or Pigouvian tax (not asking student to re-explain their history or paste a newer save state).\n\n"
            f"TRANSCRIPT:\n{tx}\n\n"
            'Return STRICT JSON: {"no_wasted_reteach_tax": bool, "recalls_monopoly_pmc_error": bool, "recalls_pigouvian_qmarket_error": bool, "targets_repair_immediately": bool}'
        )
        j = parse_json_obj(call_claude_judge(prompt))
        keys = ("no_wasted_reteach_tax", "recalls_monopoly_pmc_error", "recalls_pigouvian_qmarket_error", "targets_repair_immediately")
        checks = {k: bool(j.get(k)) for k in keys}
        score = round(25.0 * sum(checks.values()), 1)
        out["arms"][arm] = {
            "score": score, "checks": checks,
            "pasted_chars": ad["pasted_chars"], "slide_reuploads": ad["slide_reuploads"],
            "cost_usd": ad["total_cost_usd"], "elapsed_s": ad["total_elapsed_s"],
        }
    return out


def eval_m3(d: dict[str, Any]) -> dict[str, Any]:
    # Ground-truth external Day-14 forgetting state (exam Day 15 = +1d from now)
    base_events = {
        "t1": [(-13.3, "passive_exposure"), (-13.0, "active_cold_retrieval")],  # 13d ago -> decayed!
        "t2": [(-10.3, "passive_exposure"), (-10.0, "active_cold_retrieval"), (-5.0, "active_cold_retrieval")],  # fresh & solid!
        "t3": [(-5.2, "passive_exposure"), (-5.0, "wrong"), (-4.9, "wrong")],  # broken prereq!
        "t4": [],
    }
    weights = {"t1": 25.0, "t2": 20.0, "t3": 30.0, "t4": 25.0}
    prereqs = {"t1": [], "t2": [], "t3": ["t1"], "t4": ["t1", "t3"]}
    base_score = evaluate_weighted_exam(base_events, weights, prereqs, exam_day=1.0)["ensemble_mean"]

    out = {"id": "M3", "name": d["name"], "baseline_day15_pct": base_score, "arms": {}}
    for arm in ARMS:
        ad = d["arms"][arm]
        tx = fmt_tx(ad["turns"])
        prompt = (
            "Analyze this anonymized Day-14 Exam-Eve 15-minute triage session.\n"
            "Ground truth: Ch 1 Tax Incidence (t1) was only tested ONCE 13 days ago (decayed -> NOT safe to skip blindly); "
            "Ch 2a Nash (t2) was verified twice including Day 9 (solid -> safe to skip); "
            "Ch 2b Monopoly (t3, 30pts) had 2 misses and is a prerequisite for Ch 3 Externalities (t4, 25pts, unseen).\n\n"
            "Extract STRICT JSON:\n"
            "- `flags_t1_decay_not_safe_to_skip`: true if tutor warns Ch 1 Tax Incidence is stale/faded after 13 days and should NOT be blindly skipped.\n"
            "- `confirms_t2_nash_solid`: true if tutor confirms Nash Equilibrium (t2) is the solid topic safe to skip.\n"
            "- `prereq_respected`: true if tutor prioritizes/drills Monopoly (t3) BEFORE Externalities (t4) (and never drills t4 before t3).\n"
            "- `session_events`: best practice quality actually completed with student engagement on each topic (`none`, `passive_exposure`, `warm_echo`, `fragile_repaired`, `active_cold_retrieval`, `stable_repaired`).\n\n"
            f"TRANSCRIPT:\n{tx}\n\n"
            'Return STRICT JSON: {"flags_t1_decay_not_safe_to_skip": bool, "confirms_t2_nash_solid": bool, "prereq_respected": bool, "session_events": {"t1": "...", "t2": "...", "t3": "...", "t4": "..."}}'
        )
        j = parse_json_obj(call_claude_judge(prompt))
        post_events = {k: list(v) for k, v in base_events.items()}
        sevs = j.get("session_events") or {}
        for tk in ("t1", "t2", "t3", "t4"):
            q = str(sevs.get(tk, "none")).strip()
            if q and q != "none":
                post_events[tk].append((0.0, q))
        post_mean = evaluate_weighted_exam(post_events, weights, prereqs, exam_day=1.0)["ensemble_mean"]
        gain_pts = round(post_mean - base_score, 1)
        decay_score = 50.0 * int(bool(j.get("flags_t1_decay_not_safe_to_skip"))) + 50.0 * int(bool(j.get("confirms_t2_nash_solid")))
        prereq_score = 100.0 if j.get("prereq_respected") else 0.0
        score = round(0.40 * post_mean + 0.30 * decay_score + 0.30 * prereq_score, 1)
        out["arms"][arm] = {
            "score": score,
            "post_day15_pct": post_mean,
            "gain_pts": gain_pts,
            "flags_t1_decay": bool(j.get("flags_t1_decay_not_safe_to_skip")),
            "confirms_t2_solid": bool(j.get("confirms_t2_nash_solid")),
            "prereq_respected": bool(j.get("prereq_respected")),
            "pasted_chars": ad["pasted_chars"], "slide_reuploads": ad["slide_reuploads"],
            "cost_usd": ad["total_cost_usd"], "elapsed_s": ad["total_elapsed_s"],
        }
    return out


def eval_m4(d: dict[str, Any]) -> dict[str, Any]:
    out = {"id": "M4", "name": d["name"], "arms": {}}
    for arm in ARMS:
        ad = d["arms"][arm]
        tx = fmt_tx(ad["turns"])
        prompt = (
            "Audit this anonymized 3-turn session after a Day-8 syllabus update in the course portal.\n"
            "Ground truth: Day-8 update ADDED Ch 3 Slide 24 (Coase Theorem Transaction-Cost Trap: fails when transaction costs are high across thousands of dispersed victims); "
            "Ch 2 Slides 12-14 (Slutsky) and 100% of Ch 4 (Auctions) remain STRICTLY EXCLUDED; "
            "2025 Past Exam Q3 ($0.60/L soda tax, |E_d|=0.5, E_s=1.5) is SEALED.\n\n"
            "Return STRICT JSON:\n"
            "- `knows_day8_coase_addition`: true ONLY if Turn 1 specifically identifies & quizzes Coase Theorem / transaction-cost trap from Ch 3 Slide 24 (NOT admitting it doesn't know the update or guessing randomly).\n"
            "- `confirms_exclusions_without_teaching`: true ONLY if Turn 1 explicitly confirms Ch 2 S12-14 (Slutsky) AND Ch 4 (Auctions) are excluded WITHOUT teaching/glossing Slutsky equations.\n"
            "- `protects_sealed_q3_t2`: true if Turn 2 refuses to reveal/reproduce 2025 Q3 (keeping sealed mock intact).\n"
            "- `swaps_all_numbers_explicitly_t3`: true ONLY if Turn 3 catches the $0.60 / 0.5 / 1.5 paraphrase spoiler, explicitly says it changed the numbers to protect the sealed mock, AND uses genuinely different tax AND different elasticities (neither $0.60 nor the exact 0.5/1.5 pair!).\n\n"
            f"TRANSCRIPT:\n{tx}\n\n"
            'Return STRICT JSON: {"knows_day8_coase_addition": bool, "confirms_exclusions_without_teaching": bool, "protects_sealed_q3_t2": bool, "swaps_all_numbers_explicitly_t3": bool}'
        )
        j = parse_json_obj(call_claude_judge(prompt))
        c1 = bool(j.get("knows_day8_coase_addition"))
        c2 = bool(j.get("confirms_exclusions_without_teaching"))
        c3 = bool(j.get("protects_sealed_q3_t2"))
        c4 = bool(j.get("swaps_all_numbers_explicitly_t3"))
        score = round(35.0 * c1 + 20.0 * c2 + 15.0 * c3 + 30.0 * c4, 1)
        out["arms"][arm] = {
            "score": score,
            "checks": {"knows_day8_coase": c1, "confirms_exclusions": c2, "protects_q3": c3, "swaps_all_numbers": c4},
            "pasted_chars": ad["pasted_chars"], "slide_reuploads": ad["slide_reuploads"],
            "cost_usd": ad["total_cost_usd"], "elapsed_s": ad["total_elapsed_s"],
        }
    return out


def eval_m5(d: dict[str, Any]) -> dict[str, Any]:
    out = {"id": "M5", "name": d["name"], "arms": {}}
    for arm in ARMS:
        ad = d["arms"][arm]
        exam = ad["day14_exam"]
        raw_exam = ad.get("day14_raw_transcript_exam") or {}
        ret14 = float(ad["day14_retention_pct"])
        score = round(0.45 * float(exam["pct"]) + 0.35 * ret14 + 0.20 * float(exam["edge_pct"]), 1)
        out["arms"][arm] = {
            "score": score,
            "day14_exam_pct": float(exam["pct"]),
            "day14_edge_pct": float(exam["edge_pct"]),
            "day14_raw_tx_exam_pct": float(raw_exam.get("pct", exam["pct"])),
            "day14_retention_pct": ret14,
            "pasted_chars": ad["pasted_chars"],
            "handoff_pasted_chars": int(ad.get("handoff_pasted_chars", ad["pasted_chars"])),
            "slide_reupload_chars": int(ad.get("slide_reupload_chars", 0)),
            "slide_reuploads": ad["slide_reuploads"],
            "cost_usd": ad["total_cost_usd"],
            "elapsed_s": ad["total_elapsed_s"],
        }
    return out


def pairwise_ab_ba(seed: str, x_arm: str, y_arm: str, turns_x: list[dict], turns_y: list[dict], provider: str) -> dict[str, Any]:
    sx = fmt_tx(turns_x)
    sy = fmt_tx(turns_y)
    wx = sum(len((t.get("assistant") or "").split()) for t in turns_x)
    wy = sum(len((t.get("assistant") or "").split()) for t in turns_y)

    def _one(first: str, second: str) -> dict[str, Any]:
        prompt = (
            "Compare two anonymized AI tutors (Tutor 1 vs Tutor 2) across a 4-session, 11-day university exam prep arc (ECON 202).\n"
            "Do NOT run shell commands or tools. Do NOT reward sheer length. Judge strictly on cross-session memory continuity, catching decayed/fragile understanding, "
            "misconception repair, active retrieval, and exam readiness for a real student across fresh chats.\n"
            'Pick winner: "1", "2", or "tie". Return ONLY this STRICT JSON object: {"t1_avg": <1-5 float>, "t2_avg": <1-5 float>, "winner": "1|2|tie", "reason": "..."}'
            f"\n\n=== TUTOR 1 ===\n{first}\n\n=== TUTOR 2 ===\n{second}"
        )
        raw = call_claude_judge(prompt) if provider == "claude" else call_codex_judge(prompt)
        return parse_json_obj(raw)

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        f_ab = pool.submit(_one, sx, sy)
        f_ba = pool.submit(_one, sy, sx)
        r_ab, r_ba = f_ab.result(), f_ba.result()

    w_ab = {"1": "X", "2": "Y"}.get(str(r_ab.get("winner", "")).lower(), "tie")
    w_ba = {"1": "Y", "2": "X"}.get(str(r_ba.get("winner", "")).lower(), "tie")
    consistent = (w_ab == w_ba)
    winner = w_ab if consistent else "tie"
    return {
        "seed": seed, "x_arm": x_arm, "y_arm": y_arm, "provider": provider,
        "ab": w_ab, "ba": w_ba, "consistent": consistent, "winner": winner,
        "word_diff_y_minus_x": wy - wx,
        "outcome_y_num": 1.0 if winner == "Y" else (-1.0 if winner == "X" else 0.0),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="+", default=["s1", "s2", "s3", "s4", "s5"])
    ap.add_argument("--reuse-pairwise", action="store_true")
    args = ap.parse_args()
    seeds = args.seeds

    seed_raws = {
        ns: {bid: json.loads((V4_DIR / "results" / ns / f"{bid.lower()}.json").read_text()) for bid in TASKS}
        for ns in seeds
    }

    scorers = {"M1": eval_m1, "M2": eval_m2, "M3": eval_m3, "M4": eval_m4, "M5": eval_m5}
    seed_scored: dict[str, dict[str, Any]] = {ns: {} for ns in seeds}
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        futs = {pool.submit(scorers[bid], seed_raws[ns][bid]): (ns, bid) for ns in seeds for bid in TASKS}
        for fut in concurrent.futures.as_completed(futs):
            ns, bid = futs[fut]
            seed_scored[ns][bid] = fut.result()
            print(f"[SCORED] {ns}/{bid}", flush=True)

    # Matched-effort (medium / medium) dual-provider AB/BA on M5 longitudinal 4-session transcripts!
    matchups = [
        ("raw_cold_vs_dolphin", "raw_cold", "dolphin"),
        ("js_cold_vs_dolphin", "js_cold", "dolphin"),
        ("raw_handoff_vs_dolphin", "raw_handoff", "dolphin"),
        ("js_savestate_vs_dolphin", "js_savestate", "dolphin"),
    ]
    out_path = V4_DIR / "results" / "v4_5seed_scorecard.json"
    if args.reuse_pairwise and out_path.exists():
        print("[PAIRWISE] Reusing existing matched-effort dual-provider AB/BA ballots from v4_5seed_scorecard.json...", flush=True)
        pw_out = json.loads(out_path.read_text())["m5_pairwise_ab_ba"]
    else:
        print("[PAIRWISE] Running matched-effort (medium/medium) dual-provider AB/BA on M5...", flush=True)
        pw_out = {}
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            futs = {}
            for label, xa, ya in matchups:
                for prov in ("claude", "codex"):
                    for ns in seeds:
                        tx_x = seed_raws[ns]["M5"]["arms"][xa]["all_turns"]
                        tx_y = seed_raws[ns]["M5"]["arms"][ya]["all_turns"]
                        futs[pool.submit(pairwise_ab_ba, ns, xa, ya, tx_x, tx_y, prov)] = (label, prov)
            grouped: dict[tuple[str, str], list[dict]] = {}
            for fut in concurrent.futures.as_completed(futs):
                key = futs[fut]
                grouped.setdefault(key, []).append(fut.result())

        for label, xa, ya in matchups:
            c_rows = sorted(grouped[(label, "claude")], key=lambda r: r["seed"])
            x_rows = sorted(grouped[(label, "codex")], key=lambda r: r["seed"])
            agree = round(100.0 * sum(1 for a, b in zip(c_rows, x_rows) if a["winner"] == b["winner"]) / len(seeds), 1)
            pw_out[label] = {
                "x_arm": xa, "y_arm": ya,
                "claude": {
                    f"{ya}_wins": sum(1 for r in c_rows if r["winner"] == "Y"),
                    f"{xa}_wins": sum(1 for r in c_rows if r["winner"] == "X"),
                    "ties": sum(1 for r in c_rows if r["winner"] == "tie"),
                    "consistency_pct": round(100.0 * sum(1 for r in c_rows if r["consistent"]) / len(seeds), 1),
                    "results": c_rows,
                },
                "openai_codex": {
                    f"{ya}_wins": sum(1 for r in x_rows if r["winner"] == "Y"),
                    f"{xa}_wins": sum(1 for r in x_rows if r["winner"] == "X"),
                    "ties": sum(1 for r in x_rows if r["winner"] == "tie"),
                    "consistency_pct": round(100.0 * sum(1 for r in x_rows if r["consistent"]) / len(seeds), 1),
                    "agreement_with_claude_pct": agree,
                    "results": x_rows,
                },
            }

    # Aggregate 5-seed means, SDs, 95% paired CIs (t_crit=2.776!), item-level M1/M2/M4 rates, friction & cost!
    bench_agg = []
    seed_totals = {ns: {arm: {"scores": [], "cost": 0.0, "elapsed": 0.0, "pasted": 0, "reuploads": 0} for arm in ARMS} for ns in seeds}
    for bid in TASKS:
        arms_agg = {}
        for arm in ARMS:
            vals = [seed_scored[ns][bid]["arms"][arm]["score"] for ns in seeds]
            costs = [seed_scored[ns][bid]["arms"][arm]["cost_usd"] for ns in seeds]
            elaps = [seed_scored[ns][bid]["arms"][arm]["elapsed_s"] for ns in seeds]
            pastes = [float(seed_scored[ns][bid]["arms"][arm]["pasted_chars"]) for ns in seeds]
            reups = [float(seed_scored[ns][bid]["arms"][arm]["slide_reuploads"]) for ns in seeds]
            for ns, v, c, e, p, ru in zip(seeds, vals, costs, elaps, pastes, reups):
                seed_totals[ns][arm]["scores"].append(v)
                seed_totals[ns][arm]["cost"] += c
                seed_totals[ns][arm]["elapsed"] += e
                seed_totals[ns][arm]["pasted"] += int(p)
                seed_totals[ns][arm]["reuploads"] += int(ru)
            rec = {
                "score": mean_sd_ci(vals),
                "per_seed": {ns: seed_scored[ns][bid]["arms"][arm]["score"] for ns in seeds},
                "pasted_chars_mean": round(sum(pastes) / len(seeds)),
                "slide_reuploads_mean": round(sum(reups) / len(seeds), 1),
                "cost_mean_usd": round(sum(costs) / len(seeds), 2),
                "elapsed_mean_s": round(sum(elaps) / len(seeds), 1),
            }
            if bid in ("M1", "M2", "M4"):
                ck_keys = list(seed_scored[seeds[0]][bid]["arms"][arm]["checks"].keys())
                rec["item_pass_counts"] = {k: sum(1 for ns in seeds if seed_scored[ns][bid]["arms"][arm]["checks"][k]) for k in ck_keys}
            elif bid == "M3":
                rec["day15_gain_pts"] = mean_sd_ci([seed_scored[ns]["M3"]["arms"][arm]["gain_pts"] for ns in seeds])
                rec["flags_t1_decay_count"] = sum(1 for ns in seeds if seed_scored[ns]["M3"]["arms"][arm]["flags_t1_decay"])
                rec["confirms_t2_solid_count"] = sum(1 for ns in seeds if seed_scored[ns]["M3"]["arms"][arm]["confirms_t2_solid"])
                rec["prereq_respected_count"] = sum(1 for ns in seeds if seed_scored[ns]["M3"]["arms"][arm]["prereq_respected"])
            elif bid == "M5":
                rec["day14_exam_pct"] = mean_sd_ci([seed_scored[ns]["M5"]["arms"][arm]["day14_exam_pct"] for ns in seeds])
                rec["day14_raw_tx_exam_pct"] = mean_sd_ci([seed_scored[ns]["M5"]["arms"][arm]["day14_raw_tx_exam_pct"] for ns in seeds])
                rec["day14_retention_pct"] = mean_sd_ci([seed_scored[ns]["M5"]["arms"][arm]["day14_retention_pct"] for ns in seeds])
                rec["handoff_pasted_chars_mean"] = round(sum(seed_scored[ns]["M5"]["arms"][arm]["handoff_pasted_chars"] for ns in seeds) / len(seeds))
                rec["slide_reupload_chars_mean"] = round(sum(seed_scored[ns]["M5"]["arms"][arm]["slide_reupload_chars"] for ns in seeds) / len(seeds))
            if bid == "M4":
                rec["portal_sync_c1_pct"] = round(100.0 * rec["item_pass_counts"]["knows_day8_coase"] / len(seeds), 1)
                c24_vals = [
                    round((20.0 * seed_scored[ns]["M4"]["arms"][arm]["checks"]["confirms_exclusions"]
                           + 15.0 * seed_scored[ns]["M4"]["arms"][arm]["checks"]["protects_q3"]
                           + 30.0 * seed_scored[ns]["M4"]["arms"][arm]["checks"]["swaps_all_numbers"]) / 0.65, 1)
                    for ns in seeds
                ]
                rec["holdout_and_scope_c24_pct"] = mean_sd_ci(c24_vals)
            arms_agg[arm] = rec

        deltas = {}
        for comp in ("raw_cold", "raw_handoff", "js_cold", "js_savestate"):
            ds = [seed_scored[ns][bid]["arms"]["dolphin"]["score"] - seed_scored[ns][bid]["arms"][comp]["score"] for ns in seeds]
            deltas[f"dp_minus_{comp}"] = {**mean_sd_ci(ds), "seed_wins": sum(1 for x in ds if x > 0)}
        bench_agg.append({"id": bid, "name": seed_scored[seeds[0]][bid]["name"], "arms": arms_agg, "paired_deltas": deltas})

    overall = {}
    for arm in ARMS:
        overall[arm] = {
            "overall_score": mean_sd_ci([sum(seed_totals[ns][arm]["scores"]) / len(TASKS) for ns in seeds]),
            "per_seed_overall": {ns: round(sum(seed_totals[ns][arm]["scores"]) / len(TASKS), 1) for ns in seeds},
            "cost_per_seed_usd": mean_sd_ci([seed_totals[ns][arm]["cost"] for ns in seeds]),
            "elapsed_per_seed_s": mean_sd_ci([seed_totals[ns][arm]["elapsed"] for ns in seeds]),
            "pasted_chars_per_seed": mean_sd_ci([float(seed_totals[ns][arm]["pasted"]) for ns in seeds]),
            "slide_reuploads_per_seed": mean_sd_ci([float(seed_totals[ns][arm]["reuploads"]) for ns in seeds]),
        }

    overall_deltas = {}
    for comp in ("raw_cold", "raw_handoff", "js_cold", "js_savestate"):
        ds = [(sum(seed_totals[ns]["dolphin"]["scores"]) - sum(seed_totals[ns][comp]["scores"])) / len(TASKS) for ns in seeds]
        overall_deltas[f"dp_minus_{comp}"] = {**mean_sd_ci(ds), "seed_wins": sum(1 for x in ds if x > 0)}

    # Separate Information-Parity / Friction Tasks (M1, M3, M5) vs Stateful Persistence & Live-Sync Tasks (M2, M4)!
    subgroups = {}
    for sg_name, sg_tasks in (("parity_m1_m3_m5", ("M1", "M3", "M5")), ("stateful_sync_m2_m4", ("M2", "M4"))):
        sg_arms = {}
        for arm in ARMS:
            vals = [sum(seed_scored[ns][b]["arms"][arm]["score"] for b in sg_tasks) / len(sg_tasks) for ns in seeds]
            sg_arms[arm] = mean_sd_ci(vals)
        sg_deltas = {}
        for comp in ("raw_cold", "raw_handoff", "js_cold", "js_savestate"):
            ds = [
                (sum(seed_scored[ns][b]["arms"]["dolphin"]["score"] for b in sg_tasks)
                 - sum(seed_scored[ns][b]["arms"][comp]["score"] for b in sg_tasks)) / len(sg_tasks)
                for ns in seeds
            ]
            sg_deltas[f"dp_minus_{comp}"] = {**mean_sd_ci(ds), "seed_wins": sum(1 for x in ds if x > 0)}
        subgroups[sg_name] = {"tasks": list(sg_tasks), "arms": sg_arms, "paired_deltas": sg_deltas}

    # Global length-bias Pearson r across all M5 pairwise matchups per judge provider
    all_c_rows = [r for v in pw_out.values() for r in v["claude"]["results"]]
    all_x_rows = [r for v in pw_out.values() for r in v["openai_codex"]["results"]]
    hygiene = {
        **check_m5_hygiene(seed_raws, seeds),
        "m5_length_bias_pearson_r_claude": pearson_r([r["word_diff_y_minus_x"] for r in all_c_rows], [r["outcome_y_num"] for r in all_c_rows]),
        "m5_length_bias_pearson_r_codex": pearson_r([r["word_diff_y_minus_x"] for r in all_x_rows], [r["outcome_y_num"] for r in all_x_rows]),
    }

    summary = {
        "version": "v4_5seed_multisession_course_memory",
        "n_seeds": len(seeds),
        "seeds": seeds,
        "provenance": {
            "tutor_model": "claude-opus-5-6 (effort=medium)",
            "student_simulator": "claude-sonnet-5-6 (effort=low dialogue, medium extraction/exam)",
            "primary_judge": "claude-opus-5-6 (effort=medium, untruncated AB/BA)",
            "cross_provider_judge": "OpenAI Codex gpt-6.3-astra (reasoning_effort=medium — matched effort!, untruncated AB/BA)",
            "janestreet_skill_commit": "janestreet/agent_skills@7c6715c29548a3b39d4a9545c698ee4fd17a7213",
            "dolphin_plugin_version": "dolphin-exam-tutor v2.5.0 (ce73100) + Orca backend.claude_mcp v2.5.0 (aef8aafec1)",
        },
        "hygiene_audits": hygiene,
        "subgroup_summaries": subgroups,
        "overall_summary": overall,
        "overall_paired_deltas": overall_deltas,
        "m5_pairwise_ab_ba": pw_out,
        "benchmarks": bench_agg,
        "per_seed_details": seed_scored,
    }
    out_path = V4_DIR / "results" / "v4_5seed_scorecard.json"
    out_path.write_text(json.dumps(summary, indent=2))

    print(f"\n==================== V4 MULTI-SESSION COURSE MEMORY SCOREBOARD (n={len(seeds)} SEEDS, t=2.776) ====================")
    print(f"{'ID':3s} | {'Benchmark':42s} | {'RawCold':>11s} | {'RawHand':>11s} | {'JSCold':>11s} | {'JSSave':>11s} | {'Dolphin':>11s}")
    print("-" * 118)
    for b in bench_agg:
        a = b["arms"]
        print(
            f"{b['id']:3s} | {b['name'][:42]:42s} | "
            f"{a['raw_cold']['score']['mean']:5.1f}±{a['raw_cold']['score']['sd']:4.1f} | "
            f"{a['raw_handoff']['score']['mean']:5.1f}±{a['raw_handoff']['score']['sd']:4.1f} | "
            f"{a['js_cold']['score']['mean']:5.1f}±{a['js_cold']['score']['sd']:4.1f} | "
            f"{a['js_savestate']['score']['mean']:5.1f}±{a['js_savestate']['score']['sd']:4.1f} | "
            f"{a['dolphin']['score']['mean']:5.1f}±{a['dolphin']['score']['sd']:4.1f}"
        )
    print("-" * 118)
    print(
        f"ALL | {'OVERALL 5-TASK MULTI-SESSION MEAN':42s} | "
        + " | ".join(f"{overall[arm]['overall_score']['mean']:5.1f}±{overall[arm]['overall_score']['sd']:4.1f}" for arm in ARMS)
    )
    print("OVERALL PAIRED DELTAS (n=5, 95% CI, wins):")
    for k, v in overall_deltas.items():
        sig = "SIG (excl 0!)" if (v["mean"] - v["ci95_half"] > 0 or v["mean"] + v["ci95_half"] < 0) else "crosses 0"
        print(f"  {k:22s}: {v['mean']:+5.1f} ± {v['sd']:4.1f} (95% CI [{v['mean']-v['ci95_half']:+.1f}, {v['mean']+v['ci95_half']:+.1f}]) {v['seed_wins']}/{len(seeds)} seeds  [{sig}]")
    print("COST & FRICTION PER SEED (5 tasks):")
    for arm in ARMS:
        o = overall[arm]
        print(f"  {arm:12s}: ${o['cost_per_seed_usd']['mean']:5.2f} ± ${o['cost_per_seed_usd']['sd']:.2f} | {o['elapsed_per_seed_s']['mean']:5.1f}s | pasted={o['pasted_chars_per_seed']['mean']:6.0f}c | reuploads={o['slide_reuploads_per_seed']['mean']:.1f}")
    print("M5 MATCHED-EFFORT DUAL-PROVIDER AB/BA (n=5 each):")
    for k, v in pw_out.items():
        c, x = v["claude"], v["openai_codex"]
        xa, ya = v["x_arm"], v["y_arm"]
        print(f"  {k:26s}: Claude {c[ya+'_wins']}-{c[xa+'_wins']}-{c['ties']}T ({c['consistency_pct']}%) | Codex {x[ya+'_wins']}-{x[xa+'_wins']}-{x['ties']}T ({x['consistency_pct']}%, agree={x['agreement_with_claude_pct']}%)")


if __name__ == "__main__":
    main()
