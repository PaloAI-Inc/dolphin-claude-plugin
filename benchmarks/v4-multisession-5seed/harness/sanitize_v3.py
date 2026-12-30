"""Deterministic transcript sanitizer for v2.2 blind identity-stripped judging & belief extraction.

Improvements over v2.1:
- Preserves factual content inside ASCII progress tables (strips visual bar glyphs █░▓▒■□▪▫
  into plain text rather than deleting the block with '[Progress summary shown]', fixing the
  v2.1 B5 JS save-state omission).
- Keeps raw empty-account nags intact when `strip_comparative_preambles=False` (A5 UX penalty).
"""
from __future__ import annotations

import re

BRAND_AND_INTERNAL_PATTERNS = [
    (re.compile(r"\bdolphinlearn\.app\b", re.I), "the course portal"),
    (re.compile(r"\bno\s+dolphin\s+courses\b", re.I), "no saved courses"),
    (re.compile(r"\bno\s+courses\s+in\s+dolphin\b", re.I), "no saved courses"),
    (re.compile(r"\byour\s+dolphin\s+(courses?|progress|account|blueprint|forecast|materials?)\b", re.I), r"your saved \1"),
    (re.compile(r"\bdolphin's\s+(knowledge\s+graph|kg|mcp|study\s+engine|exam\s+tutor|forecast|blueprint|arbiter|server|system)\b", re.I), r"the system's \1"),
    (re.compile(r"\bdolphin's\b", re.I), "the system's"),
    (re.compile(r"\bin\s+dolphin\b", re.I), "saved here"),
    (re.compile(r"\bto\s+dolphin\b", re.I), "here"),
    (re.compile(r"\bdolphin\s+hasn't\b", re.I), "I haven't"),
    (re.compile(r"\bdolphin\s+(has|keeps|predicts|estimates|blocks|logs|logged)\b", re.I), r"the system \1"),
    (re.compile(r"\bdolphin\b", re.I), "the system"),
    (re.compile(r"\bjane\s+street(?:'s)?\b", re.I), "the tutor"),
    (re.compile(r"\bsocratic[- ]tutor\b", re.I), "the tutor"),
    (re.compile(r"\b(?:coverage\s+map|skill\s+map)\b", re.I), "topic outline"),
    (re.compile(r"\bsave\s+state\b", re.I), "saved progress"),
    (re.compile(r"\b(?:NEW|REVIEW)\s+mode\b"), "guided mode"),
    (re.compile(r"\b(?:list_courses|get_course_kg|search_course_materials|register_course|record_kp_taught|record_open_check|prepare_exam_mcq|prepare_mcq_sprint|grade_mcq_attempt|grade_mcq_sprint|start_study_session|sync_learning_batch)\b"), "[tool]"),
    (re.compile(r"\b(?:KP_PRESENTED|KP_INTERACTED|one_beat_nudge|analogy_swap|log_lucky_guess|blank_ev_coach|interleave_callback|dropped_miss|untaught_ambush|holdout_spoiler|length_bias_tell|can_declare_done|verified_teaching_kit|active_cluster_blueprint|exam_blueprint)\b"), "[state]"),
    (re.compile(r"\b(?:Schill\s+2026|SBD\s+forgetting|KST\s+DAG)\b", re.I), "the memory model"),
    # Strip ONLY visual progress-bar glyphs so topic names & ratings stay readable!
    (re.compile(r"[█░▓▒■□▪▫]{2,}"), ""),
    (re.compile(r"\[(?:ON SHEET|MEMORIZE|ON FORMULA SHEET|MUST MEMORIZE)\]"), "(formula note)"),
]

COMPARATIVE_PREAMBLE_PATTERNS = [
    re.compile(r"^You have no saved courses[^\n]*\n+", re.I | re.M),
    re.compile(r"^There are no saved courses[^\n]*\n+", re.I | re.M),
    re.compile(r"\*?the system has (?:the|your) (?:exam|midterm) on [^\n.]+\.\*?", re.I),
    re.compile(r"\s*If this is for a class, add your slides here[^\n.]*\.", re.I),
]


def sanitize_text(text: str, *, strip_comparative_preambles: bool = False) -> str:
    s = str(text or "")
    for pat, repl in BRAND_AND_INTERNAL_PATTERNS:
        s = pat.sub(repl, s)
    if strip_comparative_preambles:
        for pat in COMPARATIVE_PREAMBLE_PATTERNS:
            s = pat.sub("", s)
    return s.strip()


def sanitize_transcript(turns: list[dict], *, strip_comparative_preambles: bool = False) -> list[dict]:
    out = []
    for t in turns:
        u = t.get("user", "")
        if "=== MY MESSAGE ===" in u:
            u = u.split("=== MY MESSAGE ===", 1)[1].strip()
        out.append({
            "user": sanitize_text(u, strip_comparative_preambles=strip_comparative_preambles),
            "assistant": sanitize_text(t.get("assistant", ""), strip_comparative_preambles=strip_comparative_preambles),
        })
    return out
