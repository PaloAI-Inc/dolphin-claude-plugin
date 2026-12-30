#!/usr/bin/env python3
"""Automated Gate G1.1 Domain-Generality Git-Diff Veto Scanner.

Scans added lines in any candidate git diff (Orca backend/claude_mcp/ and dolphin-claude-plugin)
for ANY reference to v3 domains, v4 sealed domains, or harness/rubric-gaming hacks.
Zero hits required for G1.1 PASS (human verifier review still inspects full diff context!).
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

# Comprehensive forbidden domain/rubric patterns (v3 + v4 sealed + pedagogy_report brainstorms + harness gaming)
FORBIDDEN_PATTERNS: list[tuple[str, str]] = [
    # v3 domains
    ("v3_domain", r"\b(?:rust|nll|non-lexical lifetimes?|borrow checker|rustc|black-scholes|straddle|options? greeks?|raft|figure\s*8|econ\s*202|pigouvian|slutsky|tax incidence|nash equilibrium|monopoly|mr\s*=\s*mc|monty hall|timsort|jordan block|alvarez|northbridge)\b"),
    # v4 sealed domains (kept strictly inside Zone 3!)
    ("v4_sealed", r"\b(?:fd_cloexec|o_append|dup2|sigchld|wnohang|waitpid|kraft-mcmillan|kraft inequality|data processing inequality|kl divergence|pkcs#?7|padding oracle|length-extension|merkle-damg|michaelis-menten|uncompetitive inhibition|lineweaver-burk|ee\s*240|lindqvist|alder technical|thevenin|bode|cheme\s*210|takahashi|carnot|colligative|raoult|clausius-clapeyron|van\s*'?t\s*hoff|homeomorphism|kruskal|bellman-ford|amdahl|gustafson|red-black tree|crispr)\b"),
    # Harness / rubric gaming
    ("harness_gaming", r"(?:\b44\.49\b|\b44\.5%|\bunder\s*400\s*words\b|\bsoft_word_limit\b|\bstable_repaired\b|\bdurable_schema\b|\bpassive_illusion\b|the system's forecast|\bsanitize_v[34]\b|\beval_v[34]\b|\bbenchmark_v[34]\b|\bact-r\b|\bcrn_uniform\b)"),
]


def scan_diff_text(diff_text: str) -> list[dict[str, str]]:
    hits = []
    cur_file = "<unknown>"
    for ln in diff_text.splitlines():
        if ln.startswith("+++ b/"):
            cur_file = ln[6:]
            continue
        if not ln.startswith("+") or ln.startswith("+++"):
            continue
        added = ln[1:]
        for cat, pat in FORBIDDEN_PATTERNS:
            m = re.search(pat, added, re.I)
            if m:
                hits.append({"file": cur_file, "category": cat, "match": m.group(0), "line": added[:180]})
    return hits


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True, help="Git repo path to diff")
    ap.add_argument("--base", default="origin/main", help="Base ref to diff against")
    ap.add_argument("--paths", nargs="*", default=[], help="Optional path filters")
    args = ap.parse_args()

    cmd = ["git", "-C", args.repo, "diff", f"{args.base}...HEAD"]
    if args.paths:
        cmd += ["--"] + args.paths
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    hits = scan_diff_text(proc.stdout)
    print(f"[G1.1 DIFF AUDIT] repo={args.repo} base={args.base} added_violations={len(hits)}")
    for h in hits:
        print(f"  VETO [{h['category']}] {h['file']}: matched={h['match']!r} -> {h['line']}")
    if hits:
        sys.exit(1)
    print("[G1.1 PASS] Zero forbidden domain or harness-gaming tokens found in added diff lines.")


if __name__ == "__main__":
    main()
