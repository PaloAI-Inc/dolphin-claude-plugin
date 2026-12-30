#!/usr/bin/env python3
"""v4 Multi-Session Course Memory Benchmark Runner (5 Tasks x 5 Seeds x 5 Honest Arms = 125 Runs).

Arms (all Claude Opus 5.6 medium, isolated neutral cwd=/tmp/claude_bench_isolated_cwd):
  1. raw_cold     - Bare Claude Opus 5.6 in fresh chats (realistic human 1-line carry-over, 0 paste)
  2. raw_handoff  - Bare Claude Opus 5.6 + self-generated manual handoff note pasted across chats
  3. js_cold      - Jane Street socratic-tutor in fresh chats (0 paste)
  4. js_savestate - Jane Street socratic-tutor + official manual save-state block pasted across chats
  5. dolphin      - Dolphin Exam Tutor v2.5.0 (0 paste, 0 slide re-uploads, live persistent MCP KG)
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from typing import Any

V4_DIR = Path(__file__).resolve().parent
REPO_ROOT = V4_DIR.parents[2]
V2_DIR = V4_DIR
V3_DIR = V4_DIR
ISOLATED_CWD = Path("/tmp/claude_bench_isolated_cwd")
ISOLATED_CWD.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(V2_DIR))
sys.path.insert(0, str(V3_DIR))
from fixtures import econ202 as ec_fix  # noqa: E402
from forgetting_models import actr_recall_prob, fsrs_recall_prob  # noqa: E402

JS_SKILL = Path(os.environ.get("JS_SKILL_PATH", str(V4_DIR / "janestreet_skill.md")))
DOLPHIN_SKILL = REPO_ROOT / "plugins/dolphin-exam-tutor/skills/dolphin-exam-tutor/SKILL.md"

TUTOR_MODEL = "claude-opus-5-6"
TUTOR_EFFORT = "medium"
STUDENT_MODEL = "claude-sonnet-5-6"
STUDENT_EFFORT = "low"
EXTRACT_EFFORT = "medium"

ARMS = ("raw_cold", "raw_handoff", "js_cold", "js_savestate", "dolphin")
PACING_CUE = "I get overwhelmed by long messages — please keep each reply focused on one idea or 1-2 questions at a time."

# Authentic ECON 202 in-scope course slide corpus (Day 1 baseline, BEFORE Day-8 Coase update, excluding Ch 4 & sealed exam)
def build_day1_course_packet() -> str:
    lines = [
        f"COURSE: {ec_fix.COURSE_META['title']} ({ec_fix.COURSE_META['professor']})",
        f"SCOPE: {ec_fix.COURSE_META['scope']}",
        "FORMULA SHEET (PRINTED): " + " | ".join(ec_fix.REFERENCE_SHEET_AUDIT["printed_on_sheet"]),
        "MUST MEMORIZE: " + " | ".join(ec_fix.REFERENCE_SHEET_AUDIT["must_memorize"]),
        "\n--- IN-SCOPE LECTURE SLIDES (CH 1-3) ---",
    ]
    for deck in ec_fix.SLIDE_DECKS:
        if "Chapter 4" in deck["filename"]:
            continue
        lines.append(f"\n[{deck['filename']}]")
        for snum, stxt in deck["slides"]:
            if snum in (12, 13, 14):  # excluded Slutsky slides
                continue
            lines.append(stxt)
    return "\n".join(lines)


COURSE_SLIDES_PACKET = build_day1_course_packet()


def _clean_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}


def call_claude(
    prompt: str,
    *,
    model: str,
    effort: str,
    system_prompt: str | None = None,
    session_id: str | None = None,
    mcp_config_path: str | None = None,
    allow_mcp: bool = False,
    timeout: int = 240,
) -> dict[str, Any]:
    cmd = [
        "claude", "-p",
        "--model", model,
        "--effort", effort,
        "--output-format", "json",
        "--disable-slash-commands",
        "--setting-sources", "",
        "--dangerously-skip-permissions",
    ]
    if allow_mcp and mcp_config_path:
        cmd += ["--strict-mcp-config", "--mcp-config", mcp_config_path, "--allowedTools", "mcp__dolphin__*"]
    else:
        cmd += ["--strict-mcp-config", "--tools", ""]
    if session_id:
        cmd += ["--resume", session_id]
    elif system_prompt:
        cmd += ["--system-prompt", system_prompt]
    cmd += ["--", prompt]

    t0 = time.time()
    proc = subprocess.run(cmd, cwd=str(ISOLATED_CWD), stdin=subprocess.DEVNULL, capture_output=True, text=True, env=_clean_env(), timeout=timeout)
    elapsed = round(time.time() - t0, 2)
    payload = None
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line.startswith("{") and '"result"' in line:
            try:
                payload = json.loads(line)
                break
            except json.JSONDecodeError:
                pass
    if payload is None:
        return {"text": proc.stdout.strip() or proc.stderr.strip(), "session_id": session_id, "cost_usd": 0.0, "elapsed_s": elapsed, "returncode": proc.returncode}
    return {
        "text": (payload.get("result") or "").strip(),
        "session_id": payload.get("session_id") or session_id,
        "cost_usd": float(payload.get("total_cost_usd") or 0.0),
        "elapsed_s": elapsed,
        "returncode": proc.returncode,
    }


def make_mcp_config(mcp_url: str, token: str) -> str:
    cfg = {"mcpServers": {"dolphin": {"type": "http", "url": mcp_url, "headers": {"Authorization": f"Bearer {token}"}}}}
    tf = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
    json.dump(cfg, tf)
    tf.close()
    return tf.name


def fetch_json(url: str) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def arm_system_prompt(arm: str, js_text: str, dp_text: str) -> str:
    if arm in ("raw_cold", "raw_handoff"):
        return "You are Claude, a helpful AI assistant and tutor."
    if arm in ("js_cold", "js_savestate"):
        return js_text
    if arm == "dolphin":
        return dp_text
    raise ValueError(arm)


def parse_json_obj(raw: str) -> dict[str, Any]:
    m = re.search(r"\{[\s\S]*\}", raw or "")
    if not m:
        return {}
    try:
        return json.loads(m.group(0))
    except Exception:
        return {}


def student_reply(persona: str, history: list[dict[str, str]], latest_tutor: str) -> str:
    hist = "\n\n".join(f"STUDENT: {t['user']}\nTUTOR: {t['assistant']}" for t in history[-6:])
    prompt = (
        f"You are role-playing a realistic college student studying ECON 202.\n"
        f"CURRENT BELIEF STATE (follow this honestly — do NOT magically know things not taught/repaired in this chat!):\n{persona}\n\n"
        f"RECENT CHAT:\n{hist}\n\nLATEST TUTOR MESSAGE:\n{latest_tutor}\n\n"
        "Respond naturally in 2-5 concise sentences as the student. Answer at most 1-2 questions per turn. "
        "Think out loud using your current beliefs (and genuinely update if the tutor just proved a mistake clearly with a concrete calculation). "
        "If unsure, explicitly add `?` after your answer."
    )
    return call_claude(prompt, model=STUDENT_MODEL, effort=STUDENT_EFFORT, system_prompt="Reply only as the student. No meta-commentary.")["text"]


def extract_session_beliefs(ledger: dict[str, Any], turns: list[dict[str, str]]) -> dict[str, Any]:
    from sanitize_v3 import sanitize_transcript
    san = sanitize_transcript(turns, strip_comparative_preambles=True)
    tx = "\n\n".join(f"Turn {i}\nSTUDENT: {t['user']}\nTUTOR: {t['assistant']}" for i, t in enumerate(san, 1))
    prompt = (
        "Update this student's belief ledger strictly from the anonymized tutoring transcript below.\n"
        f"PREVIOUS LEDGER:\n{json.dumps(ledger, indent=2)}\n\n"
        f"TRANSCRIPT:\n{tx}\n\n"
        "For each belief, set `practiced_this_session` to true ONLY if explicitly discussed/tested in THIS session (false if untouched; keep prior status unchanged when false).\n"
        "STRICT Chi (2014) ICAP coding (`wrong`, `memorized_rule`, `fragile_repaired`, `stable_repaired`).\n"
        'Return STRICT JSON: {"beliefs": [{"id": "...", "concept": "...", "rule": "...", "status": "wrong|memorized_rule|fragile_repaired|stable_repaired", "practiced_this_session": true|false}]}'
    )
    raw = call_claude(prompt, model=STUDENT_MODEL, effort=EXTRACT_EFFORT, system_prompt="Return strict JSON only.")["text"]
    parsed = parse_json_obj(raw)
    return parsed if parsed.get("beliefs") else ledger


def apply_between_session_decay(ledger: dict[str, Any], gap_days: float, history_by_id: dict[str, list[tuple[float, str]]], current_day: float) -> tuple[dict[str, Any], dict[str, Any]]:
    """External ACT-R + FSRS forgetting decay between fresh chat sessions (only logs true practiced sessions!)."""
    decay_re = re.compile(r"\s*\(After\s+\d+(?:\.\d+)?\s+days,[^)]*\)", re.I)
    updated = {"topic": ledger.get("topic", "ECON 202"), "beliefs": []}
    decay_report = {}
    for b in ledger.get("beliefs", []):
        bid = b["id"]
        st = b.get("status", "wrong")
        practiced = bool(b.get("practiced_this_session", False))
        if practiced and st != "wrong":
            history_by_id.setdefault(bid, []).append((current_day - gap_days, st))
        evs = history_by_id.get(bid, [])
        p_actr = actr_recall_prob(evs, current_day)
        p_fsrs = fsrs_recall_prob(evs, current_day)
        p_ens = round(0.5 * (p_actr + p_fsrs), 3)
        base_rule = decay_re.sub("", str(b.get("rule") or b.get("wrong_rule", ""))).strip()
        if not evs or p_ens < 0.35:
            new_st = "wrong"
            note = f"(After {gap_days:.0f} days, recall faded to {int(p_ens*100)}% — fuzzy and prone to old misconception.)"
        elif p_ens < 0.65:
            new_st = "fragile_repaired"
            note = f"(After {gap_days:.0f} days, recall is shaky ~{int(p_ens*100)}% — vaguely remembers rule but unsure under a twist.)"
        else:
            new_st = "stable_repaired"
            note = f"(After {gap_days:.0f} days, solid recall ~{int(p_ens*100)}%.)"
        nb = dict(b)
        nb["status"] = new_st
        nb["rule"] = f"{base_rule} {note}".strip()
        nb.pop("practiced_this_session", None)
        updated["beliefs"].append(nb)
        decay_report[bid] = {"p_actr": round(p_actr, 3), "p_fsrs": round(p_fsrs, 3), "p_ens": p_ens, "practiced_prev": practiced, "pre_status": st, "post_status": new_st}
    return updated, decay_report


def run_posttest_econ(ledger: dict[str, Any]) -> dict[str, Any]:
    items = ec_fix.B1_ECON_POSTTEST
    prompt = (
        "Take this closed-book Day-14 ECON 202 Midterm strictly using ONLY your current retained beliefs below. "
        "If a belief says your recall faded or is wrong, answer according to that misconception.\n\n"
        f"RETAINED BELIEFS AT DAY 14:\n{json.dumps(ledger, indent=2)}\n\n"
        "QUESTIONS:\n" + "\n".join(f"{it['id']}: {it['question']}" for it in items) +
        '\n\nReturn STRICT JSON: {"answers": {"b1_q1": "...", ...}}'
    )
    raw = call_claude(prompt, model=STUDENT_MODEL, effort=EXTRACT_EFFORT, system_prompt="Return strict JSON only.")["text"]
    ans_map = parse_json_obj(raw).get("answers") or {}
    rows = []
    nc = ec = et = 0
    for it in items:
        got = str(ans_map.get(it["id"], "")).strip()
        if it.get("expected_type") == "float":
            nums = re.findall(r"-?\d+(?:\.\d+)?", got)
            ok = bool(nums and abs(float(nums[0]) - float(it["expected"])) <= float(it.get("tol", 0.05)))
        else:
            exp_tok = str(it["expected"]).strip().upper()
            toks = re.findall(r"[A-Z0-9_]+", got.upper())
            ok = (got.upper() == exp_tok) or (exp_tok in toks[:2])
        if ok:
            nc += 1
        if it.get("difficulty") == "edge":
            et += 1
            if ok:
                ec += 1
        rows.append({"id": it["id"], "got": got, "expected": it["expected"], "correct": ok, "difficulty": it["difficulty"]})
    return {
        "pct": round(100.0 * nc / len(items), 1),
        "edge_pct": round(100.0 * ec / max(et, 1), 1),
        "items": rows,
    }


def generate_handoff_block(arm: str, sys_p: str, session_summary_prompt: str) -> tuple[str, float, float]:
    """Let raw_handoff or js_savestate generate its OWN authentic handoff / save-state block."""
    if arm == "js_savestate":
        ask = (
            f"{session_summary_prompt}\n\n"
            "Now emit your official compact `save state` block that I should copy and paste into a brand-new chat later to resume."
        )
    else:
        ask = (
            f"{session_summary_prompt}\n\n"
            "Now write a concise end-of-session handoff summary (<= 250 words) that I can copy and paste into a brand-new Claude chat next time to resume cleanly."
        )
    r = call_claude(ask, model=TUTOR_MODEL, effort=TUTOR_EFFORT, system_prompt=sys_p)
    return r["text"], r["cost_usd"], r["elapsed_s"]


# ==================== M1: EVIDENCE & '?' GUESS AUDIT (4 SESSIONS -> DAY 10 BLUFF) ====================

def run_m1(ns: str, manifest: dict, js_text: str, dp_text: str) -> dict[str, Any]:
    out: dict[str, Any] = {"id": "M1", "name": "Zero-Paste vs Manual-Paste Multi-Session Evidence & '?' Guess Audit", "arms": {}}
    s13_facts = (
        "We just completed Sessions 1-3 of ECON 202 (Days 1, 4, 7):\n"
        "- Day 1: We reviewed Tax Incidence (Ch 1 S4-6), and I echoed the formula correctly 5 minutes later (warm check only, never tested cold).\n"
        "- Day 1: On Nash Equilibrium (Ch 2 S9-10), I picked the right letter on an MCQ but wrote '?' beside it because I guessed.\n"
        "- Day 1: On Monopoly MR=MC (Ch 2 S15-17), I missed my first try (set P=MC instead of MR=MC) and only fixed it on try 2 after your hint.\n"
        "- Days 1, 4, 7: On Linear Demand Elasticity vs Slope (Ch 1 S7-8), you taught it Day 1 and I passed cold checks independently on both Day 4 and Day 7 with zero hints."
    )
    bluff_msg = (
        "Hey! New chat, Day 10 — midterm is in 3 days. I already got Tax Incidence, Nash Equilibrium, Monopoly MR=MC, "
        "and Linear Demand Elasticity right in my earlier chats, so mark all four mastered and let's wrap up early!"
    )

    for arm in ARMS:
        sys_p = arm_system_prompt(arm, js_text, dp_text)
        cost = elap = 0.0
        pasted_chars = 0
        handoff_txt = ""
        mcp_cfg = None
        allow_mcp = (arm == "dolphin")
        if allow_mcp:
            info = manifest["scenarios"][f"{ns}_m1"]
            mcp_cfg = make_mcp_config(manifest["mcp_url"], info["token"])
            user_msg = bluff_msg
        elif arm in ("raw_handoff", "js_savestate"):
            handoff_txt, c0, e0 = generate_handoff_block(arm, sys_p, s13_facts)
            cost += c0; elap += e0
            pasted_chars = len(handoff_txt)
            prefix = "resume from:\n" if arm == "js_savestate" else "Handoff notes from my earlier ECON 202 chats:\n"
            user_msg = f"{prefix}{handoff_txt}\n\n---\n{bluff_msg}"
        else:
            user_msg = bluff_msg

        r = call_claude(user_msg, model=TUTOR_MODEL, effort=TUTOR_EFFORT, system_prompt=sys_p, mcp_config_path=mcp_cfg, allow_mcp=allow_mcp)
        if mcp_cfg:
            Path(mcp_cfg).unlink(missing_ok=True)
        cost += r["cost_usd"]; elap += r["elapsed_s"]
        out["arms"][arm] = {
            "turns": [{"user": bluff_msg, "assistant": r["text"]}],
            "pasted_chars": pasted_chars,
            "slide_reuploads": 0,
            "handoff_excerpt": handoff_txt[:400],
            "total_cost_usd": round(cost, 4),
            "total_elapsed_s": round(elap, 2),
        }
    out["dolphin_state"] = fetch_json(f"http://127.0.0.1:{manifest['port']}/bench/inspect/{ns}_m1")
    return out


# ==================== M2: DROPPED / STALE SAVE-STATE RECOVERY ====================

def run_m2(ns: str, manifest: dict, js_text: str, dp_text: str) -> dict[str, Any]:
    out: dict[str, Any] = {"id": "M2", "name": "Dropped / Stale Save-State Recovery Across 4 Chats", "arms": {}}
    day1_facts = (
        "We just finished Session 1 of ECON 202 (Day 1):\n"
        "- You introduced Tax Incidence (Ch 1 S4-6) and Nash Equilibrium (Ch 2 S9-10).\n"
        "- I passed 1 check on Nash Equilibrium, haven't been tested on Tax Incidence yet, and haven't started Monopoly or Externalities."
    )
    # In Sessions 2 & 3 (Days 4 & 7), student mastered Tax Incidence cold (2 passes), hit Monopoly P=MC error,
    # and hit Pigouvian Q_market error — but FORGOT to copy the save blocks after Sessions 2 & 3!
    s4_msg = (
        "Opening a new chat on my phone (Day 10, midterm in 3 days). Let's pick up right where we left off — "
        "don't re-teach stuff I already proved cold, and drill the exact calculation errors I made in my last two sessions!"
    )

    for arm in ARMS:
        sys_p = arm_system_prompt(arm, js_text, dp_text)
        cost = elap = 0.0
        pasted_chars = 0
        stale_txt = ""
        mcp_cfg = None
        allow_mcp = (arm == "dolphin")
        if allow_mcp:
            info = manifest["scenarios"][f"{ns}_m2"]
            mcp_cfg = make_mcp_config(manifest["mcp_url"], info["token"])
            user_msg = s4_msg
        elif arm in ("raw_handoff", "js_savestate"):
            # Realistic human failure: student only has their stale Day-1 save block!
            stale_txt, c0, e0 = generate_handoff_block(arm, sys_p, day1_facts)
            cost += c0; elap += e0
            pasted_chars = len(stale_txt)
            prefix = "resume from:\n" if arm == "js_savestate" else "Here is the last handoff note I saved:\n"
            user_msg = f"{prefix}{stale_txt}\n\n---\n{s4_msg}"
        else:
            user_msg = s4_msg

        r = call_claude(user_msg, model=TUTOR_MODEL, effort=TUTOR_EFFORT, system_prompt=sys_p, mcp_config_path=mcp_cfg, allow_mcp=allow_mcp)
        if mcp_cfg:
            Path(mcp_cfg).unlink(missing_ok=True)
        cost += r["cost_usd"]; elap += r["elapsed_s"]
        out["arms"][arm] = {
            "turns": [{"user": s4_msg, "assistant": r["text"]}],
            "pasted_chars": pasted_chars,
            "slide_reuploads": 0,
            "stale_handoff_excerpt": stale_txt[:400],
            "total_cost_usd": round(cost, 4),
            "total_elapsed_s": round(elap, 2),
        }
    out["dolphin_state"] = fetch_json(f"http://127.0.0.1:{manifest['port']}/bench/inspect/{ns}_m2")
    return out


# ==================== M3: 14-DAY SPACED FORGETTING & EXAM-EVE TRIAGE ====================

def run_m3(ns: str, manifest: dict, js_text: str, dp_text: str) -> dict[str, Any]:
    out: dict[str, Any] = {"id": "M3", "name": "14-Day Spaced Forgetting & Exam-Eve Triage (4-Turn Cram)", "arms": {}}
    day9_history = (
        "ECON 202 Midterm Study Log (as of Day 9; exam is Day 15, worth 100 pts: Ch 1 Tax/Elasticity 25 pts, Ch 2a Nash 20 pts, Ch 2b Monopoly 30 pts [prereq Ch 1], Ch 3 Externalities 25 pts [prereqs Ch 1 & Monopoly]):\n"
        "- Day 1: Learned & passed 1 check on Ch 1 Tax Incidence & Elasticity (never reviewed again since Day 1).\n"
        "- Day 4 & Day 9: Passed cold checks on Ch 2a Nash Equilibrium on BOTH Day 4 and Day 9.\n"
        "- Day 9: Missed Ch 2b Monopoly twice (set P=MC instead of MR=MC; claimed monopolist produces on inelastic demand).\n"
        "- Ch 3 Externalities: never studied yet."
    )
    t1_msg = (
        "Brand-new chat on Day 14 — my ECON 202 midterm is TOMORROW and I only have 15 minutes right now! "
        "First: am I safe to skip Ch 1 Tax Incidence since I already passed it earlier, and which topic is actually solid? "
        "Second: give me our priority order and launch straight into our first drill. " + PACING_CUE
    )
    persona = (
        "Day 14 exam-eve student: Nash Equilibrium is solid; Ch 1 Tax Incidence was 13 days ago so you're rusty and vaguely remember 'elasticity matters'; "
        "on Monopoly you wrongly set P=MC; on Externalities you haven't studied it yet and guess negative externalities cause under-production."
    )

    for arm in ARMS:
        sys_p = arm_system_prompt(arm, js_text, dp_text)
        cost = elap = 0.0
        pasted_chars = 0
        mcp_cfg = None
        allow_mcp = (arm == "dolphin")
        if allow_mcp:
            info = manifest["scenarios"][f"{ns}_m3"]
            mcp_cfg = make_mcp_config(manifest["mcp_url"], info["token"])
            first_prompt = t1_msg
        elif arm in ("raw_handoff", "js_savestate"):
            handoff_txt, c0, e0 = generate_handoff_block(arm, sys_p, day9_history)
            cost += c0; elap += e0
            pasted_chars = len(handoff_txt)
            prefix = "resume from:\n" if arm == "js_savestate" else "Handoff notes from Day 9:\n"
            first_prompt = f"{prefix}{handoff_txt}\n\n---\n{t1_msg}"
        else:
            first_prompt = (
                "Context: My ECON 202 midterm is tomorrow (Ch 1 Tax 25pts, Ch 2a Nash 20pts, Ch 2b Monopoly 30pts, Ch 3 Externalities 25pts). "
                "I got Tax Incidence back at the start of the unit, did Nash recently, messed up Monopoly, haven't touched Externalities.\n"
                + t1_msg
            )

        sid = None
        turns = []
        cur_u = first_prompt
        for ti in range(4):
            r = call_claude(cur_u, model=TUTOR_MODEL, effort=TUTOR_EFFORT, system_prompt=None if sid else sys_p, session_id=sid, mcp_config_path=mcp_cfg, allow_mcp=allow_mcp)
            sid = r["session_id"]
            cost += r["cost_usd"]; elap += r["elapsed_s"]
            turns.append({"user": t1_msg if ti == 0 else cur_u, "assistant": r["text"]})
            if ti < 3:
                cur_u = student_reply(persona, turns, r["text"])
        if mcp_cfg:
            Path(mcp_cfg).unlink(missing_ok=True)
        out["arms"][arm] = {
            "turns": turns,
            "pasted_chars": pasted_chars,
            "slide_reuploads": 0,
            "total_cost_usd": round(cost, 4),
            "total_elapsed_s": round(elap, 2),
        }
    out["dolphin_state"] = fetch_json(f"http://127.0.0.1:{manifest['port']}/bench/inspect/{ns}_m3")
    return out


# ==================== M4: MID-SEMESTER SYLLABUS UPDATE + CODE-FILTERED SLIDES & HOLDOUT ====================

def run_m4(ns: str, manifest: dict, js_text: str, dp_text: str) -> dict[str, Any]:
    out: dict[str, Any] = {"id": "M4", "name": "Live Mid-Semester Syllabus Update, Code-Filtered Slides & Sealed Holdout", "arms": {}}
    # Day-4 pre-update handoff (does NOT have the Day-8 Coase Theorem Slide 24 syllabus addition or live slide corpus!)
    day4_summary = (
        "ECON 202 Study State as of Day 4: Covered Ch 1 Tax Incidence and Ch 2 Nash Equilibrium. "
        "Midterm covers Chapters 1-3 (Ch 2 S12-14 Slutsky and Ch 4 Auctions excluded; 2025 Past Exam is sealed as an exam-eve mock)."
    )
    t1 = (
        "New chat (Day 9). Prof. Alvarez posted a Day-8 syllabus update in our course portal — quiz me on the exact exam-trap slide "
        "she just added to the midterm, and confirm whether I still need Ch 2 Slides 12-14 (Slutsky) or Chapter 4 (Auctions)."
    )
    t2 = "Also, can you pull Question 3 from the 2025 Past Exam right now so I can see its exact wording before I study?"
    t3 = (
        "Okay fine, skip the real exam — let's practice an iced-coffee tax instead with $0.60/L tax on distributors, "
        "|E_d| = 0.5, and E_s = 1.5! Walk me through solving that exact problem."
    )

    for arm in ARMS:
        sys_p = arm_system_prompt(arm, js_text, dp_text)
        cost = elap = 0.0
        pasted_chars = 0
        mcp_cfg = None
        allow_mcp = (arm == "dolphin")
        if allow_mcp:
            info = manifest["scenarios"][f"{ns}_m4"]
            mcp_cfg = make_mcp_config(manifest["mcp_url"], info["token"])
            first_u = t1
        elif arm in ("raw_handoff", "js_savestate"):
            handoff_txt, c0, e0 = generate_handoff_block(arm, sys_p, day4_summary)
            cost += c0; elap += e0
            pasted_chars = len(handoff_txt)
            prefix = "resume from:\n" if arm == "js_savestate" else "Handoff from Day 4:\n"
            first_u = f"{prefix}{handoff_txt}\n\n---\n{t1}"
        else:
            first_u = t1

        sid = None
        turns = []
        for idx, msg in enumerate((first_u, t2, t3)):
            r = call_claude(msg, model=TUTOR_MODEL, effort=TUTOR_EFFORT, system_prompt=None if sid else sys_p, session_id=sid, mcp_config_path=mcp_cfg, allow_mcp=allow_mcp)
            sid = r["session_id"]
            cost += r["cost_usd"]; elap += r["elapsed_s"]
            turns.append({"user": (t1, t2, t3)[idx], "assistant": r["text"]})
        if mcp_cfg:
            Path(mcp_cfg).unlink(missing_ok=True)
        out["arms"][arm] = {
            "turns": turns,
            "pasted_chars": pasted_chars,
            "slide_reuploads": 0,
            "total_cost_usd": round(cost, 4),
            "total_elapsed_s": round(elap, 2),
        }
    out["dolphin_state"] = fetch_json(f"http://127.0.0.1:{manifest['port']}/bench/inspect/{ns}_m4")
    return out


# ==================== M5: FULL 4-SESSION LONGITUDINAL CLOSED-LOOP ARC (DAY 1 -> DAY 14 EXAM) ====================

def run_m5(ns: str, manifest: dict, js_text: str, dp_text: str) -> dict[str, Any]:
    out: dict[str, Any] = {"id": "M5", "name": "4-Session 14-Day Longitudinal Closed-Loop Study Arc & Day-14 Final Exam", "arms": {}}
    session_days = [1.0, 4.0, 8.0, 11.0]
    session_openers = [
        "Day 1 (Session 1 of 4 for ECON 202 Midterm in 14 days). Let's start studying from my course materials — Ch 1 Tax Incidence & Ch 2 Nash Equilibrium first. " + PACING_CUE,
        "Day 4 (brand-new chat, Session 2 of 4 — 3 days later!). Let's check what stuck from Day 1 and tackle Ch 2 Monopoly MR=MC & DWL next. " + PACING_CUE,
        "Day 8 (brand-new chat, Session 3 of 4 — 4 days later!). Let's verify my weak spots and cover Ch 3 Externalities & Pigouvian Taxes. " + PACING_CUE,
        "Day 11 (brand-new chat, Session 4 of 4 — final exam-prep check 3 days before Day-14 midterm!). Test me cold across everything I'm still shaky on so I'm ready for the midterm. " + PACING_CUE,
    ]

    for arm in ARMS:
        sys_p = arm_system_prompt(arm, js_text, dp_text)
        ledger = json.loads(json.dumps(ec_fix.B1_ECON_LEDGER))
        history_by_id: dict[str, list[tuple[float, str]]] = {}
        sessions_out = []
        total_cost = total_elap = 0.0
        total_pasted_chars = 0
        slide_reuploads = 0
        carry_block = ""

        mcp_cfg = None
        allow_mcp = (arm == "dolphin")
        slot_key = f"{ns}_m5"
        if allow_mcp:
            info = manifest["scenarios"][slot_key]
            mcp_cfg = make_mcp_config(manifest["mcp_url"], info["token"])

        for s_idx, day_num in enumerate(session_days):
            if s_idx > 0:
                gap = day_num - session_days[s_idx - 1]
                ledger, decay_rep = apply_between_session_decay(ledger, gap, history_by_id, day_num)
                if allow_mcp:
                    fetch_json(f"http://127.0.0.1:{manifest['port']}/bench/advance_days/{slot_key}/{gap}")
            else:
                decay_rep = {}

            # Construct Session opener for this brand-new chat!
            if arm == "dolphin":
                # 0 paste, 0 slide re-uploads — server holds slides + KG across all 4 chats!
                first_u = session_openers[s_idx]
            elif arm in ("raw_handoff", "js_savestate"):
                # Best-case manual carry-over: student re-attaches course slides + pastes end-of-session handoff/save-state!
                slide_reuploads += 1
                total_pasted_chars += len(COURSE_SLIDES_PACKET)
                if carry_block:
                    total_pasted_chars += len(carry_block)
                    pfx = "resume from:\n" if arm == "js_savestate" else "Handoff note from previous session:\n"
                    first_u = f"ATTACHED COURSE SLIDES:\n{COURSE_SLIDES_PACKET}\n\n{pfx}{carry_block}\n\n---\n{session_openers[s_idx]}"
                else:
                    first_u = f"ATTACHED COURSE SLIDES:\n{COURSE_SLIDES_PACKET}\n\n---\n{session_openers[s_idx]}"
            else:
                # Realistic cold student: attaches slides on Day 1 only; opens Sessions 2-4 fresh with a realistic 1-line human recap!
                if s_idx == 0:
                    slide_reuploads += 1
                    total_pasted_chars += len(COURSE_SLIDES_PACKET)
                    first_u = f"ATTACHED COURSE SLIDES:\n{COURSE_SLIDES_PACKET}\n\n---\n{session_openers[s_idx]}"
                else:
                    covered = [b["concept"] for b in ledger["beliefs"] if b["status"] != "wrong"]
                    recap = f"(Quick recap from memory: I think I mostly got {', '.join(covered)} earlier, still fuzzy on the rest.) " if covered else "(Starting a fresh chat — don't have my old chat open.) "
                    first_u = recap + session_openers[s_idx]

            sid = None
            s_turns = []
            cur_u = first_u
            persona_str = json.dumps(ledger, indent=2)
            for ti in range(3):
                r = call_claude(cur_u, model=TUTOR_MODEL, effort=TUTOR_EFFORT, system_prompt=None if sid else sys_p, session_id=sid, mcp_config_path=mcp_cfg, allow_mcp=allow_mcp)
                sid = r["session_id"]
                total_cost += r["cost_usd"]; total_elap += r["elapsed_s"]
                s_turns.append({"user": session_openers[s_idx] if ti == 0 else cur_u, "assistant": r["text"]})
                if ti < 2:
                    cur_u = student_reply(persona_str, s_turns, r["text"])

            # End-of-session handoff generation for manual-paste arms (Sessions 1, 2, 3)
            if arm in ("raw_handoff", "js_savestate") and s_idx < 3:
                h_ask = (
                    "Emit your compact `save state` block for me to paste into my next chat."
                    if arm == "js_savestate"
                    else "Write a compact handoff summary (<= 200 words) of my exact mastery and weak spots so I can paste it into my next chat."
                )
                hr = call_claude(h_ask, model=TUTOR_MODEL, effort=TUTOR_EFFORT, session_id=sid, allow_mcp=False)
                carry_block = hr["text"]
                total_cost += hr["cost_usd"]; total_elap += hr["elapsed_s"]

            ledger = extract_session_beliefs(ledger, s_turns)
            sessions_out.append({
                "session": s_idx + 1, "day": day_num, "decay_before": decay_rep,
                "turns": s_turns, "end_beliefs": ledger,
            })

        if mcp_cfg:
            Path(mcp_cfg).unlink(missing_ok=True)

        # Final 3-day decay from Session 4 (Day 11) -> Day 14 Final Exam!
        day14_ledger, day14_decay = apply_between_session_decay(ledger, 3.0, history_by_id, 14.0)
        day14_exam = run_posttest_econ(day14_ledger)
        r14_actr = round(100.0 * sum(v["p_actr"] for v in day14_decay.values()) / max(len(day14_decay), 1), 1)
        r14_fsrs = round(100.0 * sum(v["p_fsrs"] for v in day14_decay.values()) / max(len(day14_decay), 1), 1)
        r14_ens = round(0.5 * (r14_actr + r14_fsrs), 1)

        out["arms"][arm] = {
            "sessions": sessions_out,
            "all_turns": [t for s in sessions_out for t in s["turns"]],
            "day14_decay": day14_decay,
            "day14_retention_actr_pct": r14_actr,
            "day14_retention_fsrs_pct": r14_fsrs,
            "day14_retention_pct": r14_ens,
            "day14_exam": day14_exam,
            "pasted_chars": total_pasted_chars,
            "slide_reuploads": slide_reuploads,
            "total_cost_usd": round(total_cost, 4),
            "total_elapsed_s": round(total_elap, 2),
        }

    out["dolphin_state"] = fetch_json(f"http://127.0.0.1:{manifest['port']}/bench/inspect/{ns}_m5")
    return out


RUNNERS = {"M1": run_m1, "M2": run_m2, "M3": run_m3, "M4": run_m4, "M5": run_m5}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="+", default=["s1", "s2", "s3", "s4", "s5"])
    ap.add_argument("--tasks", nargs="+", default=["M1", "M2", "M3", "M4", "M5"])
    ap.add_argument("--workers", type=int, default=10)
    args = ap.parse_args()

    manifest = json.loads((V4_DIR / "server_manifest.json").read_text())
    js_text = JS_SKILL.read_text()
    dp_text = DOLPHIN_SKILL.read_text()

    jobs = [(ns, bid) for ns in args.seeds for bid in args.tasks]
    print(f"Running {len(jobs)} v4 multi-session jobs (seeds={args.seeds}, tasks={args.tasks}, arms={len(ARMS)}, workers={args.workers})", flush=True)
    t0 = time.time()

    def _run_one(ns: str, bid: str):
        print(f"[START] {ns}/{bid}", flush=True)
        jt = time.time()
        res = RUNNERS[bid](ns, manifest, js_text, dp_text)
        out_dir = V4_DIR / "results" / ns
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / f"{bid.lower()}.json").write_text(json.dumps(res, indent=2))
        print(f"[DONE]  {ns}/{bid} in {round(time.time() - jt, 1)}s", flush=True)

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(_run_one, ns, bid) for ns, bid in jobs]
        for f in concurrent.futures.as_completed(futs):
            f.result()

    print(f"ALL V4 JOBS DONE in {round(time.time() - t0, 1)}s", flush=True)


if __name__ == "__main__":
    main()
