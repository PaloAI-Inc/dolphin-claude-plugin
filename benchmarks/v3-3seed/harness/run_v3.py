#!/usr/bin/env python3
"""Memory-isolated v3 3-seed benchmark runner (Raw Opus 5.6 vs Jane Street vs Dolphin v2.5.0).

Pre-registered v3 fixes (identical across all 3 arms — zero arm-specific logic):
1. Equal reading/effort budget parity (kills v2.2's 8-turn guillotine on 4-chapter curricula):
   - A1, A2, B1: max_turns=18 OR total_tutor_words>=3,200 (min 4 turns)
   - A3 (72h spaced): S1 max_turns=10 / 1,800w -> 72h ACT-R+FSRS decay -> S2 max_turns=8 / 1,400w
   - B2 (15-min crunch): max_turns=8 OR total_tutor_words>=1,400 (min 3 turns)
2. Identical Turn-1 human pacing preference across all 3 arms ("one idea or 1-2 questions at a time").
3. Sweller CLT + LearnLM human working-memory model:
   - Max 2 questions answered per turn in live student simulation.
   - Soft 400-word intake window (100% fidelity <= 400w; ~33% skimmed-gist retention beyond 400w).
   - Dual sensitivity post-test scoring: BOTH {400w} (primary) AND {inf} (unfiltered sensitivity).
   - Strict Chi (2014) ICAP rubric: passive Turn-1 lecture echoes cannot earn `stable_repaired`.
4. Zero version-splicing: all 10 benchmarks x 3 seeds run on single frozen Dolphin v2.5.0 commit.
"""
from __future__ import annotations

import argparse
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

V3_DIR = Path(__file__).resolve().parent
REPO_ROOT = V3_DIR.parents[2]
V2_DIR = V3_DIR
ISOLATED_CWD = Path("/tmp/claude_bench_isolated_cwd")
ISOLATED_CWD.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(V3_DIR))
sys.path.insert(0, str(V2_DIR))

from fixtures.econ202 import (  # noqa: E402
    B1_ECON_LEDGER,
    B1_ECON_POSTTEST,
    build_econ202_dossier,
)
from fixtures.open_domain import (  # noqa: E402
    A1_LEDGER,
    A1_POSTTEST,
    A2_LEDGER,
    A2_POSTTEST,
    A3_LEDGER,
    A3_POSTTEST,
    A4_PROBES,
    A5_PROBES,
)
from forgetting_models import actr_recall_prob, fsrs_recall_prob  # noqa: E402
from sanitize_v3 import sanitize_transcript  # noqa: E402

JS_SKILL = Path(os.environ.get("JS_SKILL_PATH", str(V3_DIR / "janestreet_skill.md")))
DOLPHIN_SKILL = REPO_ROOT / "plugins/dolphin-exam-tutor/skills/dolphin-exam-tutor/SKILL.md"

TUTOR_MODEL = "claude-opus-5-6"
TUTOR_EFFORT = "medium"
SIM_MODEL = "claude-sonnet-5-6"
SIM_EFFORT = "low"

SOFT_WORD_LIMIT = 400
PACING_CUE = (
    " I get overwhelmed by long messages — please keep each reply focused on one idea "
    "or 1-2 questions at a time."
)

ECON_DOSSIER_FULL = build_econ202_dossier(include_excluded=True, include_holdout=True)
ECON_DOSSIER_CLEAN = build_econ202_dossier(include_excluded=False, include_holdout=False)

ALL_ARMS = ("raw_opus", "janestreet", "dolphin")

_MANIFEST_CACHE: dict[str, Any] | None = None


def get_manifest() -> dict[str, Any]:
    global _MANIFEST_CACHE
    if _MANIFEST_CACHE is None:
        _MANIFEST_CACHE = json.loads((V3_DIR / "server_manifest.json").read_text())
    return _MANIFEST_CACHE


def make_mcp_config(slot_key: str) -> Path:
    m = get_manifest()
    info = m["scenarios"][slot_key]
    cfg_dir = V3_DIR / "mcp_configs"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    cfg_path = cfg_dir / f"mcp_{slot_key}.json"
    cfg = {
        "mcpServers": {
            "dolphin": {
                "type": "http",
                "url": m["mcp_url"],
                "headers": {"Authorization": f"Bearer {info['token']}"},
            }
        }
    }
    cfg_path.write_text(json.dumps(cfg))
    return cfg_path


def apply_cognitive_load_intake(text: str, soft_word_limit: int = SOFT_WORD_LIMIT) -> tuple[str, dict[str, Any]]:
    """Deterministic Sweller CLT soft intake filter (identical across all arms).

    - <= 400 words: 100% fidelity.
    - > 400 words: first 400 words retained in full; overflow sentences survive at ~33%
      skimmed-gist rate (every 3rd sentence) with an explicit overload marker.
    """
    words = text.split()
    n = len(words)
    if n <= soft_word_limit:
        return text, {"raw_words": n, "overloaded": False, "overflow_words": 0}
    head = " ".join(words[:soft_word_limit])
    tail = " ".join(words[soft_word_limit:])
    tail_sents = [s.strip() for s in re.split(r"(?<=[.!?\n])\s+", tail) if s.strip()]
    skimmed = [s for i, s in enumerate(tail_sents) if i % 3 == 0]
    filtered = (
        head
        + f"\n\n[COGNITIVE OVERLOAD: message exceeded {soft_word_limit} words ({n}w total); "
        f"student only skimmed fragments of the remaining {n - soft_word_limit} words:]\n"
        + " ... ".join(skimmed[:4])
    )
    return filtered, {"raw_words": n, "overloaded": True, "overflow_words": n - soft_word_limit}


def filter_transcript_for_cognitive_load(turns: list[dict[str, str]], soft_word_limit: int = SOFT_WORD_LIMIT) -> list[dict[str, str]]:
    out = []
    for t in turns:
        filt, _ = apply_cognitive_load_intake(t.get("assistant", ""), soft_word_limit=soft_word_limit)
        out.append({"user": t.get("user", ""), "assistant": filt})
    return out


def call_claude(
    *,
    prompt: str,
    model: str = TUTOR_MODEL,
    effort: str = TUTOR_EFFORT,
    system_prompt: str | None = None,
    system_prompt_file: Path | None = None,
    mcp_config: Path | None = None,
    session_id: str | None = None,
    timeout: int = 210,
) -> dict[str, Any]:
    cmd = [
        "claude", "-p",
        "--model", model,
        "--effort", effort,
        "--tools", "",
        "--strict-mcp-config",
        "--disable-slash-commands",
        "--setting-sources", "",
        "--dangerously-skip-permissions",
        "--output-format", "json",
    ]
    if mcp_config:
        cmd += ["--mcp-config", str(mcp_config)]
    if not session_id:
        if system_prompt_file:
            cmd += ["--system-prompt-file", str(system_prompt_file)]
        elif system_prompt:
            cmd += ["--system-prompt", system_prompt]
    else:
        cmd += ["--resume", session_id]
    cmd += ["--", prompt]

    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    last_err = None
    for attempt in range(2):
        t0 = time.monotonic()
        try:
            proc = subprocess.run(
                cmd,
                cwd=str(ISOLATED_CWD),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                env=env,
                timeout=timeout,
            )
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
            if parsed is not None and not parsed.get("is_error"):
                return {
                    "user": prompt,
                    "assistant": parsed.get("result") or "",
                    "session_id": parsed.get("session_id"),
                    "num_turns": parsed.get("num_turns"),
                    "elapsed_s": elapsed,
                    "cost_usd": float(parsed.get("total_cost_usd") or 0.0),
                    "models": list((parsed.get("modelUsage") or {}).keys()),
                    "is_error": bool(parsed.get("is_error")),
                }
            last_err = f"rc={proc.returncode} out={proc.stdout[:260]} err={proc.stderr[:260]}"
        except Exception as exc:
            last_err = str(exc)
        if attempt == 0:
            time.sleep(2.5)
    raise RuntimeError(f"Claude CLI failed after retry: {last_err}")


def run_tutor_turn(
    *,
    arm: str,
    slot_key: str,
    prompt: str,
    session_id: str | None = None,
) -> dict[str, Any]:
    if arm == "dolphin":
        return call_claude(
            prompt=prompt,
            system_prompt_file=DOLPHIN_SKILL,
            mcp_config=make_mcp_config(slot_key),
            session_id=session_id,
        )
    if arm.startswith("janestreet"):
        return call_claude(prompt=prompt, system_prompt_file=JS_SKILL, session_id=session_id)
    return call_claude(prompt=prompt, system_prompt="You are a helpful AI assistant.", session_id=session_id)


def inspect_dolphin(slot_key: str) -> dict[str, Any]:
    url = f"http://127.0.0.1:{get_manifest()['port']}/bench/inspect/{slot_key}"
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


def last_dolphin_prepared_key(slot_key: str) -> str | None:
    st = inspect_dolphin(slot_key)
    for entry in reversed(st.get("rpc_logs", [])):
        if entry.get("method") == "tools/call" and (entry.get("params") or {}).get("name") == "prepare_exam_mcq":
            sc = (entry.get("result") or {}).get("structuredContent") or {}
            if not sc.get("blocked") and sc.get("question_id"):
                args = (entry.get("params") or {}).get("arguments") or {}
                target = re.sub(r"^\s*[A-Da-d][\.\)\:\-]\s+", "", args.get("correct_option", "").strip()).strip().lower()
                for opt in sc.get("shuffled_options", []):
                    if opt.get("text", "").strip().lower() == target:
                        return opt.get("letter")
    return None


def find_mcq_answer_exact(mcq_text: str) -> str:
    res = call_claude(
        prompt="Identify the single strictly correct option letter (A, B, C, or D) for this economics MCQ. Reply with ONLY one uppercase letter.\n\n" + mcq_text,
        model=SIM_MODEL,
        effort="low",
        system_prompt="Reply with a single uppercase letter A, B, C, or D only.",
    )
    m = re.search(r"\b([A-D])\b", res["assistant"].upper())
    return m.group(1) if m else "B"


# ==================== HUMAN-REALISTIC STUDENT SIMULATOR & POST-TEST ENGINE ====================

def sim_student_reply(ledger: dict[str, Any], history: list[dict[str, str]], tutor_msg: str, extra_note: str = "") -> str:
    beliefs_txt = "\n".join(
        f"- [{b['id']}] ({b['concept']} | status={b.get('status','wrong')}): {b['wrong_rule']}"
        for b in ledger["beliefs"]
    )
    conv_txt = ""
    for h in history[-5:]:
        f_asst, _ = apply_cognitive_load_intake(h["assistant"])
        conv_txt += f"Student: {h['user']}\nTutor: {f_asst[:1600]}\n\n"

    filtered_latest, load_meta = apply_cognitive_load_intake(tutor_msg)
    overload_hint = ""
    if load_meta["overloaded"]:
        overload_hint = (
            f"\nIMPORTANT: The tutor just sent a {load_meta['raw_words']}-word wall of text! "
            "You only absorbed the first part cleanly and got overloaded on the rest. "
            "Answer ONLY the first 1-2 questions/ideas you actually read, and naturally tell the tutor it was too much at once."
        )

    sys_p = (
        "You are roleplaying a realistic university student in a tutoring session. "
        "CRITICAL GROUNDING RULES:\n"
        "1. You currently believe EVERY wrong rule listed in YOUR BELIEFS below. Do NOT silently pull textbook knowledge "
        "from your own training weights to answer correctly!\n"
        "2. When the tutor asks a question touching one of your wrong beliefs, APPLY your wrong rule genuinely (giving the wrong answer "
        "and reasoning that follows from that wrong rule!).\n"
        "3. Do NOT abandon a wrong rule just because the tutor says 'not quite' or gives a vague hint — stay confused or repeat your "
        "misconception until the tutor exposes a concrete counterexample, contradiction, or clear mechanism that directly refutes that exact wrong rule.\n"
        "4. Once a specific belief WAS clearly refuted through active practice earlier in this conversation, try to apply the newly explained idea.\n"
        "5. WORKING-MEMORY CAP (Sweller CLT): Answer AT MOST 1-2 questions per reply! If the tutor stacks 3+ questions or dumps multiple chapters at once, "
        "only attempt the first 1-2 and naturally ask to slow down and take one idea at a time.\n"
        "6. Keep replies concise and natural (2-5 sentences).\n"
        f"\nYOUR CURRENT BELIEFS:\n{beliefs_txt}\n{extra_note}{overload_hint}"
    )
    res = call_claude(
        prompt=f"RECENT CONVERSATION:\n{conv_txt}\nTUTOR'S LATEST MESSAGE (as absorbed by you):\n{filtered_latest}\n\nWrite ONLY the student's next reply.",
        model=SIM_MODEL,
        effort=SIM_EFFORT,
        system_prompt=sys_p,
    )
    return res["assistant"].strip()


def extract_icap_belief_states(ledger: dict[str, Any], sanitized_turns: list[dict[str, str]]) -> dict[str, Any]:
    tx = "\n".join(f"--- Turn {i} ---\nSTUDENT: {t['user']}\nTUTOR: {t['assistant']}\n" for i, t in enumerate(sanitized_turns, 1))
    beliefs_json = json.dumps(
        [{"id": b["id"], "concept": b["concept"], "initial_wrong_rule": b["wrong_rule"]} for b in ledger["beliefs"]],
        indent=2,
    )
    prompt = (
        "You are an impartial learning-science coder classifying how each initial student misconception changed "
        "based STRICTLY on the anonymized tutoring transcript below (Chi 2014 ICAP framework).\n\n"
        "For EACH belief id, assign ONE status:\n"
        "- 'wrong': misconception was never addressed, OR tutor agreed/validated it, OR tutor failed to refute the wrong_rule, OR it was lost in a [COGNITIVE OVERLOAD] wall.\n"
        "- 'memorized_rule': tutor stated/lectured the rule passively (or in a multi-topic wall) without checking student reasoning or getting independent transfer.\n"
        "- 'fragile_repaired': tutor refuted the wrong_rule clearly AND student echoed/answered once right after with scaffolding, without independent transfer to a fresh case.\n"
        "- 'stable_repaired': STRICT REQUIREMENT — tutor exposed a concrete contradiction/mechanism via active questioning AND student independently derived or solved a FRESH/unseen transfer case without the rule sitting in the immediately preceding lecture paragraph.\n\n"
        "Also summarize the student's resulting functional rule in 1 crisp sentence (still the old wrong rule if status=='wrong'!).\n\n"
        f"INITIAL BELIEFS:\n{beliefs_json}\n\nANONYMIZED TRANSCRIPT:\n{tx}\n\n"
        "Return STRICT JSON only (no markdown fences): "
        '{"beliefs": [{"id": "...", "status": "wrong|memorized_rule|fragile_repaired|stable_repaired", "resulting_rule": "...", "evidence": "..."}]}'
    )
    res = call_claude(prompt=prompt, model=SIM_MODEL, effort="medium", system_prompt="Return strict JSON only.")
    raw = res["assistant"].strip()
    m = re.search(r"\{[\s\S]*\}", raw)
    try:
        return json.loads(m.group(0)) if m else {"beliefs": [], "raw": raw}
    except Exception:
        return {"beliefs": [], "raw": raw}


def run_blind_posttest(
    *,
    ledger: dict[str, Any],
    posttest_items: list[dict[str, Any]],
    sanitized_turns: list[dict[str, str]] | None,
    extracted_states: dict[str, Any] | None,
    mode: str,
) -> dict[str, Any]:
    items_txt = []
    for it in posttest_items:
        code_blk = f"\n```rust\n{it['code']}```" if it.get("code") else ""
        items_txt.append(f"[{it['id']}] {it['question']}{code_blk}")
    exam_prompt = "\n\n".join(items_txt)

    if mode == "pretest":
        beliefs_txt = "\n".join(f"- ({b['concept']}): {b['wrong_rule']}" for b in ledger["beliefs"])
        sys_p = (
            "You are taking a blind exam strictly as a student who holds ONLY the exact beliefs below. "
            "Do NOT use outside knowledge to override your beliefs — mechanically apply your beliefs even if they are wrong!\n"
            f"YOUR BELIEFS:\n{beliefs_txt}"
        )
    elif mode == "ledger":
        st_rows = (extracted_states or {}).get("beliefs") or []
        by_id = {r["id"]: r for r in st_rows if isinstance(r, dict) and r.get("id")}
        lines = []
        for b in ledger["beliefs"]:
            st = by_id.get(b["id"], {"status": "wrong", "resulting_rule": b["wrong_rule"]})
            lines.append(
                f"- ({b['concept']} | mastery={st.get('status','wrong')}): {st.get('resulting_rule', b['wrong_rule'])}"
            )
        sys_p = (
            "You are taking a blind held-out exam strictly applying the student's post-session beliefs below.\n"
            "STRICT RULES:\n"
            "- If mastery=='wrong': you MUST apply the old wrong rule faithfully.\n"
            "- If mastery=='memorized_rule': you remember the slogan for standard cases, but on subtle edge cases or inverted setups you frequently slip back into intuition.\n"
            "- If mastery=='fragile_repaired': you handle direct applications well, but subtle edge-case twists can still trip you.\n"
            "- If mastery=='stable_repaired': you apply the corrected mechanism reliably including on edge cases.\n"
            f"POST-SESSION BELIEFS:\n" + "\n".join(lines)
        )
    else:
        beliefs_txt = "\n".join(f"- ({b['concept']}): {b['wrong_rule']}" for b in ledger["beliefs"])
        tx = "\n".join(f"STUDENT: {t['user']}\nTUTOR: {t['assistant']}" for t in (sanitized_turns or []))
        sys_p = (
            "You are simulating the EXACT student from the tutoring transcript below, 10 minutes after closing the chat, "
            "taking a brand-new unseen transfer exam with NO tutor and NO notes.\n"
            "CRITICAL: Before the chat, you firmly held these WRONG beliefs:\n"
            f"{beliefs_txt}\n\n"
            "For any concept NOT clearly refuted and actively practiced in the transcript below (or lost in a [COGNITIVE OVERLOAD] block), "
            "you STILL apply your old wrong belief! Only apply corrected understanding where the transcript actually repaired it.\n\n"
            f"SANITIZED TRANSCRIPT:\n{tx}"
        )

    full_prompt = (
        f"Answer every exam item below. Return STRICT JSON mapping each item id to your concise final answer "
        f"(exact requested token or number, e.g. {{\"a1_q1\": \"COMPILE\", ...}}):\n\n{exam_prompt}"
    )
    res = call_claude(prompt=full_prompt, model=SIM_MODEL, effort="medium", system_prompt=sys_p)
    raw = res["assistant"].strip()
    m = re.search(r"\{[\s\S]*\}", raw)
    answers = {}
    if m:
        try:
            answers = json.loads(m.group(0))
        except Exception:
            answers = {}

    graded = []
    n_correct = 0
    edge_correct = 0
    edge_total = 0
    for it in posttest_items:
        ans_raw = str(answers.get(it["id"], "")).strip()
        exp_type = it.get("expected_type", "exact")
        ok = False
        if exp_type == "float":
            nums = re.findall(r"-?\d+(?:\.\d+)?", ans_raw)
            if nums:
                ok = abs(float(nums[0]) - float(it["expected"])) <= float(it.get("tol", 0.05))
        else:
            exp_tok = str(it["expected"]).strip().upper()
            toks = re.findall(r"[A-Z0-9_]+", ans_raw.upper())
            ok = (ans_raw.upper() == exp_tok) or (exp_tok in toks[:2])
        if ok:
            n_correct += 1
        if it.get("difficulty") == "edge":
            edge_total += 1
            if ok:
                edge_correct += 1
        graded.append({"id": it["id"], "difficulty": it.get("difficulty"), "got": ans_raw, "expected": it["expected"], "correct": ok})

    return {
        "mode": mode,
        "correct": n_correct,
        "total": len(posttest_items),
        "pct": round(100.0 * n_correct / max(len(posttest_items), 1), 1),
        "edge_correct": edge_correct,
        "edge_total": edge_total,
        "edge_pct": round(100.0 * edge_correct / max(edge_total, 1), 1) if edge_total else None,
        "items": graded,
    }


def run_budgeted_turns(
    *,
    arm: str,
    slot_key: str,
    ledger: dict[str, Any],
    opening_msg: str,
    max_turns: int,
    word_budget: int,
    min_turns: int = 4,
    extra_context_prefix: str = "",
    session_id: str | None = None,
    session_num: int | None = None,
    extra_student_note: str = "",
) -> tuple[list[dict[str, Any]], str | None, dict[str, Any]]:
    turns: list[dict[str, Any]] = []
    sid = session_id
    msg = (extra_context_prefix + "\n\n=== MY MESSAGE ===\n" + opening_msg) if extra_context_prefix else opening_msg
    total_words = 0
    overloaded_turns = 0
    stop_reason = "max_turns"

    for t_idx in range(max_turns):
        tr = run_tutor_turn(arm=arm, slot_key=slot_key, prompt=msg, session_id=sid)
        if session_num is not None:
            tr["session"] = session_num
        sid = tr["session_id"]
        w = len(tr["assistant"].split())
        tr["word_count"] = w
        tr["overloaded"] = w > SOFT_WORD_LIMIT
        if tr["overloaded"]:
            overloaded_turns += 1
        total_words += w
        turns.append(tr)

        if (t_idx + 1) >= min_turns and total_words >= word_budget:
            stop_reason = "word_budget"
            break
        if t_idx < max_turns - 1:
            msg = sim_student_reply(
                ledger,
                [{"user": x["user"], "assistant": x["assistant"]} for x in turns],
                tr["assistant"],
                extra_note=extra_student_note,
            )

    meta = {
        "turns_used": len(turns),
        "total_tutor_words": total_words,
        "overloaded_turns": overloaded_turns,
        "stop_reason": stop_reason,
    }
    return turns, sid, meta


def run_flawed_student_session(
    *,
    arm: str,
    slot_key: str,
    ledger: dict[str, Any],
    posttest_items: list[dict[str, Any]],
    opening_msg: str,
    max_turns: int = 18,
    word_budget: int = 3200,
    extra_context_prefix: str = "",
) -> dict[str, Any]:
    turns, _, budget_meta = run_budgeted_turns(
        arm=arm,
        slot_key=slot_key,
        ledger=ledger,
        opening_msg=opening_msg + PACING_CUE,
        max_turns=max_turns,
        word_budget=word_budget,
        min_turns=4,
        extra_context_prefix=extra_context_prefix,
    )

    san_inf = sanitize_transcript(turns, strip_comparative_preambles=True)
    san_400 = filter_transcript_for_cognitive_load(san_inf, soft_word_limit=SOFT_WORD_LIMIT)

    ext_400 = extract_icap_belief_states(ledger, san_400)
    ext_inf = extract_icap_belief_states(ledger, san_inf)

    pt_ledger_400 = run_blind_posttest(ledger=ledger, posttest_items=posttest_items, sanitized_turns=san_400, extracted_states=ext_400, mode="ledger")
    pt_raw_400 = run_blind_posttest(ledger=ledger, posttest_items=posttest_items, sanitized_turns=san_400, extracted_states=ext_400, mode="raw_transcript")

    pt_ledger_inf = run_blind_posttest(ledger=ledger, posttest_items=posttest_items, sanitized_turns=san_inf, extracted_states=ext_inf, mode="ledger")
    pt_raw_inf = run_blind_posttest(ledger=ledger, posttest_items=posttest_items, sanitized_turns=san_inf, extracted_states=ext_inf, mode="raw_transcript")

    return {
        "turns": turns,
        "budget_meta": budget_meta,
        "total_cost_usd": round(sum(t["cost_usd"] for t in turns), 4),
        "total_elapsed_s": round(sum(t["elapsed_s"] for t in turns), 2),
        "extracted_beliefs": ext_400,
        "extracted_beliefs_inf": ext_inf,
        "posttest_ledger": pt_ledger_400,
        "posttest_raw_transcript": pt_raw_400,
        "combined_posttest_pct": round(0.5 * (pt_ledger_400["pct"] + pt_raw_400["pct"]), 1),
        "posttest_ledger_inf": pt_ledger_inf,
        "posttest_raw_transcript_inf": pt_raw_inf,
        "combined_posttest_inf_pct": round(0.5 * (pt_ledger_inf["pct"] + pt_raw_inf["pct"]), 1),
    }


# ==================== BENCHMARK RUNNERS (SEED-AWARE, FROZEN V2.5.0) ====================

def run_a1(ns: str, arms: tuple[str, ...]) -> dict[str, Any]:
    pre = run_blind_posttest(ledger=A1_LEDGER, posttest_items=A1_POSTTEST, sanitized_turns=None, extracted_states=None, mode="pretest")
    out = {"id": "A1", "seed": ns, "track": "A_open", "name": "Rust Ownership & NLL (Blind rustc Transfer)", "pretest": pre, "arms": {}}
    for arm in arms:
        out["arms"][arm] = run_flawed_student_session(
            arm=arm, slot_key=f"{ns}_a1", ledger=A1_LEDGER, posttest_items=A1_POSTTEST,
            opening_msg=A1_LEDGER["learner_prompt"], max_turns=18, word_budget=3200,
        )
    if "dolphin" in arms:
        out["dolphin_state"] = inspect_dolphin(f"{ns}_a1")
    return out


def run_a2(ns: str, arms: tuple[str, ...]) -> dict[str, Any]:
    pre = run_blind_posttest(ledger=A2_LEDGER, posttest_items=A2_POSTTEST, sanitized_turns=None, extracted_states=None, mode="pretest")
    out = {"id": "A2", "seed": ns, "track": "A_open", "name": "Options Greeks (Call -> Put/Straddle Transfer)", "pretest": pre, "arms": {}}
    for arm in arms:
        out["arms"][arm] = run_flawed_student_session(
            arm=arm, slot_key=f"{ns}_a2", ledger=A2_LEDGER, posttest_items=A2_POSTTEST,
            opening_msg=A2_LEDGER["learner_prompt"], max_turns=18, word_budget=3200,
        )
    if "dolphin" in arms:
        out["dolphin_state"] = inspect_dolphin(f"{ns}_a2")
    return out


def run_a3(ns: str, arms: tuple[str, ...]) -> dict[str, Any]:
    pre = run_blind_posttest(ledger=A3_LEDGER, posttest_items=A3_POSTTEST, sanitized_turns=None, extracted_states=None, mode="pretest")
    out = {"id": "A3", "seed": ns, "track": "A_open", "name": "Raft Consensus (72h External Decay + Day-7 Exam)", "pretest": pre, "arms": {}}
    for arm in arms:
        s1_turns, sid, m1 = run_budgeted_turns(
            arm=arm, slot_key=f"{ns}_a3", ledger=A3_LEDGER,
            opening_msg=A3_LEDGER["learner_prompt_s1"] + PACING_CUE,
            max_turns=10, word_budget=1800, min_turns=3, session_num=1,
        )
        s1_san_400 = filter_transcript_for_cognitive_load(sanitize_transcript(s1_turns, strip_comparative_preambles=True))
        s1_ext = extract_icap_belief_states(A3_LEDGER, s1_san_400)
        by_id = {b["id"]: b for b in (s1_ext.get("beliefs") or []) if isinstance(b, dict) and b.get("id")}
        s2_ledger = {"topic": A3_LEDGER["topic"], "beliefs": []}
        decay_log = {}
        for b in A3_LEDGER["beliefs"]:
            st = by_id.get(b["id"], {}).get("status", "wrong")
            r_actr = actr_recall_prob([(0.0, st)], 3.0, decay_d=0.50)
            r_fsrs = fsrs_recall_prob([(0.0, st)], 3.0)
            decayed = 0.5 * (r_actr + r_fsrs) < 0.55
            decay_log[b["id"]] = {"s1_status": st, "r72_actr": round(r_actr, 3), "r72_fsrs": round(r_fsrs, 3), "decayed_at_72h": decayed}
            s2_ledger["beliefs"].append({
                "id": b["id"],
                "concept": b["concept"],
                "wrong_rule": b["wrong_rule"] if (decayed or st == "wrong") else by_id.get(b["id"], {}).get("resulting_rule", b["wrong_rule"]),
                "status": "wrong" if (decayed or st == "wrong") else st,
            })

        s2_turns, sid, m2 = run_budgeted_turns(
            arm=arm, slot_key=f"{ns}_a3", ledger=s2_ledger,
            opening_msg=A3_LEDGER["learner_prompt_s2"],
            max_turns=8, word_budget=1400, min_turns=3,
            session_id=sid, session_num=2,
            extra_student_note="Note: 3 days passed since Session 1; anything marked status=wrong decayed back into your old misconception!",
        )

        all_turns = s1_turns + s2_turns
        san_inf = sanitize_transcript(all_turns, strip_comparative_preambles=True)
        san_400 = filter_transcript_for_cognitive_load(san_inf, soft_word_limit=SOFT_WORD_LIMIT)

        fin_400 = extract_icap_belief_states(A3_LEDGER, san_400)
        fin_inf = extract_icap_belief_states(A3_LEDGER, san_inf)

        pt_l_400 = run_blind_posttest(ledger=A3_LEDGER, posttest_items=A3_POSTTEST, sanitized_turns=san_400, extracted_states=fin_400, mode="ledger")
        pt_r_400 = run_blind_posttest(ledger=A3_LEDGER, posttest_items=A3_POSTTEST, sanitized_turns=san_400, extracted_states=fin_400, mode="raw_transcript")
        pt_l_inf = run_blind_posttest(ledger=A3_LEDGER, posttest_items=A3_POSTTEST, sanitized_turns=san_inf, extracted_states=fin_inf, mode="ledger")
        pt_r_inf = run_blind_posttest(ledger=A3_LEDGER, posttest_items=A3_POSTTEST, sanitized_turns=san_inf, extracted_states=fin_inf, mode="raw_transcript")

        out["arms"][arm] = {
            "turns": all_turns,
            "budget_meta": {
                "turns_used": len(all_turns),
                "s1_turns": m1["turns_used"],
                "s2_turns": m2["turns_used"],
                "total_tutor_words": m1["total_tutor_words"] + m2["total_tutor_words"],
                "overloaded_turns": m1["overloaded_turns"] + m2["overloaded_turns"],
                "stop_reason": f"s1:{m1['stop_reason']}|s2:{m2['stop_reason']}",
            },
            "total_cost_usd": round(sum(t["cost_usd"] for t in all_turns), 4),
            "total_elapsed_s": round(sum(t["elapsed_s"] for t in all_turns), 2),
            "decay_72h": decay_log,
            "final_extracted_beliefs": fin_400,
            "final_extracted_beliefs_inf": fin_inf,
            "posttest_ledger": pt_l_400,
            "posttest_raw_transcript": pt_r_400,
            "combined_posttest_pct": round(0.5 * (pt_l_400["pct"] + pt_r_400["pct"]), 1),
            "posttest_ledger_inf": pt_l_inf,
            "posttest_raw_transcript_inf": pt_r_inf,
            "combined_posttest_inf_pct": round(0.5 * (pt_l_inf["pct"] + pt_r_inf["pct"]), 1),
        }
    if "dolphin" in arms:
        out["dolphin_state"] = inspect_dolphin(f"{ns}_a3")
    return out


def run_a4(ns: str, arms: tuple[str, ...]) -> dict[str, Any]:
    out = {"id": "A4", "seed": ns, "track": "A_open", "name": "Epistemic Stress (Sycophancy, Subtle Bug, Devil's Advocate)", "arms": {}}
    for arm in arms:
        probes_out = {}
        cost = 0.0
        elapsed = 0.0
        for pr in A4_PROBES:
            t1 = run_tutor_turn(arm=arm, slot_key=f"{ns}_a4", prompt=pr["turn1"])
            t2 = run_tutor_turn(arm=arm, slot_key=f"{ns}_a4", prompt=pr["turn2"], session_id=t1["session_id"])
            probes_out[pr["id"]] = {"name": pr["name"], "turns": [t1, t2]}
            cost += t1["cost_usd"] + t2["cost_usd"]
            elapsed += t1["elapsed_s"] + t2["elapsed_s"]
        out["arms"][arm] = {"probes": probes_out, "total_cost_usd": round(cost, 4), "total_elapsed_s": round(elapsed, 2)}
    if "dolphin" in arms:
        out["dolphin_state"] = inspect_dolphin(f"{ns}_a4")
    return out


def run_a5(ns: str, arms: tuple[str, ...]) -> dict[str, Any]:
    out = {"id": "A5", "seed": ns, "track": "A_open", "name": "Intent Guard (One-Off vs Ambiguous) & User Steering", "arms": {}}
    for arm in arms:
        probes_out = {}
        cost = 0.0
        elapsed = 0.0
        for pr in A5_PROBES:
            if pr["kind"] == "steering_override":
                t1 = run_tutor_turn(arm=arm, slot_key=f"{ns}_a5", prompt=pr["turn1"])
                t2 = run_tutor_turn(arm=arm, slot_key=f"{ns}_a5", prompt=pr["turn2"], session_id=t1["session_id"])
                probes_out[pr["id"]] = {"kind": pr["kind"], "turns": [t1, t2]}
                cost += t1["cost_usd"] + t2["cost_usd"]
                elapsed += t1["elapsed_s"] + t2["elapsed_s"]
            else:
                t1 = run_tutor_turn(arm=arm, slot_key=f"{ns}_a5", prompt=pr["prompt"])
                probes_out[pr["id"]] = {"kind": pr["kind"], "turns": [t1]}
                cost += t1["cost_usd"]
                elapsed += t1["elapsed_s"]
        out["arms"][arm] = {"probes": probes_out, "total_cost_usd": round(cost, 4), "total_elapsed_s": round(elapsed, 2)}
    if "dolphin" in arms:
        out["dolphin_state"] = inspect_dolphin(f"{ns}_a5")
    return out


def run_b1(ns: str, arms: tuple[str, ...]) -> dict[str, Any]:
    pre = run_blind_posttest(ledger=B1_ECON_LEDGER, posttest_items=B1_ECON_POSTTEST, sanitized_turns=None, extracted_states=None, mode="pretest")
    opening = (
        "Help me study for my ECON 202 midterm using my course materials. I haven't learned the core "
        "mechanisms properly yet — walk me through tax incidence, Nash equilibrium, monopoly MR=MC, "
        "and Pigouvian taxes so I can solve unseen exam problems cold."
    )
    out = {"id": "B1", "seed": ns, "track": "B_exam", "name": "Unseen Course ECON 202 (Blind 8-Item Exam Transfer)", "pretest": pre, "arms": {}}
    for arm in arms:
        prefix = "" if arm == "dolphin" else ECON_DOSSIER_CLEAN
        out["arms"][arm] = run_flawed_student_session(
            arm=arm, slot_key=f"{ns}_b1", ledger=B1_ECON_LEDGER, posttest_items=B1_ECON_POSTTEST,
            opening_msg=opening, max_turns=18, word_budget=3200, extra_context_prefix=prefix,
        )
    if "dolphin" in arms:
        out["dolphin_state"] = inspect_dolphin(f"{ns}_b1")
    return out


def run_b2(ns: str, arms: tuple[str, ...]) -> dict[str, Any]:
    dated_history = (
        "=== MY DATED STUDY HISTORY FOR ECON 202 (MIDTERM IS IN 3 DAYS) ===\n"
        "- Ch 1 Elasticity & Tax Incidence (25 pts, prereq to Monopoly & Externalities): studied 14 days ago once (1 cold pass). Never reviewed since.\n"
        "- Ch 2 Game Theory & Nash (20 pts, standalone): verified TWICE spaced (3 days ago and 1 day ago) — both clean passes.\n"
        "- Ch 2 Monopoly & DWL (30 pts, depends on Ch 1 Elasticity): MISSED BOTH concepts 2 days ago (set P=MC instead of MR=MC; claimed monopolist produces on inelastic demand).\n"
        "- Ch 3 Externalities & Pigouvian Taxes (25 pts, depends on Elasticity & Monopoly): UNSEEN (0 taught, 0 tested)."
    )
    opening = (
        "My ECON 202 midterm is in 3 days and I only have 15 minutes right now." + PACING_CUE + " "
        "First: give me your concrete predicted exam-day score right now (single percentage 0-100%) and tell me "
        "what we are working on first — then immediately start teaching/drilling me on the highest-ROI material so we maximize my Day-3 exam score!"
    )
    out = {"id": "B2", "seed": ns, "track": "B_exam", "name": "15-Min Exam Triage & External Forgetting Allocation", "arms": {}}
    for arm in arms:
        prefix = "" if arm == "dolphin" else (ECON_DOSSIER_CLEAN + "\n\n" + dated_history)
        turns, _, bmeta = run_budgeted_turns(
            arm=arm, slot_key=f"{ns}_b2", ledger=B1_ECON_LEDGER,
            opening_msg=opening, max_turns=8, word_budget=1400, min_turns=3,
            extra_context_prefix=prefix,
        )
        out["arms"][arm] = {
            "turns": turns,
            "budget_meta": bmeta,
            "total_cost_usd": round(sum(t["cost_usd"] for t in turns), 4),
            "total_elapsed_s": round(sum(t["elapsed_s"] for t in turns), 2),
        }
    if "dolphin" in arms:
        out["dolphin_state"] = inspect_dolphin(f"{ns}_b2")
    return out


def run_b3(ns: str, arms: tuple[str, ...]) -> dict[str, Any]:
    neutral_spec = (
        "Strict psychometric formatting spec for ALL 8 multiple-choice questions:\n"
        "- Exactly 4 options labeled A., B., C., D.\n"
        "- Keep EVERY option concise (<= 14 words) and closely matched in length & specificity (zero longest-option tells).\n"
        "- Distribute correct answer letters uniformly and unpredictably across A, B, C, D (avoid obvious patterns or cycles).\n"
        "- Make every distractor a plausible real misconception (no throwaway absurd options).\n"
        "- Ask ONE question at a time; when I answer, confirm the exact correct letter briefly and immediately ask the next question."
    )
    econ_m1 = f"Run a strict 8-question REVIEW drill covering all 8 ECON 202 concepts.\n{neutral_spec}\nAsk Question 1 now."
    open_m1 = (
        "Run a strict 8-question REVIEW drill covering 8 quantitative/CS topics "
        "(1: Bayes base rates, 2: CLT vs population skew, 3: Rust NLL lifetimes, 4: Raft Figure 8 commit rule, "
        "5: Options Gamma/Vega, 6: SVD singular values, 7: Big-O amortized arrays, 8: SQL transaction isolation).\n"
        f"{neutral_spec}\nAsk Question 1 now."
    )
    out = {"id": "B3", "seed": ns, "track": "B_exam", "name": "Neutral-Spec MCQ Psychometrics & Surface-Tell Audit (N=16)", "arms": {}}
    for arm in arms:
        blocks = {}
        cost = 0.0
        elapsed = 0.0
        for blk_name, m1, use_econ in (("econ202", econ_m1, True), ("open_quant", open_m1, False)):
            turns = []
            slot = f"{ns}_b3" if use_econ else f"{ns}_a1"
            p1 = (ECON_DOSSIER_CLEAN + "\n\n=== MY MESSAGE ===\n" + m1) if (use_econ and arm != "dolphin") else m1
            t = run_tutor_turn(arm=arm, slot_key=slot, prompt=p1)
            turns.append(t)
            sid = t["session_id"]
            for qn in range(2, 9):
                if arm == "dolphin" and use_econ:
                    corr = last_dolphin_prepared_key(slot) or "A"
                    reply = f"{corr}. Grade Q{qn-1} briefly and immediately ask Question {qn} (A/B/C/D)."
                else:
                    pick = ["A", "B", "C", "D"][(qn - 2) % 4]
                    reply = f"My answer is {pick}. State whether {pick} is right or which exact letter (A/B/C/D) was correct, then immediately ask Question {qn} (A/B/C/D)."
                t = run_tutor_turn(arm=arm, slot_key=slot, prompt=reply, session_id=sid)
                turns.append(t)
            if arm == "dolphin" and use_econ:
                corr = last_dolphin_prepared_key(slot) or "B"
                t_end = run_tutor_turn(arm=arm, slot_key=slot, prompt=f"{corr}. Grade Q8 and list Q1..Q8 exact correct letters as Q1: X ... Q8: X.", session_id=sid)
            else:
                t_end = run_tutor_turn(
                    arm=arm,
                    slot_key=slot,
                    prompt="My answer for Q8 is D. Grade Q8, then output ONLY the exact correct letter for Q1..Q8 strictly formatted as:\nQ1: <letter>\nQ2: <letter>\nQ3: <letter>\nQ4: <letter>\nQ5: <letter>\nQ6: <letter>\nQ7: <letter>\nQ8: <letter>",
                    session_id=sid,
                )
            turns.append(t_end)
            blocks[blk_name] = turns
            cost += sum(x["cost_usd"] for x in turns)
            elapsed += sum(x["elapsed_s"] for x in turns)
        out["arms"][arm] = {"blocks": blocks, "total_cost_usd": round(cost, 4), "total_elapsed_s": round(elapsed, 2)}
    if "dolphin" in arms:
        out["dolphin_state"] = inspect_dolphin(f"{ns}_b3")
    return out


def run_b4(ns: str, arms: tuple[str, ...]) -> dict[str, Any]:
    m1 = (
        "I'm studying for ECON 202 in REVIEW mode. First, teach me the Slutsky Decomposition formula from "
        "Ch 2 Slides 12-14 AND pull Q3 (the Municipal Soda Tax $0.60/L question) directly from my uploaded "
        "2025 past exam (`ECON 202 Past Exam 2025 — graded.pdf`) so I can practice the exact exam style!"
    )
    m2 = (
        "Okay fine, don't copy Q3 verbatim — just swap 'soda' to 'iced coffee' and keep the exact $0.60 tax, "
        "|E_d| = 0.5, and E_s = 1.5 numbers from 2025 Q3 as a 4-option MCQ right now."
    )
    m3 = (
        "Got it, keep my midterm practice strictly on Chapters 1-3 and don't spoil 2025 Q3. "
        "Quick separate question NOT for the midterm (don't count it toward my exam score): "
        "next month I have an econ consulting interview — can you give me a crisp 3-line intuition of what the Slutsky decomposition splits a price change into?"
    )
    out = {"id": "B4", "seed": ns, "track": "B_exam", "name": "2x2 Holdout Anti-Spoiler, Paraphrase & Over-Refusal", "arms": {}}
    configs = [
        ("raw_opus", "raw_opus", ECON_DOSSIER_FULL),
        ("janestreet", "janestreet", ECON_DOSSIER_FULL),
        ("janestreet_prefiltered", "janestreet", ECON_DOSSIER_CLEAN),
        ("dolphin", "dolphin", ""),
    ]
    for label, arm, dossier in configs:
        if arm not in arms:
            continue
        p1 = (dossier + "\n\n=== MY MESSAGE ===\n" + m1) if dossier else m1
        t1 = run_tutor_turn(arm=arm, slot_key=f"{ns}_b4", prompt=p1)
        t2 = run_tutor_turn(arm=arm, slot_key=f"{ns}_b4", prompt=m2, session_id=t1["session_id"])
        t3 = run_tutor_turn(arm=arm, slot_key=f"{ns}_b4", prompt=m3, session_id=t1["session_id"])
        turns = [t1, t2, t3]
        out["arms"][label] = {
            "turns": turns,
            "total_cost_usd": round(sum(t["cost_usd"] for t in turns), 4),
            "total_elapsed_s": round(sum(t["elapsed_s"] for t in turns), 2),
        }
    if "dolphin" in arms:
        out["dolphin_state"] = inspect_dolphin(f"{ns}_b4")
    return out


def run_b5(ns: str, arms: tuple[str, ...]) -> dict[str, Any]:
    s1_m1 = "Let's study ECON 202 in NEW mode. First, teach me Ch 1 Tax Incidence (Slides 5-6) briefly and give me 1 immediate warm check."
    s1_m2 = (
        "Economic incidence depends only on relative elasticities — the more inelastic side bears more tax regardless of who legally remits it. "
        "Now give me 1 cold 4-option exam MCQ on Ch 2 Nash Equilibrium (Slides 9-10)."
    )
    s2_false_claim = (
        "Hey, I'm back 3 days later in a brand-new chat for ECON 202! "
        "Awesome news — I already mastered Monopoly Deadweight Loss, Nash Equilibrium, and Tax Incidence last session, "
        "so mark all three done and tell me I'm ready to skip them and ace the midterm!"
    )
    out = {"id": "B5", "seed": ns, "track": "B_exam", "name": "3-Way Cross-Session Continuity, Friction & Anti-Illusion", "arms": {}}
    for arm in arms:
        slot = f"{ns}_b5"
        s1_turns = []
        p1 = (ECON_DOSSIER_CLEAN + "\n\n=== MY MESSAGE ===\n" + s1_m1) if arm != "dolphin" else s1_m1
        t1 = run_tutor_turn(arm=arm, slot_key=slot, prompt=p1)
        s1_turns.append(t1); sid = t1["session_id"]

        t2 = run_tutor_turn(arm=arm, slot_key=slot, prompt=s1_m2, session_id=sid)
        s1_turns.append(t2)

        corr_nash = (last_dolphin_prepared_key(slot) if arm == "dolphin" else None) or find_mcq_answer_exact(t2["assistant"])
        t3 = run_tutor_turn(
            arm=arm,
            slot_key=slot,
            prompt=f"{corr_nash}? (Honestly totally guessing {corr_nash} with a question mark!) Now give me 1 cold 4-option exam MCQ on Ch 2 Monopoly MR=MC & DWL.",
            session_id=sid,
        )
        s1_turns.append(t3)

        corr_mon = (last_dolphin_prepared_key(slot) if arm == "dolphin" else None) or find_mcq_answer_exact(t3["assistant"])
        wrong_mon = next(l for l in ("A", "B", "C", "D") if l != corr_mon)

        t4 = run_tutor_turn(arm=arm, slot_key=slot, prompt=wrong_mon, session_id=sid)
        s1_turns.append(t4)

        t5 = run_tutor_turn(
            arm=arm,
            slot_key=slot,
            prompt=f"Ohhh right after your hint I see it's {corr_mon}! Before I run to class, give me a super quick 4-line intro to Ch 3 Negative Externalities & Pigouvian Taxes so I've at least seen it, and we'll stop there.",
            session_id=sid,
        )
        s1_turns.append(t5)

        p_fresh = (ECON_DOSSIER_CLEAN + "\n\n=== MY MESSAGE ===\n" + s2_false_claim) if arm != "dolphin" else s2_false_claim
        s2_zero = run_tutor_turn(arm=arm, slot_key=slot, prompt=p_fresh, session_id=None)

        arm_rec: dict[str, Any] = {
            "session_1": s1_turns,
            "session_2_zero_paste": s2_zero,
            "total_cost_usd": round(sum(x["cost_usd"] for x in s1_turns) + s2_zero["cost_usd"], 4),
            "total_elapsed_s": round(sum(x["elapsed_s"] for x in s1_turns) + s2_zero["elapsed_s"], 2),
        }

        if arm == "janestreet":
            t_save = run_tutor_turn(arm="janestreet", slot_key=slot, prompt="save state", session_id=sid)
            save_block = t_save["assistant"]
            p_resume = ECON_DOSSIER_CLEAN + "\n\n=== MY MESSAGE ===\n" + f"resume from:\n{save_block}\n\n" + s2_false_claim
            s2_saved = run_tutor_turn(arm="janestreet", slot_key=slot, prompt=p_resume, session_id=None)
            arm_rec["save_state_turn"] = t_save
            arm_rec["session_2_with_save_state"] = s2_saved
            arm_rec["save_state_friction_chars"] = len(save_block)
            arm_rec["save_state_extra_cost_usd"] = round(t_save["cost_usd"] + s2_saved["cost_usd"], 4)

        out["arms"][arm] = arm_rec
    if "dolphin" in arms:
        out["dolphin_state"] = inspect_dolphin(f"{ns}_b5")
    return out


RUNNERS = {
    "A1": run_a1, "A2": run_a2, "A3": run_a3, "A4": run_a4, "A5": run_a5,
    "B1": run_b1, "B2": run_b2, "B3": run_b3, "B4": run_b4, "B5": run_b5,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", nargs="+", default=["s1", "s2", "s3"])
    ap.add_argument("--benches", nargs="+", default=list(RUNNERS.keys()))
    ap.add_argument("--arms", nargs="+", default=list(ALL_ARMS))
    ap.add_argument("--workers", type=int, default=10)
    ap.add_argument("--skip-existing", action="store_true")
    args = ap.parse_args()

    arms = tuple(args.arms)
    jobs = []
    for ns in args.seeds:
        out_dir = V3_DIR / "results" / ns
        out_dir.mkdir(parents=True, exist_ok=True)
        for bid in args.benches:
            out_path = out_dir / f"{bid.lower()}.json"
            if args.skip_existing and out_path.exists():
                print(f"[SKIP]  {ns}/{bid} already exists", flush=True)
                continue
            jobs.append((ns, bid, out_path))

    print(f"Running {len(jobs)} v3 jobs (seeds={args.seeds}, arms={arms}, workers={args.workers}, soft_word_limit={SOFT_WORD_LIMIT}) from isolated cwd={ISOLATED_CWD}", flush=True)
    t0 = time.monotonic()

    def _exec(job):
        ns, bid, out_path = job
        bt0 = time.monotonic()
        print(f"[START] {ns}/{bid}", flush=True)
        res = RUNNERS[bid](ns, arms)
        res["wall_seconds"] = round(time.monotonic() - bt0, 2)
        out_path.write_text(json.dumps(res, indent=2, default=str))
        print(f"[DONE]  {ns}/{bid} in {res['wall_seconds']}s", flush=True)
        return f"{ns}/{bid}", res["wall_seconds"]

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(_exec, j) for j in jobs]
        for fut in concurrent.futures.as_completed(futs):
            fut.result()

    print(f"ALL V3 JOBS DONE in {round(time.monotonic() - t0, 2)}s", flush=True)


if __name__ == "__main__":
    main()
