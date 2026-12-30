#!/usr/bin/env python3
"""Render machine-readable v4_scorecard.json + check_gates_v4 verdict into a clean Markdown report.

Supports `--blinded-ids-only` mode (strictly prints ONLY `V4-D1..V4-D6` without leaking domain names
while Zone 3 secrecy is active!) and full post-freeze mode after Dolphin v3.0 is evaluated.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def render_md(scorecard: dict, *, blinded_ids_only: bool = True) -> str:
    arms = scorecard["arms"]
    lines = [
        f"# Sealed Benchmark v4 Report ({scorecard['n_trials']} Paired Trials)",
        "",
        "## 1. Aggregate Arm Summary (100% Observed Oracle-Verified Exam Scores)",
        "",
        "| Arm | Observed Exam | Analytical | Student-Only Sens | Single-Sess Open | Near | Far | Trap | Day-7 | Perm Elim | Gain/1kw | Gain/min | Gain/$ | True Cost | OvTurns |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for a in arms:
        s = scorecard["arm_summary"][a]
        t = s["tiers"]
        sso = f"{s['single_session_open_mean']:.1f}%" if s.get("single_session_open_mean") is not None else "—"
        lines.append(
            f"| **{a}** | **{s['observed_exam_mean']:.1f}%** ± {s['observed_exam_sd']:.1f} | {s['analytical_access_mean']:.1f}% | "
            f"{s['student_only_sens_mean']:.1f}% | {sso} | {t['near']:.1f}% | {t['far']:.1f}% | {t['trap']:.1f}% | "
            f"{t['day7_cold']:.1f}% | {s['perm_misconception_elim_pct']:.1f}% | {s['gain_per_1k_words']:.1f} | "
            f"{s['gain_per_minute']:.1f} | {s['gain_per_dollar']:.1f} | ${s['total_cost_usd']:.2f} | {s['overloaded_turns_total']} |"
        )

    lines += ["", "## 2. Per-Domain Breakdown", ""]
    domain_names = {
        "V4-D1": "POSIX OS Concurrency",
        "V4-D2": "Information Theory",
        "V4-D3": "CPU Caches & Virtual Memory (72h)",
        "V4-D4": "Enzyme Kinetics & Thermodynamics (72h)",
        "V4-D5": "EE 240 Circuits & Feedback (3-Session)",
        "V4-D6": "CHEME 210 Thermo (15-Min Crunch)",
    }
    hdr = "| Domain | Personas | Pretest | " + " | ".join(f"{a} (Obs / SO / Cost)" for a in arms) + " |"
    sep = "|---|---:|---:|" + "|".join("---:" for _ in arms) + "|"
    lines += [hdr, sep]
    for did, row in scorecard["domain_table"].items():
        cols = " | ".join(
            f"{row['arms'][a]['observed_exam_mean']:.1f}% / {row['arms'][a]['student_only_sens_mean']:.1f}% / ${row['arms'][a]['cost_mean_usd']:.2f}"
            for a in arms
        )
        label = did if blinded_ids_only else f"{did} ({domain_names.get(did, did)})"
        lines.append(f"| {label} | {row['n_personas']} | {row['pretest_mean']:.1f}% | {cols} |")

    if scorecard.get("paired_comparisons"):
        lines += ["", "## 3. Paired Statistical Inference (Domain-Clustered & Trial-Level)", ""]
        lines += [
            "| Comparison | Domain-Clustered Mean (95% CI, W/L, Holm p) | Trial Hedges' g | Single-Sess Open (95% CI) | Far Transfer (95% CI) | Day-7 Cold (95% CI) |",
            "|---|---|---:|---|---|---|",
        ]
        holm = scorecard.get("holm_bonferroni_p") or {}
        for k, v in scorecard["paired_comparisons"].items():
            dc = v["domain_clustered"]
            tr = v["trial_level"]
            ss = v["single_session_open"]
            ft = v["far_transfer"]
            d7 = v["day7_cold"]
            hp = holm.get(f"{k}:domain_clustered", dc["p_two_sided"])
            lines.append(
                f"| `{k}` | {dc['mean']:+.1f} `{dc['ci95']}` ({dc['wins']}W/{dc['losses']}L, Holm p={hp}, Wilcox p={dc.get('wilcoxon_p_two_sided', '—')}) | "
                f"{tr['hedges_g']:.2f} (W-p={tr.get('wilcoxon_p_two_sided', '—')}) | {ss['mean']:+.1f} `{ss['ci95']}` | "
                f"{ft['mean']:+.1f} `{ft['ci95']}` | {d7['mean']:+.1f} `{d7['ci95']}` |"
            )

    if scorecard.get("pairwise_tournament"):
        lines += ["", "## 4. Dual-Provider Matched-Effort AB/BA Tournament", ""]
        lines += [
            "| Matchup | Claude Opus (med) | OpenAI gpt-6.3-astra (med) | Cross-Provider Agreement |",
            "|---|---|---|---:|",
        ]
        for mk, mv in scorecard["pairwise_tournament"].items():
            c, o = mv["claude_medium"], mv["openai_medium"]
            yn, xn = mv["y_arm"], mv["x_arm"]
            lines.append(
                f"| `{mk}` | {c[yn+'_wins']} {yn} - {c[xn+'_wins']} {xn} - {c['ties']}T ({c[yn+'_decided_win_pct']}%, p={c['binomial_p_two_sided']}, r={c['length_bias_pearson_r']}) | "
                f"{o[yn+'_wins']} {yn} - {o[xn+'_wins']} {xn} - {o['ties']}T ({o[yn+'_decided_win_pct']}%, p={o['binomial_p_two_sided']}, r={o['length_bias_pearson_r']}) | "
                f"{mv['cross_provider_agreement_pct']}% |"
            )

    if scorecard.get("ops_summary"):
        lines += ["", "## 5. Operational Stress Suites (`V4-OPS1` & `V4-OPS2`)", ""]
        lines.append("```json\n" + json.dumps(scorecard["ops_summary"], indent=2) + "\n```")

    lines += [
        "",
        "## 6. Cost, Track Breakdown & Latency (`p50`/`p95`)",
        "",
        "| Arm | Total Cost | Open-Track Cost | Course-Track Cost | Median Turn p50 | Median Turn p95 | Gain / $1 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for a in arms:
        s = scorecard["arm_summary"][a]
        lines.append(
            f"| **{a}** | ${s['total_cost_usd']:.2f} | ${s['open_track_cost_usd']:.2f} | ${s['course_track_cost_usd']:.2f} | "
            f"{s['median_turn_p50_s']:.2f}s | {s['median_turn_p95_s']:.2f}s | {s['gain_per_dollar']:.1f} |"
        )

    if scorecard.get("d6_triage_diagnostic"):
        lines += ["", "### V4-D6 Empirical Triage Calibration Diagnostic", ""]
        lines.append("```json\n" + json.dumps(scorecard["d6_triage_diagnostic"], indent=2) + "\n```")

    zo = scorecard["zero_overlap_audit"]
    bl = scorecard.get("blinding_audit") or {}
    lines += [
        "",
        "## 7. Integrity & Blinding Audits",
        f"- **Zero Verbatim Overlap:** `{zo['zero_verbatim_overlap_pass']}` (`{zo['leaks_found']}/{zo['trial_item_checks']}` leaks)",
    ]
    if bl:
        lines.append(
            f"- **Strong 3-Matchup Blinding Audit:** brand_leaks=`{bl['brand_or_tool_leaks']}/{bl['pairs_audited']}`, "
            f"memory_leaks=`{bl['saved_memory_leaks']}/{bl['pairs_audited']}`, "
            f"adversary_acc=`{bl.get('adversary_acc_pct')}%` (Wilson 95% CI `{bl.get('adversary_wilson_ci95_pct')}`, by_matchup=`{bl.get('by_matchup')}`)"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scorecard", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--unblinded", action="store_true")
    args = ap.parse_args()
    sc = json.loads(Path(args.scorecard).read_text())
    md = render_md(sc, blinded_ids_only=not args.unblinded)
    Path(args.out).write_text(md)
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
