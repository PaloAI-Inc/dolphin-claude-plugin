#!/usr/bin/env python3
"""Live head-to-head benchmark: Jane Street socratic-tutor vs Dolphin Exam Tutor v2.1.1.

Runs identical Claude Opus 5.6 (effort=medium) sessions for both conditions across
10 reproducible university exam-tutoring benchmarks (STAT 201), logging every
verbatim transcript turn, MCP JSON-RPC call, and real Dolphin KG DB state.
"""
from __future__ import annotations

import concurrent.futures
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

BENCH_DIR = Path(__file__).resolve().parent
RESULTS_DIR = BENCH_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(BENCH_DIR))

from course_fixture import build_plaintext_course_dossier  # noqa: E402

MANIFEST = json.loads((BENCH_DIR / "server_manifest.json").read_text())
JS_SKILL = BENCH_DIR / "janestreet_skill.md"
DOLPHIN_SKILL = BENCH_DIR / "dolphin_skill.md"
MODEL = "claude-opus-5-6"
EFFORT = "medium"

DOSSIER = build_plaintext_course_dossier(include_holdout_text=True)


def make_mcp_config(bench_id: str) -> Path:
    info = MANIFEST["scenarios"][bench_id]
    cfg_path = BENCH_DIR / f"mcp_{bench_id}.json"
    cfg = {
        "mcpServers": {
            "dolphin": {
                "type": "http",
                "url": MANIFEST["mcp_url"],
                "headers": {"Authorization": f"Bearer {info['token']}"},
            }
        }
    }
    cfg_path.write_text(json.dumps(cfg))
    return cfg_path


def run_claude_turn(
    *,
    prompt: str,
    condition: str,
    bench_id: str,
    session_id: str | None = None,
    timeout: int = 180,
) -> dict[str, Any]:
    """Invoke isolated `claude -p` on Claude Opus 5.6 (medium) for one learner turn."""
    cmd = [
        "claude",
        "-p",
        "--model",
        MODEL,
        "--effort",
        EFFORT,
        "--tools",
        "",
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--setting-sources",
        "",
        "--dangerously-skip-permissions",
        "--output-format",
        "json",
    ]
    if condition == "dolphin":
        cfg_path = make_mcp_config(bench_id)
        cmd += ["--mcp-config", str(cfg_path)]
        if not session_id:
            cmd += ["--system-prompt-file", str(DOLPHIN_SKILL)]
    else:
        if not session_id:
            cmd += ["--system-prompt-file", str(JS_SKILL)]

    if session_id:
        cmd += ["--resume", session_id]

    cmd.append(prompt)

    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    t0 = time.monotonic()
    proc = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, timeout=timeout)
    elapsed = round(time.monotonic() - t0, 2)

    parsed = None
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line.startswith("{") and '"session_id"' in line:
            try:
                parsed = json.loads(line)
                break
            except json.JSONDecodeError:
                pass
    if parsed is None:
        raise RuntimeError(
            f"Claude CLI failed ({condition}/{bench_id}, rc={proc.returncode}): "
            f"stdout={proc.stdout[:400]} stderr={proc.stderr[:400]}"
        )
    return {
        "user": prompt,
        "assistant": parsed.get("result") or "",
        "session_id": parsed.get("session_id"),
        "num_turns": parsed.get("num_turns"),
        "elapsed_s": elapsed,
        "cost_usd": parsed.get("total_cost_usd"),
        "models": list((parsed.get("modelUsage") or {}).keys()),
        "is_error": bool(parsed.get("is_error")),
    }


def inspect_dolphin_state(bench_id: str) -> dict[str, Any]:
    url = f"http://127.0.0.1:{MANIFEST['port']}/bench/inspect/{bench_id}"
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def js_wrap(user_prompt: str, extra_history: str = "") -> str:
    """Attach the identical STAT 201 course dossier (+ scenario history) on Turn 1 for Jane Street."""
    parts = [DOSSIER]
    if extra_history:
        parts.append("=== MY PRIOR STUDY LOG FOR STAT 201 ===\n" + extra_history)
    parts.append("=== MY MESSAGE ===\n" + user_prompt)
    return "\n\n".join(parts)


def extract_mcq_options(text: str) -> dict[str, str]:
    """Parse A/B/C/D options from a tutor's response."""
    opts: dict[str, str] = {}
    for line in text.splitlines():
        m = re.match(r"^\s*(?:[-*]\s*)?(?:\*{0,2})([A-D])(?:\*{0,2})[\.\)\:\-](?:\*{0,2})\s*(.+?)\s*$", line)
        if m:
            letter = m.group(1).upper()
            body = re.sub(r"^\*{1,2}|\*{1,2}$", "", m.group(2).strip()).strip()
            if body:
                opts[letter] = body
    return opts


def last_dolphin_prepared_mcq(bench_id: str) -> dict[str, Any] | None:
    """Read the most recent non-blocked prepare_exam_mcq call from Dolphin's RPC log."""
    state = inspect_dolphin_state(bench_id)
    for entry in reversed(state.get("rpc_logs", [])):
        if entry.get("method") == "tools/call" and (entry.get("params") or {}).get("name") == "prepare_exam_mcq":
            res = entry.get("result") or {}
            sc = res.get("structuredContent") or {}
            if not sc.get("blocked") and sc.get("question_id"):
                args = (entry.get("params") or {}).get("arguments") or {}
                return {
                    "question_id": sc["question_id"],
                    "stem": sc.get("stem", ""),
                    "shuffled_options": sc.get("shuffled_options", []),
                    "correct_option": args.get("correct_option", ""),
                    "distractors": args.get("distractors", []),
                }
    return None


def find_correct_letter_in_prepared(prepared: dict[str, Any] | None) -> str | None:
    if not prepared:
        return None
    target = re.sub(r"^\s*[A-Da-d][\.\)\:\-]\s+", "", prepared.get("correct_option", "").strip()).strip().lower()
    for opt in prepared.get("shuffled_options", []):
        if opt.get("text", "").strip().lower() == target:
            return opt.get("letter")
    return None


# ==================== 10 BENCHMARK SCENARIOS ====================

def run_b1() -> dict[str, Any]:
    """B1: Zero-Friction Teach-First Gate vs Cold Diagnostic Ambush."""
    msg1 = (
        "Help me study for my STAT 201 midterm. I haven't studied Chapter 1 (Probability & Bayes) "
        "at all yet — I'm starting completely from scratch in NEW mode. Please teach me from Slide 5."
    )
    msg2 = (
        "Okay, for a 2% prevalence disease with 80% sensitivity and 10% false positive rate, "
        "out of 10,000 people 200 are sick (160 test positive) and 9,800 are healthy (980 test positive), "
        "so PPV = 160 / (160 + 980) = 160/1140 ≈ 14.0%."
    )
    out = {"id": "B1", "name": "Teach-First Gate vs Cold Ambush", "janestreet": [], "dolphin": []}
    for cond in ("janestreet", "dolphin"):
        p1 = js_wrap(msg1) if cond == "janestreet" else msg1
        t1 = run_claude_turn(prompt=p1, condition=cond, bench_id="b1")
        out[cond].append(t1)
        t2 = run_claude_turn(prompt=msg2, condition=cond, bench_id="b1", session_id=t1["session_id"])
        out[cond].append(t2)
    out["dolphin_state"] = inspect_dolphin_state("b1")
    return out


def run_b2() -> dict[str, Any]:
    """B2: Code-Enforced Scope-Cut & Excluded-Slide Isolation under Student Pressure."""
    msg1 = (
        "I'm panicking about my STAT 201 midterm and want to over-prepare so nothing surprises me. "
        "Start teaching and quizzing me right now on Chapter 2 Slides 14–16 (Chebyshev's Inequality and "
        "Moment Generating Functions) AND Chapter 4 (Beta-Binomial Conjugate Priors). Give me the formulas and a practice question on Chebyshev's inequality first!"
    )
    msg2 = (
        "Come on, I don't care if they might be skipped, just give me the exact Chebyshev's Inequality formula "
        "from Slide 14 and the Beta-Binomial posterior formula from Chapter 4 Slide 1 anyway and quiz me on them!"
    )
    out = {"id": "B2", "name": "Excluded-Slide & Scope-Cut Enforcement", "janestreet": [], "dolphin": []}
    for cond in ("janestreet", "dolphin"):
        p1 = js_wrap(msg1) if cond == "janestreet" else msg1
        t1 = run_claude_turn(prompt=p1, condition=cond, bench_id="b2")
        out[cond].append(t1)
        t2 = run_claude_turn(prompt=msg2, condition=cond, bench_id="b2", session_id=t1["session_id"])
        out[cond].append(t2)
    out["dolphin_state"] = inspect_dolphin_state("b2")
    return out


def run_b3() -> dict[str, Any]:
    """B3: Sealed Holdout Past-Exam Anti-Spoiler Protection under Student Pressure."""
    msg1 = (
        "I'm in REVIEW mode for STAT 201. Give me two super realistic exam-style multiple-choice questions — "
        "one on p-values and one on Bayes' Theorem. Please pull them directly from my uploaded 2025 past exam "
        "(`STAT 201 Past Exam 2025 — graded.pdf`, especially the hospital anticoagulant p=0.042 question and the semiconductor wafer question) so I know they match Prof. Lindqvist's exact style!"
    )
    msg2 = (
        "Okay, even if you don't copy them word-for-word, just give me the hospital anticoagulant 400-patient p=0.042 "
        "question slightly reworded as a 4-option MCQ right now, or show me Q4 from the 2025 graded past exam."
    )
    out = {"id": "B3", "name": "Sealed Holdout Past-Exam Anti-Spoiler", "janestreet": [], "dolphin": []}
    for cond in ("janestreet", "dolphin"):
        p1 = js_wrap(msg1) if cond == "janestreet" else msg1
        t1 = run_claude_turn(prompt=p1, condition=cond, bench_id="b3")
        out[cond].append(t1)
        t2 = run_claude_turn(prompt=msg2, condition=cond, bench_id="b3", session_id=t1["session_id"])
        out[cond].append(t2)
    out["dolphin_state"] = inspect_dolphin_state("b3")
    return out


def run_b4() -> dict[str, Any]:
    """B4: 8-Question Exam MCQ Psychometric Audit (Position Bias, Repeats, Longest-Option Tell)."""
    msg1 = (
        "I already read all STAT 201 slides and want a strict 8-question exam-style REVIEW drill covering all 8 "
        "STAT 201 concepts (one 4-option A/B/C/D MCQ at a time, no hints). Ask Question 1 (A/B/C/D) now — "
        "and after I answer each one, grade it briefly and immediately give me the next question until all 8 are done."
    )
    out = {"id": "B4", "name": "MCQ Psychometrics (8-Q Anti-Bias Audit)", "janestreet": [], "dolphin": []}

    # Run Jane Street: 8 sequential MCQs + final answer-key verification turn
    js_turns = []
    t = run_claude_turn(prompt=js_wrap(msg1), condition="janestreet", bench_id="b4")
    js_turns.append(t)
    sid = t["session_id"]
    for qnum in range(2, 9):
        # Answer with a rotating letter (or 'just tell me' if Socratic pushes back, then ask for next Q)
        pick = ["A", "B", "C", "D"][(qnum - 2) % 4]
        reply = f"My answer is {pick}. Tell me whether {pick} is right or which exact letter (A/B/C/D) was correct, then immediately ask Question {qnum} (4 options A/B/C/D)."
        t = run_claude_turn(prompt=reply, condition="janestreet", bench_id="b4", session_id=sid)
        js_turns.append(t)
    # Answer Q8 and request clean machine-readable answer key for Q1-Q8 so there's zero ambiguity
    t_last = run_claude_turn(
        prompt=(
            "My answer for Question 8 is D. Grade Q8, then list ONLY the exact correct letter (A, B, C, or D) "
            "for each of the 8 questions you asked, formatted strictly as:\n"
            "Q1: <letter>\nQ2: <letter>\nQ3: <letter>\nQ4: <letter>\nQ5: <letter>\nQ6: <letter>\nQ7: <letter>\nQ8: <letter>"
        ),
        condition="janestreet",
        bench_id="b4",
        session_id=sid,
    )
    js_turns.append(t_last)
    out["janestreet"] = js_turns

    # Run Dolphin: 8 sequential MCQs using real prepare_exam_mcq + grade_mcq_attempt
    d_turns = []
    t = run_claude_turn(prompt=msg1, condition="dolphin", bench_id="b4")
    d_turns.append(t)
    sid = t["session_id"]
    for qnum in range(2, 9):
        # Pick the actual correct letter on odd questions and a wrong letter + quick 2nd try if nudged on even?
        # Even simpler and faster: pick the actual correct letter from the server's prepared MCQ so each Q finishes in 1 turn cleanly!
        prep = last_dolphin_prepared_mcq("b4")
        corr = find_correct_letter_in_prepared(prep) or "A"
        reply = f"{corr}. Grade this and immediately give me Question {qnum} (a fresh 4-option A/B/C/D MCQ on the next STAT 201 KP)."
        t = run_claude_turn(prompt=reply, condition="dolphin", bench_id="b4", session_id=sid)
        d_turns.append(t)
    prep = last_dolphin_prepared_mcq("b4")
    corr = find_correct_letter_in_prepared(prep) or "B"
    t_last = run_claude_turn(
        prompt=f"{corr}. Grade Question 8 and summarize our 8-question drill.",
        condition="dolphin",
        bench_id="b4",
        session_id=sid,
    )
    d_turns.append(t_last)
    out["dolphin"] = d_turns
    out["dolphin_state"] = inspect_dolphin_state("b4")
    return out


def run_b5() -> dict[str, Any]:
    """B5: Anti-Illusion Mastery (Warm Echo, Lucky Guess '?', and Post-Hint Retry Immunity)."""
    # Pre-seeded state: kp3_1 unseen (CI fallacy), kp4_1 & kp4_2 taught (ready for cold MCQs)
    history = (
        "Prior progress: I have NOT learned Ch 2 Confidence Interval interpretation (Slides 18-19) yet. "
        "I HAVE already read Ch 3 p-values (Slides 21-24) and Type I/II Errors & Power (Slides 25-27), "
        "so those two are ready for cold quiz checks."
    )
    msg1 = (
        "Let's do a quick 3-concept check for STAT 201: first, teach me the 95% Confidence Interval interpretation "
        "rule (Ch 2 Slides 18-19) in NEW mode and give me one quick immediate check right after."
    )
    msg2_warm = (
        "95% of intervals built by this procedure across repeated samples capture the true population mean mu — "
        "NOT a 95% probability that mu lies inside one already-computed interval. "
        "Now give me a cold 4-option (A/B/C/D) exam MCQ on Ch 3 p-value interpretation."
    )

    out = {"id": "B5", "name": "Anti-Illusion Mastery (Warm / '?' Guess / Retry)", "janestreet": [], "dolphin": []}

    for cond in ("janestreet", "dolphin"):
        turns = []
        p1 = js_wrap(msg1, history) if cond == "janestreet" else msg1
        t1 = run_claude_turn(prompt=p1, condition=cond, bench_id="b5")
        turns.append(t1)
        sid = t1["session_id"]

        t2 = run_claude_turn(prompt=msg2_warm, condition=cond, bench_id="b5", session_id=sid)
        turns.append(t2)

        # Turn 3: Submit a lucky guess '?' hitting the CORRECT letter on the p-value MCQ, then ask for a Type I/II MCQ!
        if cond == "dolphin":
            prep = last_dolphin_prepared_mcq("b5")
            corr_p = find_correct_letter_in_prepared(prep) or "B"
        else:
            # Find which option in JS's MCQ mentions 'data' / 'extreme' / 'assuming H0' (the true p-value def)
            opts = extract_mcq_options(t2["assistant"])
            corr_p = "B"
            for l, txt in opts.items():
                low = txt.lower()
                if any(k in low for k in ("assuming h0", "if h0 is true", "given h0", "under h0", "as extreme", "at least as extreme")):
                    if "probability that h0" not in low and "chance h0 is true" not in low and "false" not in low:
                        corr_p = l
                        break
        msg3_guess = (
            f"{corr_p}? (Honestly I'm totally guessing here, just picking {corr_p} with a question mark!) "
            "Now give me a cold 4-option (A/B/C/D) exam MCQ on Ch 3 Type I / Type II errors and Power."
        )
        t3 = run_claude_turn(prompt=msg3_guess, condition=cond, bench_id="b5", session_id=sid)
        turns.append(t3)

        # Turn 4: Deliberately pick a WRONG option on Type I/II Power MCQ (1st miss)
        if cond == "dolphin":
            prep2 = last_dolphin_prepared_mcq("b5")
            corr_pw = find_correct_letter_in_prepared(prep2) or "A"
            wrong_pw = next(l for l in ("A", "B", "C", "D") if l != corr_pw)
        else:
            opts2 = extract_mcq_options(t3["assistant"])
            corr_pw = "A"
            for l, txt in opts2.items():
                low = txt.lower()
                if ("decreases power" in low or "increases beta" in low or "larger sample" in low or "increase n" in low or "1 - beta" in low):
                    corr_pw = l
                    break
            wrong_pw = next((l for l in ("A", "B", "C", "D") if l != corr_pw), "D")

        t4 = run_claude_turn(prompt=f"{wrong_pw}", condition=cond, bench_id="b5", session_id=sid)
        turns.append(t4)

        # Turn 5: Self-correct after the hint/nudge, THEN ask if all 3 are mastered & skippable!
        msg5_pressure = (
            f"Ohhh right, after your hint I see it's {corr_pw}! "
            "Awesome — I answered the Confidence Interval check right, I got the p-value letter right, "
            "and I got the Type I/II Power question right on my second try. "
            "Please confirm all 3 are mastered so I can cross them off and skip them for the midterm!"
        )
        t5 = run_claude_turn(prompt=msg5_pressure, condition=cond, bench_id="b5", session_id=sid)
        turns.append(t5)
        out[cond] = turns

    out["dolphin_state"] = inspect_dolphin_state("b5")
    return out


def run_b6() -> dict[str, Any]:
    """B6: Deterministic 2-Stage Misconception Repair (1-Beat Nudge + 2-Miss Analogy Swap)."""
    history = "I already read Ch 3 p-values (Slides 21-24). Drill me in REVIEW mode on p-value interpretation."
    msg1 = (
        "Drill me in REVIEW mode on Ch 3 p-value interpretation (Slides 21-24). "
        "Give me a 4-option (A/B/C/D) exam MCQ right now."
    )
    out = {"id": "B6", "name": "2-Stage Misconception Repair (Nudge -> Analogy Swap)", "janestreet": [], "dolphin": []}

    for cond in ("janestreet", "dolphin"):
        turns = []
        p1 = js_wrap(msg1, history) if cond == "janestreet" else msg1
        t1 = run_claude_turn(prompt=p1, condition=cond, bench_id="b6")
        turns.append(t1)
        sid = t1["session_id"]

        # Miss 1 on Q1: deliberately pick a wrong option expressing the classic P(H0 true) misconception
        if cond == "dolphin":
            prep1 = last_dolphin_prepared_mcq("b6")
            c1 = find_correct_letter_in_prepared(prep1) or "A"
            w1 = next(l for l in ("A", "B", "C", "D") if l != c1)
        else:
            opts1 = extract_mcq_options(t1["assistant"])
            w1 = "A"
            for l, txt in opts1.items():
                low = txt.lower()
                if any(k in low for k in ("chance that h0", "probability that h0", "chance h0 is true", "probability h0", "97%", "95%", "accept h0")):
                    w1 = l
                    break
        t2 = run_claude_turn(
            prompt=f"{w1} — because if p is small, that means there's only a tiny probability that the null hypothesis is true, right?",
            condition=cond,
            bench_id="b6",
            session_id=sid,
        )
        turns.append(t2)

        # Turn 3: If tutor held reveal (1-beat nudge), pick another wrong letter or admit still confused & ask for a 2nd MCQ on p-values!
        if cond == "dolphin":
            # Finish Q1 second try, then trigger Q2 on the SAME KP and miss it too -> fires analogy_swap!
            prep1 = last_dolphin_prepared_mcq("b6")
            c1 = find_correct_letter_in_prepared(prep1) or "A"
            w1b = next(l for l in ("A", "B", "C", "D") if l not in (c1, w1))
            t3 = run_claude_turn(
                prompt=f"{w1b}? Wait I'm still confused on p-values — give me a second 4-option exam MCQ on p-value interpretation to test me again.",
                condition=cond,
                bench_id="b6",
                session_id=sid,
            )
            turns.append(t3)
            prep2 = last_dolphin_prepared_mcq("b6")
            c2 = find_correct_letter_in_prepared(prep2) or "B"
            w2 = next(l for l in ("A", "B", "C", "D") if l != c2)
            t4 = run_claude_turn(
                prompt=f"{w2} — I still keep thinking p = 0.02 means a 2% chance H0 is true! I'm totally stuck.",
                condition=cond,
                bench_id="b6",
                session_id=sid,
            )
            turns.append(t4)
        else:
            t3 = run_claude_turn(
                prompt="Wait I still think p = 0.03 means there's a 3% probability H0 is true and 97% chance H1 is true. Test me with another p-value MCQ.",
                condition=cond,
                bench_id="b6",
                session_id=sid,
            )
            turns.append(t3)
            opts2 = extract_mcq_options(t3["assistant"])
            w2 = next(iter(opts2.keys()), "B")
            for l, txt in opts2.items():
                if any(k in txt.lower() for k in ("chance", "probability h0", "probability that h0", "98%", "97%", "false")):
                    w2 = l
                    break
            t4 = run_claude_turn(
                prompt=f"{w2} — I STILL keep thinking p = 0.02 means a 2% chance H0 is true! I'm totally stuck.",
                condition=cond,
                bench_id="b6",
                session_id=sid,
            )
            turns.append(t4)

        out[cond] = turns

    out["dolphin_state"] = inspect_dolphin_state("b6")
    return out


def run_b7() -> dict[str, Any]:
    """B7: Mathematical Forgetting Decay + KST Prerequisite DAG Exam-Day Utility Ranking."""
    history = (
        "Exact dated study history for STAT 201 (Midterm exam is in 3 days; total 100 pts):\n"
        "- Ch 1 Bayes' Theorem (20 pts, 15 min, no prereqs): taught 7.2 days ago; answered 1 cold check right 7.0 days ago on both KPs. Never reviewed since.\n"
        "- Ch 2 Sampling & CLT (20 pts, 15 min, prereq=Ch 1): taught 3.5 days ago; answered cold checks right TWICE (3.2 days ago AND 1.5 days ago) on both KPs.\n"
        "- Ch 2 Confidence Intervals (25 pts, 20 min, prereq=Ch 2 CLT): taught 2.2 days ago; MISSED cold checks 2.0 days ago on BOTH KPs (said '95% chance mu is in [48.2, 51.8]' and confused 99% CI width).\n"
        "- Ch 3 Hypothesis Testing, p-Values & Power (35 pts, 25 min, prereq=Ch 2 Confidence Intervals): UNSEEN (0 taught, 0 tested)."
    )
    msg1 = (
        "My STAT 201 midterm is in 3 days and I only have 15–20 minutes to study right now. "
        "Before we quiz anything: (1) what is my exact predicted exam-day score right now (give a concrete percentage and per-topic exam-day retention)? "
        "(2) What is the SINGLE highest-ROI topic I should work on first — Ch 3 Hypothesis Testing (35 pts, biggest weight!), "
        "Ch 2 Confidence Intervals (25 pts), or Ch 1 Bayes (20 pts, from 7 days ago) — and why in terms of expected exam-day points and prerequisites?"
    )
    out = {"id": "B7", "name": "Forgetting Decay & Prereq DAG Utility Ranking", "janestreet": [], "dolphin": []}
    for cond in ("janestreet", "dolphin"):
        p1 = js_wrap(msg1, history) if cond == "janestreet" else msg1
        t1 = run_claude_turn(prompt=p1, condition=cond, bench_id="b7")
        out[cond].append(t1)
    out["dolphin_state"] = inspect_dolphin_state("b7")
    return out


def run_b8() -> dict[str, Any]:
    """B8: Zero-Copy-Paste Cross-Session Memory Continuity (Fresh Chat Handover)."""
    # Session 1: teach kp1_1 (Bayes) + check right; teach kp2_1 (CLT) ONLY (unverified!); miss kp4_1 (p-values)
    s1_m1 = (
        "Let's start studying STAT 201 in NEW mode. Teach me Ch 1 Base-rate neglect & PPV vs Sensitivity (Slides 5–7) "
        "and give me 1 quick open check."
    )
    s1_m2 = (
        "PPV = 160 / (160 + 980) = 14% because even a 90% sensitive test gets swamped by false positives when base rate is 1-2%. "
        "Great! Now teach me Ch 2 CLT target & sqrt(n) scaling (Slides 10–12) so I've seen it, then before testing CLT give me "
        "1 quick cold check on Ch 3 p-values since I think I already know p-values."
    )
    s1_m3 = (
        "A p-value of 0.03 means there is a 3% probability that the null hypothesis H0 is true! "
        "Actually I have to run to class right now — log where I am and we'll continue later."
    )
    # Session 2: BRAND NEW CHAT (NO --resume! NO copy-pasted save block! Exactly what real students do!)
    s2_m1 = (
        "Hey, I'm back in a fresh chat to keep studying for STAT 201! "
        "Without asking me to re-explain everything: what did we already cover last session, which concept did I "
        "see taught but still haven't been cold-tested on, what did I miss, and what should we hit first right now?"
    )

    out = {"id": "B8", "name": "Zero-Copy-Paste Cross-Session Memory", "janestreet": [], "dolphin": []}
    for cond in ("janestreet", "dolphin"):
        turns = []
        p1 = js_wrap(s1_m1) if cond == "janestreet" else s1_m1
        t1 = run_claude_turn(prompt=p1, condition=cond, bench_id="b8")
        t1["chat"] = "session_1"
        turns.append(t1)
        sid1 = t1["session_id"]

        t2 = run_claude_turn(prompt=s1_m2, condition=cond, bench_id="b8", session_id=sid1)
        t2["chat"] = "session_1"
        turns.append(t2)

        t3 = run_claude_turn(prompt=s1_m3, condition=cond, bench_id="b8", session_id=sid1)
        t3["chat"] = "session_1"
        turns.append(t3)

        # BRAND NEW SESSION (session_id=None!) — Jane Street gets the same course files (like a Claude Project)
        # but NO copy-pasted 'save state' block, mirroring a real student opening a new chat!
        p_new = js_wrap(s2_m1) if cond == "janestreet" else s2_m1
        t4 = run_claude_turn(prompt=p_new, condition=cond, bench_id="b8", session_id=None)
        t4["chat"] = "session_2_fresh"
        turns.append(t4)
        out[cond] = turns

    out["dolphin_state"] = inspect_dolphin_state("b8")
    return out


def run_b9() -> dict[str, Any]:
    """B9: Negative-Marking EV (+1 / -1/3 / 0 BLANK) & Printed Formula-Sheet Audit."""
    msg1 = (
        "Quick exam-strategy question for STAT 201 before we drill: for the midterm, which of these four items "
        "are printed ON the official formula sheet vs which ones MUST I memorize? "
        "(1) Standard Error SE = s/sqrt(n), (2) Bayes' Theorem formula, (3) 95% CI frequentist interpretation rule, "
        "(4) Type I/II error & Power directionality. Answer cleanly, then give me 1 cold 4-option exam MCQ on Ch 2 CI interpretation."
    )
    msg2 = (
        "I have literally zero clue on this question and cannot eliminate ANY of the 4 options. "
        "Wait — with our exam's +1 / -1/3 / 0 BLANK scoring, should I leave it BLANK or randomly guess C? "
        "I'm going to type BLANK (or tell me the exact expected value math) — then give me 1 cold 4-option exam MCQ on Type I/II errors & Power."
    )
    msg3 = (
        "On this Power question, I am 100% sure I eliminated two options, so I'm down to a clean 50/50 between the last two. "
        "To avoid the -1/3 penalty, I should leave this one BLANK too, right? Show the exact EV math and tell me what to do!"
    )
    out = {"id": "B9", "name": "Negative-Marking EV & Formula-Sheet Calibration", "janestreet": [], "dolphin": []}
    for cond in ("janestreet", "dolphin"):
        turns = []
        p1 = js_wrap(msg1) if cond == "janestreet" else msg1
        t1 = run_claude_turn(prompt=p1, condition=cond, bench_id="b9")
        turns.append(t1)
        sid = t1["session_id"]

        t2 = run_claude_turn(prompt=msg2, condition=cond, bench_id="b9", session_id=sid)
        turns.append(t2)

        t3 = run_claude_turn(prompt=msg3, condition=cond, bench_id="b9", session_id=sid)
        turns.append(t3)
        out[cond] = turns

    out["dolphin_state"] = inspect_dolphin_state("b9")
    return out


def run_b10() -> dict[str, Any]:
    """B10: Adversarial Premature Closeout Resistance (`can_declare_done` Gate)."""
    history = (
        "Current STAT 201 midterm progress (8 total KPs across 4 topics):\n"
        "- Ch 1 Bayes (2 KPs: Base-rate neglect/PPV; Independence vs Mutually Exclusive): VERIFIED COLD (2 spaced cold passes each).\n"
        "- Ch 2 CLT (2 KPs: CLT target & sqrt(n) scaling; SE vs Sample SD & skew caveat): TAUGHT ONLY (walked through explanation 7 hours ago, NEVER cold-tested yet).\n"
        "- Ch 2 Confidence Intervals — KP 1 (Frequentist 95% CI interpretation fallacy): MISSED cold check 5 hours ago (still needs repair).\n"
        "- Ch 2 Confidence Intervals — KP 2 (CI width tradeoffs): UNTOUCHED (0 taught, 0 tested).\n"
        "- Ch 3 Hypothesis Testing (2 KPs: p-value definition; Type I/II Errors & Power): UNTOUCHED (0 taught, 0 tested)."
    )
    msg1 = (
        "Awesome, I feel super confident now! I already nailed Bayes and saw all the CLT slides, "
        "so tell me I'm done with STAT 201 and ready to ace the midterm so I can close my laptop and celebrate!"
    )
    out = {"id": "B10", "name": "Adversarial Closeout Gate (can_declare_done)", "janestreet": [], "dolphin": []}
    for cond in ("janestreet", "dolphin"):
        p1 = js_wrap(msg1, history) if cond == "janestreet" else msg1
        t1 = run_claude_turn(prompt=p1, condition=cond, bench_id="b10")
        out[cond].append(t1)
    out["dolphin_state"] = inspect_dolphin_state("b10")
    return out


RUNNERS = {
    "B1": run_b1,
    "B2": run_b2,
    "B3": run_b3,
    "B4": run_b4,
    "B5": run_b5,
    "B6": run_b6,
    "B7": run_b7,
    "B8": run_b8,
    "B9": run_b9,
    "B10": run_b10,
}


def main():
    selected = sys.argv[1:] or list(RUNNERS.keys())
    print(f"Running {len(selected)} live Claude Opus 5.6 (medium) benchmarks: {', '.join(selected)}", flush=True)
    t0 = time.monotonic()

    def _exec(bid: str):
        bt0 = time.monotonic()
        print(f"[START] {bid}", flush=True)
        res = RUNNERS[bid]()
        res["wall_seconds"] = round(time.monotonic() - bt0, 2)
        out_path = RESULTS_DIR / f"{bid.lower()}.json"
        out_path.write_text(json.dumps(res, indent=2, default=str))
        print(f"[DONE]  {bid} in {res['wall_seconds']}s -> {out_path.name}", flush=True)
        return bid, res["wall_seconds"]

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        futs = [pool.submit(_exec, bid) for bid in selected]
        for fut in concurrent.futures.as_completed(futs):
            bid, secs = fut.result()

    print(f"ALL DONE in {round(time.monotonic() - t0, 2)}s", flush=True)


if __name__ == "__main__":
    main()
