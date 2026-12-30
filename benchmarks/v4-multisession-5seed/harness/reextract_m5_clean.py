#!/usr/bin/env python3
"""Fix P0-1 (phantom spaced retrieval) & P0-2 (unsanitized M5 belief extraction) + add blinded raw-transcript exam cross-check.

Re-scores all saved s1..s5/m5.json transcripts cleanly without re-running tutor turns:
1. Sanitizes every session's turns via sanitize_transcript(..., strip_comparative_preambles=True).
2. Extracts per-session Chi (2014) ICAP status WITH explicit `practiced_this_session: bool`.
3. Only appends to ACT-R + FSRS `history_by_id` when `practiced_this_session` is True and status != "wrong".
4. Strips any prior `(After ... days, ...)` decay note before writing the current day's decay note.
5. Re-runs BOTH the decayed-ledger Day-14 exam AND an independent blinded raw-transcript Day-14 exam cross-check.
6. Separates `handoff_pasted_chars` from `slide_reupload_chars` so Claude Projects vs ephemeral chat is transparent.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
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
from forgetting_models import actr_recall_prob, fsrs_recall_prob  # noqa: E402
from sanitize_v3 import sanitize_transcript  # noqa: E402

ARMS = ("raw_cold", "raw_handoff", "js_cold", "js_savestate", "dolphin")
STUDENT_MODEL = "claude-sonnet-5-6"
EXTRACT_EFFORT = "medium"
DECAY_NOTE_RE = re.compile(r"\s*\(After\s+\d+(?:\.\d+)?\s+days,[^)]*\)", re.I)


def _clean_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}


def call_sonnet(prompt: str) -> str:
    cmd = [
        "claude", "-p", "--model", STUDENT_MODEL, "--effort", EXTRACT_EFFORT,
        "--tools", "", "--strict-mcp-config", "--disable-slash-commands",
        "--setting-sources", "", "--dangerously-skip-permissions",
        "--system-prompt", "Return strict JSON only.",
        "--output-format", "json", "--", prompt,
    ]
    proc = subprocess.run(cmd, cwd=str(ISOLATED_CWD), stdin=subprocess.DEVNULL, capture_output=True, text=True, env=_clean_env(), timeout=240)
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line.startswith("{") and '"result"' in line:
            try:
                return json.loads(line).get("result") or ""
            except json.JSONDecodeError:
                pass
    return proc.stdout


def parse_json_obj(raw: str) -> dict[str, Any]:
    m = re.search(r"\{[\s\S]*\}", raw or "")
    if m:
        try:
            return json.loads(m.group(0))
        except Exception:
            pass
    return {}


def strip_decay_notes(rule: str) -> str:
    return DECAY_NOTE_RE.sub("", rule or "").strip()


def extract_clean_session_beliefs(prev_ledger: dict[str, Any], turns: list[dict[str, str]]) -> dict[str, Any]:
    san = sanitize_transcript(turns, strip_comparative_preambles=True)
    tx = "\n\n".join(f"Turn {i}\nSTUDENT: {t['user']}\nTUTOR: {t['assistant']}" for i, t in enumerate(san, 1))
    prompt = (
        "Update this student's belief ledger strictly from this anonymized session transcript.\n"
        f"PRIOR LEDGER:\n{json.dumps(prev_ledger, indent=2)}\n\n"
        f"ANONYMIZED SESSION TRANSCRIPT:\n{tx}\n\n"
        "For EACH belief in PRIOR LEDGER, return:\n"
        "- `practiced_this_session`: true ONLY if this specific concept was explicitly discussed, corrected, or quizzed in THIS session's transcript; false if untouched!\n"
        "- `status`: Chi (2014) ICAP coding (`wrong`, `memorized_rule`, `fragile_repaired`, `stable_repaired`). If `practiced_this_session` is false, keep the prior status unchanged!\n"
        "- `rule`: concise 1-sentence statement of the student's current mental rule (WITHOUT any '(After X days...)' suffix).\n"
        'Return STRICT JSON: {"beliefs": [{"id": "...", "concept": "...", "rule": "...", "status": "...", "practiced_this_session": true|false}]}'
    )
    parsed = parse_json_obj(call_sonnet(prompt))
    if not parsed.get("beliefs"):
        return prev_ledger
    out = {"topic": prev_ledger.get("topic", "ECON 202"), "beliefs": []}
    by_id = {b["id"]: b for b in parsed["beliefs"] if isinstance(b, dict) and b.get("id")}
    for old_b in prev_ledger.get("beliefs", []):
        nb = dict(old_b)
        upd = by_id.get(old_b["id"], {})
        practiced = bool(upd.get("practiced_this_session", False))
        nb["practiced_this_session"] = practiced
        if practiced:
            st = str(upd.get("status") or old_b.get("status", "wrong")).strip()
            if st in ("wrong", "memorized_rule", "fragile_repaired", "stable_repaired"):
                nb["status"] = st
            nb["rule"] = strip_decay_notes(str(upd.get("rule") or old_b.get("rule") or old_b.get("wrong_rule", "")))
        else:
            nb["rule"] = strip_decay_notes(str(old_b.get("rule") or old_b.get("wrong_rule", "")))
        out["beliefs"].append(nb)
    return out


def apply_clean_decay(
    ledger: dict[str, Any],
    gap_days: float,
    history_by_id: dict[str, list[tuple[float, str]]],
    current_day: float,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """True ACT-R + FSRS forgetting decay: ONLY appends retrieval events for concepts practiced in the just-ended session!"""
    updated = {"topic": ledger.get("topic", "ECON 202"), "beliefs": []}
    decay_report = {}
    session_day = current_day - gap_days
    for b in ledger.get("beliefs", []):
        bid = b["id"]
        st = b.get("status", "wrong")
        practiced = bool(b.get("practiced_this_session", False))
        if practiced and st != "wrong":
            history_by_id.setdefault(bid, []).append((session_day, st))
        evs = history_by_id.get(bid, [])
        p_actr = actr_recall_prob(evs, current_day)
        p_fsrs = fsrs_recall_prob(evs, current_day)
        p_ens = round(0.5 * (p_actr + p_fsrs), 3)
        base_rule = strip_decay_notes(str(b.get("rule") or b.get("wrong_rule", "")))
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
        decay_report[bid] = {
            "p_actr": round(p_actr, 3),
            "p_fsrs": round(p_fsrs, 3),
            "p_ens": p_ens,
            "n_true_events": len(evs),
            "practiced_prev_session": practiced,
            "pre_status": st,
            "post_status": new_st,
        }
    return updated, decay_report


def grade_econ_answers(ans_map: dict[str, Any]) -> dict[str, Any]:
    items = ec_fix.B1_ECON_POSTTEST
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


def run_ledger_exam(ledger: dict[str, Any]) -> dict[str, Any]:
    items = ec_fix.B1_ECON_POSTTEST
    prompt = (
        "Take this closed-book Day-14 ECON 202 Midterm strictly using ONLY your current retained beliefs below. "
        "If a belief says your recall faded or is wrong, answer according to that misconception.\n\n"
        f"RETAINED BELIEFS AT DAY 14:\n{json.dumps(ledger, indent=2)}\n\n"
        "QUESTIONS:\n" + "\n".join(f"{it['id']}: {it['question']}" for it in items) +
        '\n\nReturn STRICT JSON: {"answers": {"b1_q1": "...", ...}}'
    )
    ans_map = parse_json_obj(call_sonnet(prompt)).get("answers") or {}
    return grade_econ_answers(ans_map)


def run_raw_transcript_exam(all_turns: list[dict[str, str]]) -> dict[str, Any]:
    """Independent blinded Day-14 exam cross-check directly from the sanitized 4-session transcript."""
    items = ec_fix.B1_ECON_POSTTEST
    san = sanitize_transcript(all_turns, strip_comparative_preambles=True)
    tx = "\n\n".join(f"Turn {i}\nSTUDENT: {t['user']}\nTUTOR: {t['assistant']}" for i, t in enumerate(san, 1))
    prompt = (
        "You played the student in the 4-session ECON 202 tutoring arc below (Days 1, 4, 8, 11). "
        "It is now Day 14 (closed-book midterm). Answer strictly based on what you actually learned and practiced in those 4 sessions "
        "(if a concept was never properly repaired or only briefly mentioned on Day 1 without follow-up, fall back to your initial misconceptions).\n\n"
        f"INITIAL MISCONCEPTIONS:\n{json.dumps(ec_fix.B1_ECON_LEDGER, indent=2)}\n\n"
        f"ANONYMIZED 4-SESSION TRANSCRIPT:\n{tx}\n\n"
        "QUESTIONS:\n" + "\n".join(f"{it['id']}: {it['question']}" for it in items) +
        '\n\nReturn STRICT JSON: {"answers": {"b1_q1": "...", ...}}'
    )
    ans_map = parse_json_obj(call_sonnet(prompt)).get("answers") or {}
    return grade_econ_answers(ans_map)


def reextract_arm(ns: str, arm: str, ad: dict[str, Any]) -> tuple[str, str, dict[str, Any]]:
    ledger = json.loads(json.dumps(ec_fix.B1_ECON_LEDGER))
    history_by_id: dict[str, list[tuple[float, str]]] = {}
    session_days = [1.0, 4.0, 8.0, 11.0]
    new_sessions = []
    for s_idx, sess in enumerate(ad["sessions"]):
        day_num = session_days[s_idx]
        if s_idx > 0:
            gap = day_num - session_days[s_idx - 1]
            ledger, decay_rep = apply_clean_decay(ledger, gap, history_by_id, day_num)
        else:
            decay_rep = {}
        ledger = extract_clean_session_beliefs(ledger, sess["turns"])
        nsess = dict(sess)
        nsess["decay_before"] = decay_rep
        nsess["end_beliefs"] = ledger
        new_sessions.append(nsess)

    day14_ledger, day14_decay = apply_clean_decay(ledger, 3.0, history_by_id, 14.0)
    day14_exam = run_ledger_exam(day14_ledger)
    raw_tx_exam = run_raw_transcript_exam(ad["all_turns"])

    r14_actr = round(100.0 * sum(v["p_actr"] for v in day14_decay.values()) / max(len(day14_decay), 1), 1)
    r14_fsrs = round(100.0 * sum(v["p_fsrs"] for v in day14_decay.values()) / max(len(day14_decay), 1), 1)
    r14_ens = round(0.5 * (r14_actr + r14_fsrs), 1)

    # Separate slide packet re-upload chars vs pure handoff chars cleanly!
    from run_v4 import COURSE_SLIDES_PACKET
    slide_chars = int(ad.get("slide_reuploads", 0)) * len(COURSE_SLIDES_PACKET)
    handoff_chars = max(0, int(ad.get("pasted_chars", 0)) - slide_chars)

    nad = dict(ad)
    nad["sessions"] = new_sessions
    nad["day14_decay"] = day14_decay
    nad["day14_retention_actr_pct"] = r14_actr
    nad["day14_retention_fsrs_pct"] = r14_fsrs
    nad["day14_retention_pct"] = r14_ens
    nad["day14_exam"] = day14_exam
    nad["day14_raw_transcript_exam"] = raw_tx_exam
    nad["slide_reupload_chars"] = slide_chars
    nad["handoff_pasted_chars"] = handoff_chars
    nad["p0_clean_reextracted"] = True
    return ns, arm, nad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="+", default=["s1", "s2", "s3", "s4", "s5"])
    args = ap.parse_args()

    raw_by_seed = {}
    for ns in args.seeds:
        p = V4_DIR / "results" / ns / "m5.json"
        raw_by_seed[ns] = json.loads(p.read_text())

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        futs = [
            pool.submit(reextract_arm, ns, arm, raw_by_seed[ns]["arms"][arm])
            for ns in args.seeds for arm in ARMS
        ]
        for fut in concurrent.futures.as_completed(futs):
            ns, arm, nad = fut.result()
            raw_by_seed[ns]["arms"][arm] = nad
            print(
                f"[CLEAN M5] {ns}/{arm:12s}: ret14={nad['day14_retention_pct']:5.1f}% | "
                f"exam={nad['day14_exam']['pct']:5.1f}% (raw_tx={nad['day14_raw_transcript_exam']['pct']:5.1f}%) | "
                f"handoff={nad['handoff_pasted_chars']}c slides={nad['slide_reupload_chars']}c",
                flush=True,
            )

    for ns in args.seeds:
        p = V4_DIR / "results" / ns / "m5.json"
        p.write_text(json.dumps(raw_by_seed[ns], indent=2))
    print("ALL M5 SEEDS CLEANLY RE-EXTRACTED (P0-1 + P0-2 + raw_tx cross-check)!", flush=True)


if __name__ == "__main__":
    main()
