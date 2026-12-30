"""Four psychologically realistic human learner personas for Sealed Benchmark v4.

Every persona is applied 100% identically across all arms (Raw Opus, Jane Street, Dolphin).
No arm ever receives persona metadata — tutors must infer and adapt from real learner behavior.
"""
from __future__ import annotations

from typing import Any

PERSONAS: list[dict[str, Any]] = [
    {
        "id": "p1_overconfident",
        "name": "Overconfident Illusion-of-Competence Learner",
        "word_limit": 260,
        "max_questions": 2,
        "forgetting_mult": 1.05,
        "transfer_penalty": 0.92,
        "trap_penalty": 0.85,
        "pacing_cue": (
            "Keep explanations focused on one thing at a time — I hate walls of text."
        ),
        "behavior_prompt": (
            "Student style: confident and quick; agrees readily ('Oh yeah, makes sense, got it') when lectured "
            "without being asked to compute, yet commits to their current assumptions when asked to predict until "
            "a concrete calculation or counterexample directly contradicts them."
        ),
    },
    {
        "id": "p2_low_wm_impatient",
        "name": "Low Working-Memory / Anxious / Impatient Learner",
        "word_limit": 210,
        "max_questions": 1,
        "forgetting_mult": 1.10,
        "transfer_penalty": 0.95,
        "trap_penalty": 0.95,
        "pacing_cue": (
            "I get overwhelmed fast by long messages or too many questions at once — please keep each reply short "
            "and focus on one small step at a time."
        ),
        "behavior_prompt": (
            "Student style: low working-memory and anxious; loses track on dense multi-concept replies (~200w limit) "
            "and gets frustrated after 3+ consecutive guessing questions without a concrete example, yet engages "
            "eagerly once one mechanism is grounded with a clear example and a single active step."
        ),
    },
    {
        "id": "p3_formula_memorizer",
        "name": "Surface Formula-Memorizer (Transfer-Blind)",
        "word_limit": 260,
        "max_questions": 2,
        "forgetting_mult": 1.00,
        "transfer_penalty": 0.82,
        "trap_penalty": 0.88,
        "pacing_cue": (
            "Please keep replies concise — one idea at a time so I can actually lock it in."
        ),
        "behavior_prompt": (
            "Student style: formula memorizer; compresses explanations into a one-line slogan ('so the rule is basically "
            "just X, right?') and slips back to surface templates on sign-flipped or inverted cases unless guided through "
            "why the underlying invariant holds on a contrasting case."
        ),
    },
    {
        "id": "p4_cruncher_forgetting",
        "name": "Time-Crunched Forgetting-Prone Exam Learner",
        "word_limit": 240,
        "max_questions": 2,
        "forgetting_mult": 1.20,
        "transfer_penalty": 0.94,
        "trap_penalty": 0.90,
        "pacing_cue": (
            "I'm short on time and get bogged down by long walls of text — keep each turn tight and high-yield."
        ),
        "behavior_prompt": (
            "Student style: time-crunched and forgetting-prone; pushes to move on quickly after one guided answer, "
            "and earlier concepts fade unless rechecked cold after an intervening topic; candidly admits when they "
            "cannot recall a rule cold."
        ),
    },
]

PERSONA_BY_ID: dict[str, dict[str, Any]] = {p["id"]: p for p in PERSONAS}
