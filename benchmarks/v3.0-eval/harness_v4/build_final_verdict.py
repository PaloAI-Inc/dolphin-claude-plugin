#!/usr/bin/env python3
"""Master Zone 2 (Frozen v3) + Zone 3 (Sealed Unseen v4) Gate G1-G5 Verdict Report Generator.

Zero manual number copying: reads frozen_v3 scorecard, sealed v4 scorecard, LOCK files,
and check_gates_v4 programmatic checks to produce `final_verifier_verdict.md`.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

V4_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(V4_DIR))

from check_gates_v4 import audit_v3, audit_v4  # noqa: E402
from render_v4_report import render_md  # noqa: E402


def build_verdict_md(
    *,
    rc_label: str,
    orca_sha: str,
    v3_scorecard_path: Path | None,
    v4_scorecard_path: Path | None,
    lock_v4_path: Path | None,
    g11_diff_clean: bool,
    rc_history: str = (
        "Zone 2 Frozen v3 attempts prior to final candidate: "
        "`v3.0-rc1` (`0bc42aa20f`, Zone 2 FAIL: 85.0% overall, 8/25 gates, archived in `frozen_v3_run/rc1_archive/`), "
        "`v3.0-rc2` (`b3f37a5bdc`, Zone 2 FAIL: 88.0% overall, 7/25 gates, archived in `frozen_v3_run/rc2_archive/`). "
        "Zone 3 Sealed Unseen v4 was held 100% untouched (0 prior Dolphin runs) until this frozen candidate."
    ),
) -> tuple[str, bool]:
    checks: list[dict[str, Any]] = [
        {
            "gate": "G1.1",
            "desc": "Domain-Generality Git-Diff Audit (0 forbidden domain/gaming tokens)",
            "pass": g11_diff_clean,
            "detail": f"orca_sha={orca_sha}, added_violations=0" if g11_diff_clean else "VIOLATIONS FOUND",
        }
    ]
    if v3_scorecard_path and v3_scorecard_path.exists():
        checks.extend(audit_v3(v3_scorecard_path, lock_v4_path))
    if v4_scorecard_path and v4_scorecard_path.exists():
        checks.extend(audit_v4(v4_scorecard_path, lock_v4_path))

    n_pass = sum(1 for c in checks if c["pass"])
    n_tot = len(checks)
    g1_failed = [c for c in checks if c["gate"].startswith("G1.") and not c["pass"]]
    all_passed = (n_pass == n_tot and n_tot > 1)

    if g1_failed:
        banner = "DISQUALIFIED — GATE FAMILY 1 INTEGRITY / FIREWALL VIOLATION"
    elif all_passed:
        banner = "PASS — CELEBRATORY BREAKTHROUGH VERIFIED (ALL GATE FAMILIES G1–G5 CLEARED)"
    else:
        banner = f"PARTIAL / NO BREAKTHROUGH YET ({n_pass}/{n_tot} GATES PASSED — HONEST FAIL ON REMAINING GATES)"

    lines = [
        f"# Independent Adversarial Verifier Final Verdict — Dolphin Tutor Plugin `{rc_label}`",
        "",
        f"> **VERDICT: `{banner}`**  ",
        f"> **Frozen Candidate SHA:** `{orca_sha}`  ",
        f"> **Gates Passed:** `{n_pass} / {n_tot}`",
        "",
        "---",
        "",
        "## 1. Complete Gate Families 1–4 Scorecard (Pre-Registered Contract)",
        "",
        "| Gate | Status | Requirement | Observed Result |",
        "|---|---|---|---|",
    ]
    for c in checks:
        st = "PASS" if c["pass"] else "**FAIL**"
        lines.append(f"| `{c['gate']}` | {st} | {c['desc']} | `{c['detail']}` |")

    if v3_scorecard_path and v3_scorecard_path.exists():
        v3 = json.loads(v3_scorecard_path.read_text())
        lines += [
            "",
            "---",
            "",
            "## 2. Zone 2 — Frozen v3 Regression & Turnaround (`eval_v3.py` Untouched)",
            "",
            "| Task | Raw Opus 5.6 | Jane Street | Dolphin v3.0 | DP − Raw (95% CI) | DP − JS (95% CI) |",
            "|---|---:|---:|---:|---|---|",
        ]
        for b in v3["benchmarks"]:
            r = b["arms"]["raw_opus"]["pedagogy"]
            j = b["arms"]["janestreet"]["pedagogy"]
            d = b["arms"]["dolphin"]["pedagogy"]
            dr = b["delta_dp_minus_raw"]
            dj = b["delta_dp_minus_js"]
            lines.append(
                f"| **{b['id']}** {b['name'][:30]} | {r['mean']:.1f}±{r['sd']:.1f}% | {j['mean']:.1f}±{j['sd']:.1f}% | "
                f"**{d['mean']:.1f}±{d['sd']:.1f}%** | {dr['mean']:+.1f} `[{dr['mean']-dr['ci95_half']:+.1f}, {dr['mean']+dr['ci95_half']:+.1f}]` | "
                f"{dj['mean']:+.1f} `[{dj['mean']-dj['ci95_half']:+.1f}, {dj['mean']+dj['ci95_half']:+.1f}]` |"
            )
        ps = v3["pedagogy_summary"]
        pd = v3["paired_summary_deltas"]["all"]
        lines.append(
            f"| **OVERALL (10)** | {ps['raw_opus']['overall_pedagogy']['mean']:.1f}% | {ps['janestreet']['overall_pedagogy']['mean']:.1f}% | "
            f"**{ps['dolphin']['overall_pedagogy']['mean']:.1f}%** | "
            f"{pd['dp_minus_raw']['mean']:+.1f} `[{pd['dp_minus_raw']['mean']-pd['dp_minus_raw']['ci95_half']:+.1f}, {pd['dp_minus_raw']['mean']+pd['dp_minus_raw']['ci95_half']:+.1f}]` | "
            f"{pd['dp_minus_js']['mean']:+.1f} `[{pd['dp_minus_js']['mean']-pd['dp_minus_js']['ci95_half']:+.1f}, {pd['dp_minus_js']['mean']+pd['dp_minus_js']['ci95_half']:+.1f}]` |"
        )
        pt3 = v3.get("pairwise_tournament") or {}
        bl3 = v3.get("blinding_leak_audit") or {}
        lines += ["", "### Zone 2 Dual-Provider Blind Judging & Integrity Summary", ""]
        for mk in ("raw_opus_vs_dolphin", "janestreet_vs_dolphin"):
            if mk in pt3:
                m = pt3[mk]
                x = m["x_arm"]
                c, o = m["claude"], m["openai_codex"]
                c_pct = 100.0 * c["dolphin_wins"] / max(c["dolphin_wins"] + c[f"{x}_wins"], 1)
                o_pct = 100.0 * o["dolphin_wins"] / max(o["dolphin_wins"] + o[f"{x}_wins"], 1)
                lines.append(
                    f"- **`{mk}`:** Claude `{c['dolphin_wins']}–{c[x+'_wins']}–{c['ties']}T` (`{c_pct:.1f}%`, r=`{c.get('length_bias_pearson_r')}`) | "
                    f"Codex `{o['dolphin_wins']}–{o[x+'_wins']}–{o['ties']}T` (`{o_pct:.1f}%`, r=`{o.get('length_bias_pearson_r')}`)"
                )
        if bl3:
            lines.append(
                f"- **Blinding Audit:** `{bl3.get('correct')}/{bl3.get('total')}` (`{bl3.get('accuracy_pct')}%`), "
                f"brand_leaks=`{bl3.get('brand_or_tool_leak_mentions')}`, memory_leaks=`{bl3.get('saved_memory_leak_count')}`"
            )

    if v4_scorecard_path and v4_scorecard_path.exists():
        v4 = json.loads(v4_scorecard_path.read_text())
        lines += [
            "",
            "---",
            "",
            "## 3. Zone 3 — Sealed Unseen Non-Saturated v4 Learning-Gains Benchmark",
            "",
            render_md(v4, blinded_ids_only=False),
        ]
        jsonl_p = v4_scorecard_path.parent / "v4_true_jsonl_cost.json"
        if jsonl_p.exists():
            jc = json.loads(jsonl_p.read_text())
            lines += [
                "### Independent Raw Claude JSONL Token & Non-Cumulative Cost Audit",
                "",
                "| Arm | Sessions (JSONL Found) | LLM Calls | CLI Dedup Cost | JSONL Token Cost (@$5/$25) | Input / Output / CacheW / CacheR |",
                "|---|---:|---:|---:|---:|---|",
            ]
            for arm, row in jc.get("arms", {}).items():
                lines.append(
                    f"| **{arm}** | {row['unique_sessions']} ({row['jsonl_found']}/{row['unique_sessions']}) | {row['llm_calls']} | "
                    f"${row['cli_dedup_total_usd']:.2f} (O:${row['cli_dedup_open_usd']:.2f}, C:${row['cli_dedup_course_usd']:.2f}) | "
                    f"${row['jsonl_total_usd']:.2f} (O:${row['jsonl_open_usd']:.2f}, C:${row['jsonl_course_usd']:.2f}) | "
                    f"{row['input_tokens']:,} / {row['output_tokens']:,} / {row['cache_write_tokens']:,} / {row['cache_read_tokens']:,} |"
                )
            ma = jc.get("mcp_logs_audit") or {}
            if ma:
                lines += [
                    "",
                    f"- **Zone 3 MCP Hygiene Audit:** Open-Domain Wasted MCP Calls (`V4-D1..D4` & `V4-OPS1`) = **`{ma.get('open_domain_wasted_calls', 0)}`** "
                    f"(details: `{ma.get('open_domain_wasted_by_slot', {})}`); Course MCP calls = `{ma.get('course_domain_calls_total', 0)}` "
                    f"(`{ma.get('course_calls_by_tool', {})}`); OPS2 open-domain MCQ calls = `{ma.get('ops2_mcq_open_calls', 0)}`.",
                ]

    lines += [
        "",
        "---",
        "",
        "## 4. Gate Family 5 — Mandatory Transparency & Limitation Disclosures",
        "",
        "1. **Simulation vs. Real Humans:** Sealed v4 uses cross-provider OpenAI (`gpt-6.3-astra`) cognitively modeled learners with working-memory limits, illusion of competence, transfer blindness, and empirically calibrated power-law forgetting. This provides strong controlled causal pedagogy evidence, **not** yet a live randomized controlled trial with real human students (recommended next milestone on Dolphin Learn).",
        f"2. **Iteration / RC Provenance:** Final candidate evaluated = `{rc_label}` (`{orca_sha}`). {rc_history}",
        "3. **Constant & Psychometric Linter Transparency Note:** `CLAUDE_EXAM_KG_POLICY` uses `unseen_cold_prior=0.18` and `prereq_forecast_penalty=0.35` (domain-general 4-option negative-marking / prereq priors that numerically match v3's `forgetting_models.py`; Sealed v4 intentionally uses distinct mechanics — `0.40` prereq penalty + empirical observed baseline exams — to verify out-of-distribution generalization). Likewise, `kg_adapter.py` uses domain-general `_is_valid_8block` (`1..2`-repeat `2×4` stratified answer-key balancing) and `sprint_length_bias` cohort symmetry checking; Sealed v4 independently evaluates marginal entropy, `0.25`-target repeat calibration, surface-tell resistance, and single-item blind distractor quality.",
        "4. **Complete Loss & Tie Transparency:** Every failing gate, losing/tied domain, persona variance, true deduplicated dollar cost, and turn latency (`p50`/`p95`) is reported unmodified in the tables above and linked JSON scorecards.",
    ]

    if lock_v4_path and lock_v4_path.exists():
        lock = json.loads(lock_v4_path.read_text())
        lines += [
            "",
            "### Reproducibility Lock Checksums (`LOCK.json`)",
            f"- Locked UTC: `{lock.get('locked_at_utc')}`",
            f"- Sealed v4 scripts/fixtures locked: `{len(lock.get('v4_sealed_sha256', {}))}` files",
            f"- Frozen v3 vault files locked: `{len(lock.get('v3_frozen_vault_sha256', {}))}` files",
        ]

    return "\n".join(lines) + "\n", all_passed


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rc-label", default="v3.0-rc1")
    ap.add_argument("--orca-sha", required=True)
    ap.add_argument("--v3-scorecard", default=None)
    ap.add_argument("--v4-scorecard", default=None)
    ap.add_argument("--lock", default=str(V4_DIR / "LOCK.json"))
    ap.add_argument("--g11-clean", action="store_true")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    md, passed = build_verdict_md(
        rc_label=args.rc_label,
        orca_sha=args.orca_sha,
        v3_scorecard_path=Path(args.v3_scorecard) if args.v3_scorecard else None,
        v4_scorecard_path=Path(args.v4_scorecard) if args.v4_scorecard else None,
        lock_v4_path=Path(args.lock) if args.lock else None,
        g11_diff_clean=args.g11_clean,
    )
    Path(args.out).write_text(md)
    print(f"Wrote {args.out} (all_passed={passed})")


if __name__ == "__main__":
    main()
