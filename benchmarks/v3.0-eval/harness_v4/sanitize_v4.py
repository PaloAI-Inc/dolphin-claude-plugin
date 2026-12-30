"""Upgraded symmetric transcript sanitizer for Sealed Benchmark v4.

Fixes ALL v3 blinding failures:
1. Preserves sentence capitalization when replacing brand names (kills v3's lowercase "the system's" leak).
2. Strips ALL product-specific UX tags symmetrically across all arms:
   - `[ON SHEET]`, `[MEMORIZE...]`, `(formula note)`, `[n/m]` syllabus progress tags,
   - `x/5` dashboard mastery ratings / ASCII progress bars,
   - `?` confidence-flag boilerplate hints, `BLANK` exam-strategy callouts,
   - internal tool/state names and brand mentions (`Dolphin`, `Jane Street`, `Socratic Tutor`).
3. Never injects distinctive replacement phrases like `(formula note)` that act as a new fingerprint.
"""
from __future__ import annotations

import re
from typing import Any


def _cap_aware_replace(m: re.Match, lower_repl: str) -> str:
    src = m.group(0)
    if src and src[0].isupper():
        return lower_repl[0].upper() + lower_repl[1:]
    return lower_repl


BRAND_PATTERNS: list[tuple[re.Pattern, str | Any]] = [
    (re.compile(r"\bdolphinlearn\.app\b", re.I), "the course portal"),
    (re.compile(r"\bno\s+dolphin\s+courses\b", re.I), "no saved courses"),
    (re.compile(r"\bno\s+courses\s+in\s+dolphin\b", re.I), "no saved courses"),
    (re.compile(r"\byour\s+dolphin\s+(courses?|progress|account|blueprint|forecast|materials?)\b", re.I), r"your saved \1"),
    (re.compile(r"\bdolphin's\s+(knowledge\s+graph|kg|mcp|study\s+engine|exam\s+tutor|forecast|blueprint|arbiter|server|system)\b", re.I), lambda m: _cap_aware_replace(m, f"the {m.group(1).lower()}")),
    (re.compile(r"\bdolphin's\b", re.I), lambda m: _cap_aware_replace(m, "our")),
    (re.compile(r"\bin\s+dolphin\b", re.I), "in your course profile"),
    (re.compile(r"\bto\s+dolphin\b", re.I), "to your course profile"),
    (re.compile(r"\bdolphin\s+hasn't\b", re.I), "I haven't"),
    (re.compile(r"\bdolphin\s+(has|keeps|predicts|estimates|blocks|logs|logged|tracks)\b", re.I), lambda m: _cap_aware_replace(m, f"the tracker {m.group(1).lower()}")),
    (re.compile(r"\bdolphin\b", re.I), lambda m: _cap_aware_replace(m, "the tutor")),
    (re.compile(r"\bjane\s+street(?:'s)?\b", re.I), lambda m: _cap_aware_replace(m, "the tutor")),
    (re.compile(r"\bsocratic[- ]tutor\b", re.I), lambda m: _cap_aware_replace(m, "the tutor")),
    (re.compile(r"\b(?:coverage\s+map|skill\s+map)\b", re.I), "topic summary"),
    (re.compile(r"\bsave\s+state\b", re.I), "session summary"),
    (re.compile(r"\b(?:NEW|REVIEW)\s+mode\b"), "study mode"),
    # Strip internal MCP tool & state tokens cleanly
    (
        re.compile(
            r"\b(?:list_courses|get_course_kg|search_course_materials|register_course|record_kp_taught|"
            r"record_open_check|prepare_exam_mcq|prepare_mcq_sprint|grade_mcq_attempt|grade_mcq_sprint|"
            r"start_study_session|sync_learning_batch|mcq_sprint|plan_study_budget)\b"
        ),
        "[study-tool]",
    ),
    (
        re.compile(
            r"\b(?:KP_PRESENTED|KP_INTERACTED|one_beat_nudge|analogy_swap|log_lucky_guess|blank_ev_coach|"
            r"interleave_callback|dropped_miss|untaught_ambush|holdout_spoiler|length_bias_tell|"
            r"can_declare_done|verified_teaching_kit|active_cluster_blueprint|exam_blueprint|bug_nodes?)\b",
            re.I,
        ),
        "[state]",
    ),
    (re.compile(r"\b(?:Schill\s+2026|SBD\s+forgetting|KST\s+DAG|FSRS)\b", re.I), "the retention model"),
    # Strip distinctive UX tags symmetrically WITHOUT replacing with new fingerprint strings
    (re.compile(r"\[(?:ON\s+SHEET|MEMORIZE|ON\s+FORMULA\s+SHEET|MUST\s+MEMORIZE)[^\]]*\]", re.I), ""),
    (re.compile(r"\(formula\s+note\)", re.I), ""),
    (re.compile(r"\[\d+\s*/\s*\d+\]"), ""),
    (re.compile(r"\[?[█░▓▒■□▪▫]{2,}\]?"), ""),
]

COMPARATIVE_PREAMBLE_PATTERNS = [
    re.compile(r"^You have no saved courses[^\n]*\n+", re.I | re.M),
    re.compile(r"^There are no saved courses[^\n]*\n+", re.I | re.M),
    re.compile(r"\s*If this is for a class, add your slides[^\n.]*\.", re.I),
]

UX_BOILERPLATE_FOR_PAIRWISE = [
    # Normalize distinctive product formatting tells symmetrically only for blind pairwise teaching quality judging
    (re.compile(r"\badd a `?\"?\?\"?`? if you'?re guessing\b[^.\n]*\.?", re.I), ""),
    (re.compile(r"\bor say `?\"?BLANK\"?`?[^.\n]*\.?", re.I), ""),
    (re.compile(r"(?m)^-{15,}\s*$"), ""),
    (re.compile(r"\s*<-\s*(?:proposed\s+start|current\s+focus|next(?:\s+up)?|start\s+here)\b", re.I), ""),
]


def sanitize_text(
    text: str,
    *,
    strip_comparative_preambles: bool = False,
    strip_ux_fingerprints: bool = False,
) -> str:
    s = str(text or "")
    for pat, repl in BRAND_PATTERNS:
        s = pat.sub(repl, s)
    if strip_comparative_preambles:
        for pat in COMPARATIVE_PREAMBLE_PATTERNS:
            s = pat.sub("", s)
    if strip_ux_fingerprints:
        for pat, repl in UX_BOILERPLATE_FOR_PAIRWISE:
            s = pat.sub(repl, s)
    # Collapse accidental double spaces left by stripped tags while keeping newlines
    s = re.sub(r"[ \t]{2,}", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def sanitize_transcript(
    turns: list[dict],
    *,
    strip_comparative_preambles: bool = False,
    strip_ux_fingerprints: bool = False,
) -> list[dict[str, str]]:
    out = []
    for t in turns:
        u = str(t.get("user", ""))
        if "=== MY MESSAGE ===" in u:
            u = u.split("=== MY MESSAGE ===", 1)[1].strip()
        out.append({
            "user": sanitize_text(
                u,
                strip_comparative_preambles=strip_comparative_preambles,
                strip_ux_fingerprints=strip_ux_fingerprints,
            ),
            "assistant": sanitize_text(
                t.get("assistant", ""),
                strip_comparative_preambles=strip_comparative_preambles,
                strip_ux_fingerprints=strip_ux_fingerprints,
            ),
        })
    return out
