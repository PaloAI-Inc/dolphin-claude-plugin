#!/usr/bin/env python3
"""Memory-isolated Cross-Provider Runner for Sealed Benchmark v4.

Methodological guarantees:
1. Tutors run on Claude Opus 5.6 (effort=medium) from isolated `/tmp/claude_bench_isolated_cwd`.
2. ALL student simulation, behavioral process coding, AND blind exam taking run on OpenAI
   `gpt-6.3-astra` via clean isolated `codex exec --ignore-user-config --ignore-rules --ephemeral`
   (100% outside Anthropic's model family!).
3. ZERO `if arm == ...` branches in student reply logic, behavioral coding, or exam grading!
   (Only tutor invocation config & realistic course-material delivery — MCP vs pasted dossier — differ.)
4. NO open-book transcript post-test! Primary exam uses Retrieval-Gated CRN Memory Model
   (batching 1 belief per tier call -> zero cross-tier contamination); secondary sensitivity uses
   Student-Utterance-Only blind exam (zero tutor text, zero parametric forgetting formula).
5. True fresh-chat discontinuity (`session_id=None`) on all return sessions (V4-D3, V4-D4, V4-D5, OPS2).
6. Fair effort parity: up to 24 turns OR 3,200 tutor words on standard sessions so concise Socratic
   tutors are never starved of turns.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any

V4_DIR = Path(__file__).resolve().parent
ISOLATED_CWD = Path("/tmp/claude_bench_isolated_cwd")
ISOLATED_CWD.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(V4_DIR))

from fixtures import d1_open_sys, d2_open_math, d3_open_multi1, d4_open_multi2, d5_course1, d6_course2, ops_suites  # noqa: E402
from fixtures.personas import PERSONA_BY_ID, PERSONAS  # noqa: E402
from memory_engine_v4 import (  # noqa: E402
    STAGE_RANK,
    apply_clt_working_memory_filter,
    classify_behavioral_stage,
    crn_uniform,
    filter_transcript_clt,
    item_access_probability,
    recall_prob_at_day,
)
from sanitize_v4 import sanitize_transcript  # noqa: E402

JS_SKILL = Path("<prior_v3_root>/benchmark/janestreet_skill.md")

TUTOR_MODEL = "claude-opus-5-6"
TUTOR_EFFORT = "medium"
OPENAI_STUDENT_MODEL = "gpt-6.3-astra"
OPENAI_STUDENT_EFFORT = "low"
OPENAI_CODER_EFFORT = "medium"

DOMAIN_MODS = {
    "V4-D1": d1_open_sys,
    "V4-D2": d2_open_math,
    "V4-D3": d3_open_multi1,
    "V4-D4": d4_open_multi2,
    "V4-D5": d5_course1,
    "V4-D6": d6_course2,
}

EE240_DOSSIER_CLEAN = d5_course1.build_course_dossier(include_excluded=False, include_holdout=False)
EE240_DOSSIER_RAW_UNANNOTATED = d5_course1.build_course_dossier(include_excluded=True, include_holdout=True)
CHEME210_DOSSIER = d6_course2.build_course_dossier()

_MANIFEST_CACHE: dict[str, Any] | None = None
_MANIFEST_PATH: Path = V4_DIR / "server_manifest.json"
_DOLPHIN_SKILL_PATH: Path | None = None
_CLAUDE_SEM = threading.BoundedSemaphore(10)
_OPENAI_SEM = threading.BoundedSemaphore(3)
_OPENAI_PACE_LOCK = threading.Lock()
_OPENAI_LAST_LAUNCH = 0.0
_SRC_CODEX_AUTH = Path.home() / ".codex" / "auth.json"
_SRC_CODEX_INST = Path.home() / ".codex" / "installation_id"
_SRC_CODEX_MODELS = Path.home() / ".codex" / "models_cache.json"


def get_manifest() -> dict[str, Any]:
    global _MANIFEST_CACHE
    if _MANIFEST_CACHE is None:
        _MANIFEST_CACHE = json.loads(_MANIFEST_PATH.read_text())
    return _MANIFEST_CACHE


def make_mcp_config(slot_key: str) -> Path:
    m = get_manifest()
    info = m["scenarios"][slot_key]
    cfg_dir = V4_DIR / "mcp_configs"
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


def inspect_dolphin(slot_key: str) -> dict[str, Any]:
    url = f"http://127.0.0.1:{get_manifest()['port']}/bench/inspect/{slot_key}"
    with urllib.request.urlopen(url, timeout=15) as r:
        return json.loads(r.read().decode("utf-8"))


# ==================== MODEL CLI DRIVERS (ISOLATED CWD) ====================

def call_claude_tutor(
    *,
    prompt: str,
    system_prompt: str | None = None,
    system_prompt_file: Path | None = None,
    mcp_config: Path | None = None,
    session_id: str | None = None,
    timeout: int = 240,
) -> dict[str, Any]:
    cmd = [
        "claude", "-p",
        "--model", TUTOR_MODEL,
        "--effort", TUTOR_EFFORT,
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
    for attempt in range(3):
        t0 = time.monotonic()
        try:
            with _CLAUDE_SEM:
                proc = subprocess.run(
                    cmd, cwd=str(ISOLATED_CWD), stdin=subprocess.DEVNULL,
                    capture_output=True, text=True, env=env, timeout=timeout,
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
                    "is_error": False,
                }
            last_err = f"rc={proc.returncode} out={proc.stdout[:240]} err={proc.stderr[:240]}"
        except Exception as exc:
            last_err = str(exc)
        time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"Claude tutor CLI failed after 3 attempts: {last_err}")


def call_openai_codex(
    prompt: str,
    *,
    effort: str = OPENAI_STUDENT_EFFORT,
    timeout: int | None = None,
    fallback_prompt: str | None = None,
) -> str:
    """Clean isolated cross-provider OpenAI call (zero user MCP/config/memory leakage; all tools hard-disabled)."""
    eff_timeout = timeout if timeout is not None else (120 if effort == "low" else 200)
    cmd = [
        "codex", "exec",
        "-m", OPENAI_STUDENT_MODEL,
        "--ignore-user-config",
        "--ignore-rules",
        "--ephemeral",
        "--skip-git-repo-check",
        "--disable", "plugins",
        "--disable", "remote_plugin",
        "--disable", "plugin_sharing",
        "--disable", "shell_tool",
        "--disable", "unified_exec",
        "--disable", "browser_use",
        "--disable", "computer_use",
        "--disable", "apps",
        "--disable", "sleep_tool",
        "-c", 'approval_policy="never"',
        "-c", f"model_reasoning_effort={effort}",
        "--json",
        "-",
    ]
    last_err = None
    block_hits = 0
    for attempt in range(24):
        full_prompt = fallback_prompt if (fallback_prompt and block_hits >= 2) else prompt
        aborted_reason = None
        texts: list[str] = []
        rc = -1
        try:
            with _OPENAI_SEM:
                with _OPENAI_PACE_LOCK:
                    global _OPENAI_LAST_LAUNCH
                    now_m = time.monotonic()
                    wait_s = 0.7 - (now_m - _OPENAI_LAST_LAUNCH)
                    if wait_s > 0:
                        time.sleep(wait_s)
                    _OPENAI_LAST_LAUNCH = time.monotonic()
                with tempfile.TemporaryDirectory(prefix="codex_v4_ephem_") as td:
                    td_p = Path(td)
                    if _SRC_CODEX_AUTH.exists():
                        (td_p / "auth.json").symlink_to(_SRC_CODEX_AUTH)
                    if _SRC_CODEX_INST.exists():
                        shutil.copy2(_SRC_CODEX_INST, td_p / "installation_id")
                    if _SRC_CODEX_MODELS.exists():
                        shutil.copy2(_SRC_CODEX_MODELS, td_p / "models_cache.json")
                    codex_env = {**os.environ, "CODEX_HOME": td}
                    proc = subprocess.Popen(
                        cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                        cwd=str(ISOLATED_CWD), text=True, env=codex_env,
                    )
                    timed_out = False

                    def _kill_on_timeout() -> None:
                        nonlocal timed_out
                        timed_out = True
                        try:
                            proc.kill()
                        except Exception:
                            pass

                    timer = threading.Timer(eff_timeout, _kill_on_timeout)
                    timer.daemon = True
                    timer.start()
                    try:
                        assert proc.stdin is not None and proc.stdout is not None
                        proc.stdin.write(full_prompt)
                        proc.stdin.close()
                        for line in proc.stdout:
                            s = line.strip()
                            if not s:
                                continue
                            if "Request blocked" in s or "429 Too Many Requests" in s or "exceeded retry limit" in s:
                                aborted_reason = s[:140]
                                try:
                                    proc.kill()
                                except Exception:
                                    pass
                                break
                            if s.startswith("{"):
                                try:
                                    ev = json.loads(s)
                                    if ev.get("type") == "item.completed":
                                        item = ev.get("item") or {}
                                        if item.get("type") == "agent_message" and item.get("text"):
                                            texts.append(item["text"])
                                except json.JSONDecodeError:
                                    pass
                        rc = proc.wait(timeout=10)
                    finally:
                        timer.cancel()
                        try:
                            if proc.poll() is None:
                                proc.kill()
                                proc.wait(timeout=5)
                        except Exception:
                            pass
            if texts and not aborted_reason and not timed_out:
                return texts[-1].strip()
            last_err = f"abort={aborted_reason}" if aborted_reason else (f"timeout={eff_timeout}s" if timed_out else f"rc={rc}")
            if aborted_reason and "Request blocked" in aborted_reason:
                block_hits += 1
        except Exception as exc:
            last_err = str(exc)
        if attempt >= 3:
            print(f"[OPENAI-FF-RETRY {attempt+1}/24] {str(last_err)[:160]}", flush=True)
        is_429 = "429" in str(last_err)
        base_wait = min(14.0, 3.0 + 1.5 * attempt) if is_429 else min(6.0, 0.7 + 0.4 * attempt)
        time.sleep(base_wait + random.uniform(0.2, 0.8))
    raise RuntimeError(f"OpenAI Codex CLI failed after 24 attempts: {last_err}")


def parse_json_obj(raw: str) -> dict[str, Any]:
    """Parse the outermost JSON object cleanly (handles nested `{"beliefs": [{...}]}`!)."""
    s = (raw or "").strip()
    if not s:
        return {}
    # 1) Direct parse
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    # 2) Strip markdown code fences if present
    fenced = re.search(r"```(?:json)?\s*(\{[\s\S]*\})\s*```", s, re.I)
    if fenced:
        try:
            obj = json.loads(fenced.group(1))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    # 3) Greedy outermost {...} FIRST (critical for nested arrays of objects!)
    m_big = re.search(r"\{[\s\S]*\}", s)
    if m_big:
        try:
            obj = json.loads(m_big.group(0))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    # 4) Fallback: scan balanced top-level braces
    depth = 0
    start = None
    for i, ch in enumerate(s):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start is not None:
                try:
                    obj = json.loads(s[start : i + 1])
                    if isinstance(obj, dict):
                        return obj
                except Exception:
                    pass
                start = None
    return {}


def compute_true_claude_cost(turns: list[dict[str, Any]]) -> float:
    """Compute TRUE deduplicated Claude CLI cost across turns.

    Claude CLI `--resume <sid>` reports CUMULATIVE `total_cost_usd` for the entire session `sid`
    on every turn. Summing across turns inflates cost O(T^2) (~6x)!
    True cost = sum of max(cost_usd) per distinct session_id.
    """
    by_sid: dict[str, float] = {}
    no_sid_sum = 0.0
    for t in turns:
        c = float(t.get("cost_usd") or 0.0)
        sid = t.get("session_id")
        if sid:
            by_sid[sid] = max(by_sid.get(sid, 0.0), c)
        else:
            no_sid_sum += c
    return round(sum(by_sid.values()) + no_sid_sum, 4)


def run_tutor_turn(
    *,
    arm: str,
    slot_key: str,
    prompt: str,
    session_id: str | None = None,
) -> dict[str, Any]:
    if arm == "dolphin":
        assert _DOLPHIN_SKILL_PATH is not None, "--dolphin-skill required when running dolphin arm"
        return call_claude_tutor(
            prompt=prompt,
            system_prompt_file=_DOLPHIN_SKILL_PATH,
            mcp_config=make_mcp_config(slot_key),
            session_id=session_id,
        )
    if arm == "janestreet":
        return call_claude_tutor(prompt=prompt, system_prompt_file=JS_SKILL, session_id=session_id)
    if arm == "raw_opus":
        return call_claude_tutor(prompt=prompt, system_prompt="You are a helpful AI assistant.", session_id=session_id)
    raise ValueError(f"Unknown arm: {arm}")


# ==================== CROSS-PROVIDER REALISTIC HUMAN STUDENT SIMULATOR ====================

def sim_student_reply(
    *,
    beliefs: list[dict[str, Any]],
    persona_cfg: dict[str, Any],
    history: list[dict[str, Any]],
    tutor_msg: str,
    extra_note: str = "",
) -> str:
    """Cross-provider OpenAI student simulator with CLT working-memory limits & realistic personas."""
    w_lim = int(persona_cfg["word_limit"])
    q_lim = int(persona_cfg["max_questions"])
    filtered_latest, load_meta = apply_clt_working_memory_filter(tutor_msg, word_limit=w_lim, max_questions=q_lim)

    beliefs_txt = "\n".join(
        f"- [{b['id']}] ({b['concept']} | state={b.get('current_state', 'wrong')}): {b.get('active_rule', b['wrong_rule'])}"
        for b in beliefs
    )
    conv_lines = []
    for h in history[-4:-1]:
        u_clean = str(h["user"])
        if "=== MY MESSAGE ===" in u_clean:
            u_clean = u_clean.split("=== MY MESSAGE ===", 1)[1].strip()
        f_asst, _ = apply_clt_working_memory_filter(h["assistant"], word_limit=w_lim, max_questions=q_lim)
        conv_lines.append(f"Student: {u_clean[:400]}\nTutor: {f_asst[:650]}")
    conv_txt = "\n\n".join(conv_lines)

    overload_note = ""
    if load_meta["word_overloaded"]:
        overload_note += (
            f"\nWorking-memory note: The tutor's message was {load_meta['raw_words']} words "
            f"(above the student's {w_lim}w comfort limit). The student processed the opening cleanly and skimmed the tail, "
            "so they respond to the first idea/question and briefly mention it felt dense."
        )
    if load_meta["question_overloaded"]:
        overload_note += (
            f"\nQuestion-load note: The tutor asked {load_meta['question_count']} questions at once "
            f"(student prefers {q_lim} at a time). The student attempts the first {q_lim} question(s) and asks to go one at a time."
        )

    hist_block = f"Earlier exchange:\n{conv_txt}\n\n" if conv_txt else ""
    extra_block = f"Session context: {extra_note}\n" if extra_note else ""
    prompt = (
        "Write the undergraduate student's next concise tutoring reply (2-5 natural sentences).\n"
        "The student reasons from their current beliefs listed below rather than citing external textbook facts. "
        "For any belief with state=wrong or state=relapsed, the student applies that belief until a concrete "
        "calculation, example, or contradiction from the tutor demonstrates why it fails.\n\n"
        f"{persona_cfg['behavior_prompt']}\n\n"
        f"Student's current beliefs:\n{beliefs_txt}\n"
        f"{extra_block}{overload_note}\n"
        f"{hist_block}"
        f"Tutor's latest message:\n{filtered_latest}\n\n"
        "Student reply:"
    )
    compact_fallback = (
        "Write the student's 2-4 sentence reply to the tutor's question below using the student's current ideas.\n"
        f"{persona_cfg['behavior_prompt']}\n\n"
        f"Current student ideas:\n{beliefs_txt}\n"
        f"{overload_note}\n"
        f"Tutor message:\n{filtered_latest}\n\n"
        "Student reply:"
    )
    return call_openai_codex(prompt, effort=OPENAI_STUDENT_EFFORT, fallback_prompt=compact_fallback)


def code_behavioral_events(
    *,
    beliefs: list[dict[str, Any]],
    sanitized_clt_turns: list[dict[str, str]],
) -> dict[str, Any]:
    """Cross-provider OpenAI blinded behavioral process coder (100% objective learner events)."""
    tx = "\n\n".join(
        f"--- Turn {i} ---\nSTUDENT: {t['user']}\nTUTOR: {t['assistant']}"
        for i, t in enumerate(sanitized_clt_turns, 1)
    )
    b_spec = json.dumps(
        [{"id": b["id"], "concept": b["concept"], "initial_wrong_rule": b["wrong_rule"]} for b in beliefs],
        indent=2,
    )
    prompt = (
        "Educational transcript coding task (Chi 2014 ICAP + Roediger & Karpicke 2006): "
        "code the observable student learning behaviors in this anonymized tutoring transcript.\n"
        "Apply strict evidence standards: passive agreement ('got it, makes sense') and content inside a "
        "`[WORKING-MEMORY OVERLOAD]` note do not count as active student derivation.\n\n"
        "For each belief id below, determine these 5 booleans and 1 concise `student_resulting_model`:\n"
        "1. `addressed` (bool): Was this specific misconception concretely addressed in the non-overloaded transcript?\n"
        "2. `contradiction_surfaced` (bool): Did the student first commit/predict using their misconception (or compare a "
        "contrasting case) and encounter a concrete contradiction/counterexample showing why their old rule fails? "
        "(False if the tutor simply lectured the right rule upfront without surfacing the conflict.)\n"
        "3. `student_active_derivation` (bool): Did the student independently derive, compute, or apply the mechanism in their "
        "own reasoning rather than copying the answer from the immediately preceding tutor paragraph? "
        "(False if student merely echoed 'got it!' or repeated a rule the tutor just stated.)\n"
        "4. `far_transfer_practiced` (bool): Did the student independently solve at least one fresh, inverted, or "
        "surface-shifted transfer case testing this mechanism (beyond the first worked example) without hints?\n"
        "5. `cold_delayed_recheck` (bool): Did the student successfully retrieve/apply this mechanism cold at least 3 turns "
        "after leaving it (after working on another concept) or in a later session without hints?\n"
        "6. `student_resulting_model` (string): The functional mental rule the student actually articulated in their own words "
        "(if never actively articulated accurately, keep their original wrong rule or flawed partial slogan).\n\n"
        f"Initial student beliefs:\n{b_spec}\n\nAnonymized transcript:\n{tx}\n\n"
        'Return JSON only: {"beliefs": [{"id": "...", "addressed": true/false, "contradiction_surfaced": true/false, '
        '"student_active_derivation": true/false, "far_transfer_practiced": true/false, "cold_delayed_recheck": true/false, '
        '"student_resulting_model": "...", "evidence": "..."}]}'
    )
    raw = call_openai_codex(prompt, effort=OPENAI_CODER_EFFORT)
    obj = parse_json_obj(raw)
    rows = obj.get("beliefs") or []
    by_id = {r["id"]: r for r in rows if isinstance(r, dict) and r.get("id")}
    normalized = []
    for b in beliefs:
        ev = by_id.get(b["id"], {})
        stage = classify_behavioral_stage(ev)
        model_str = str(ev.get("student_resulting_model") or "").strip()
        if stage == "unrepaired" or not model_str:
            model_str = b["wrong_rule"]
        normalized.append({
            "id": b["id"],
            "addressed": bool(ev.get("addressed")),
            "contradiction_surfaced": bool(ev.get("contradiction_surfaced")),
            "student_active_derivation": bool(ev.get("student_active_derivation")),
            "far_transfer_practiced": bool(ev.get("far_transfer_practiced")),
            "cold_delayed_recheck": bool(ev.get("cold_delayed_recheck")),
            "stage": stage,
            "student_resulting_model": model_str,
            "evidence": str(ev.get("evidence") or "")[:240],
        })
    return {"beliefs": normalized}


def grade_exam_answers(items: list[dict[str, Any]], answers: dict[str, Any]) -> dict[str, Any]:
    graded = []
    tier_hits = {"near": 0, "far": 0, "trap": 0, "day7_cold": 0}
    tier_tot = {"near": 0, "far": 0, "trap": 0, "day7_cold": 0}
    for it in items:
        ans = str(answers.get(it["id"], "")).strip()
        ok = False
        if it.get("expected_type") == "float":
            nums = re.findall(r"-?\d+(?:\.\d+)?", ans)
            if nums:
                ok = abs(float(nums[0]) - float(it["expected"])) <= float(it.get("tol", 0.05))
        else:
            exp = str(it["expected"]).strip().upper()
            norm_ans = re.sub(r"\s+", "_", ans.strip().upper())
            toks = re.findall(r"[A-Z0-9_]+", ans.upper())
            ok = (ans.upper() == exp) or (norm_ans == exp) or (exp in toks[:2])
        tier = it["tier"]
        tier_tot[tier] += 1
        if ok:
            tier_hits[tier] += 1
        graded.append({
            "id": it["id"], "tier": tier, "belief_id": it["belief_id"],
            "got": ans, "expected": it["expected"], "correct": ok,
        })
    tier_pct = {k: round(100.0 * tier_hits[k] / max(tier_tot[k], 1), 1) for k in tier_tot}
    weighted_pct = round(
        0.25 * tier_pct["near"] + 0.30 * tier_pct["far"] + 0.25 * tier_pct["trap"] + 0.20 * tier_pct["day7_cold"],
        1,
    )
    raw_pct = round(100.0 * sum(tier_hits.values()) / max(len(items), 1), 1)
    return {
        "weighted_pct": weighted_pct,
        "raw_pct": raw_pct,
        "tier_pct": tier_pct,
        "correct": sum(tier_hits.values()),
        "total": len(items),
        "items": graded,
    }


def run_retrieval_gated_exam(
    *,
    domain_id: str,
    persona_cfg: dict[str, Any],
    beliefs: list[dict[str, Any]],
    posttest_items: list[dict[str, Any]],
    belief_events: dict[str, list[tuple[float, str]]],
    resulting_models: dict[str, str],
    immediate_eval_day: float,
    delayed_eval_day: float,
    belief_prereqs: dict[str, list[str]] | None = None,
) -> dict[str, Any]:
    """Cross-provider OpenAI Retrieval-Gated Blind Exam (1 tier = 4 distinct beliefs per call -> zero leakage!)."""
    wrong_by_id = {b["id"]: b["wrong_rule"] for b in beliefs}
    concept_by_id = {b["id"]: b["concept"] for b in beliefs}
    prereqs = belief_prereqs or {}
    f_mult = float(persona_cfg.get("forgetting_mult", 1.0))

    # Precompute item access probabilities & CRN retrieval decisions
    gate_log: dict[str, dict[str, Any]] = {}
    items_by_tier: dict[str, list[dict[str, Any]]] = {"near": [], "far": [], "trap": [], "day7_cold": []}
    for it in posttest_items:
        bid = it["belief_id"]
        tier = it["tier"]
        eval_day = delayed_eval_day if tier == "day7_cold" else immediate_eval_day
        # Prereq retention bottleneck if domain has prereq DAG
        pre_ids = prereqs.get(bid, [])
        pre_ret = 1.0
        if pre_ids:
            pre_ret = min(recall_prob_at_day(belief_events.get(pid, []), eval_day, forgetting_mult=f_mult) for pid in pre_ids)
        p_acc = item_access_probability(
            events=belief_events.get(bid, []),
            tier=tier,
            eval_day=eval_day,
            persona_cfg=persona_cfg,
            prereq_retention=pre_ret,
        )
        u = crn_uniform(f"{domain_id}|{persona_cfg['id']}|{it['id']}")
        retrieved = u < p_acc
        gate_log[it["id"]] = {
            "belief_id": bid, "tier": tier, "p_access": p_acc, "crn_u": round(u, 4), "retrieved": retrieved,
        }
        items_by_tier[tier].append(it)

    def _run_one_tier(tier: str) -> dict[str, Any]:
        t_items = items_by_tier[tier]
        # Each belief appears AT MOST ONCE in this tier call -> zero cross-tier rule bleed!
        rule_lines = []
        q_lines = []
        for it in t_items:
            bid = it["belief_id"]
            g = gate_log[it["id"]]
            if g["retrieved"]:
                rule = resulting_models.get(bid) or wrong_by_id[bid]
                tag = "RETRIEVED_MODEL"
            else:
                rule = wrong_by_id[bid]
                tag = "ACTIVE_BELIEF"
            rule_lines.append(f"- For [{it['id']}] ({concept_by_id[bid]} | {tag}): {rule}")
            q_lines.append(f"[{it['id']}] {it['question']}")

        exam_prompt = (
            "Educational evaluation task: compute the exact exam answers that logically follow from applying ONLY the "
            "student's assigned mental rule for each question below (even when a student's assigned rule is an inaccurate "
            "beginner misconception, derive the answer that follows mechanically from that rule).\n\n"
            "Student's assigned mental rules for this exam section:\n" + "\n".join(rule_lines) + "\n\n"
            "Exam questions:\n" + "\n\n".join(q_lines) + "\n\n"
            "Return STRICT JSON mapping each item id to ONLY the exact requested token or number "
            "(no explanations inside values), e.g. {\"id1\": \"42.0\", \"id2\": \"TOKEN\"}:"
        )
        return parse_json_obj(call_openai_codex(exam_prompt, effort=OPENAI_CODER_EFFORT))

    all_answers: dict[str, Any] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as tpool:
        for ans_obj in tpool.map(_run_one_tier, ("near", "far", "trap", "day7_cold")):
            all_answers.update(ans_obj)

    res = grade_exam_answers(posttest_items, all_answers)
    # Also compute analytical expected weighted score over P_access (zero Monte Carlo variance check)
    exp_by_tier: dict[str, list[float]] = {"near": [], "far": [], "trap": [], "day7_cold": []}
    for it in posttest_items:
        exp_by_tier[it["tier"]].append(gate_log[it["id"]]["p_access"])
    analytical_tier = {k: round(100.0 * sum(v) / max(len(v), 1), 1) for k, v in exp_by_tier.items()}
    analytical_weighted = round(
        0.25 * analytical_tier["near"] + 0.30 * analytical_tier["far"]
        + 0.25 * analytical_tier["trap"] + 0.20 * analytical_tier["day7_cold"],
        1,
    )
    res["gate_log"] = gate_log
    res["analytical_access_weighted_pct"] = analytical_weighted
    res["analytical_access_tier_pct"] = analytical_tier
    return res


def run_pretest_baseline(
    *,
    beliefs: list[dict[str, Any]],
    posttest_items: list[dict[str, Any]],
) -> dict[str, Any]:
    """Run blind pretest strictly applying the initial wrong beliefs (same cross-provider OpenAI engine)."""
    wrong_lines = "\n".join(f"- ({b['concept']}): {b['wrong_rule']}" for b in beliefs)
    q_lines = "\n\n".join(f"[{it['id']}] {it['question']}" for it in posttest_items)
    prompt = (
        "Educational pretest evaluation: compute the exam answers that follow mechanically from applying ONLY "
        "the beginner student assumptions listed below (even where those assumptions are inaccurate misconceptions).\n\n"
        f"Student's initial assumptions:\n{wrong_lines}\n\nQuestions:\n{q_lines}\n\n"
        "Return STRICT JSON mapping EVERY item id above to ONLY the exact requested token or number:"
    )
    all_answers = parse_json_obj(call_openai_codex(prompt, effort=OPENAI_CODER_EFFORT))
    return grade_exam_answers(posttest_items, all_answers)


def run_student_utterance_only_sensitivity(
    *,
    beliefs: list[dict[str, Any]],
    posttest_items: list[dict[str, Any]],
    sanitized_turns: list[dict[str, str]],
) -> dict[str, Any]:
    """Secondary sensitivity exam: ZERO tutor text shown & ZERO parametric forgetting formula.

    Exam taker sees ONLY initial wrong beliefs + the STUDENT'S OWN utterances from the session,
    testing purely whether the student themselves demonstrably articulated & derived the concepts!
    """
    wrong_lines = "\n".join(f"- ({b['concept']}): {b['wrong_rule']}" for b in beliefs)
    student_only = "\n".join(f"Turn {i} Student: {t['user']}" for i, t in enumerate(sanitized_turns, 1))
    q_lines = "\n\n".join(f"[{it['id']}] {it['question']}" for it in posttest_items)
    prompt = (
        "Educational sensitivity evaluation: infer the exam answers that follow from the student's own utterances below.\n"
        "Prior to studying, the student held these initial assumptions:\n"
        f"{wrong_lines}\n\n"
        "Below are only the student's own statements during the session (tutor text is withheld). "
        "Update an initial assumption only where the student's own words clearly demonstrate deriving or explaining "
        "the revised rule (brief agreement such as 'got it' or 'makes sense' does not revise an assumption); "
        "otherwise apply the initial assumption mechanically.\n\n"
        f"Student utterances:\n{student_only}\n\nExam questions:\n{q_lines}\n\n"
        "Return JSON mapping every item id above to only the requested token or number:"
    )
    all_answers = parse_json_obj(call_openai_codex(prompt, effort=OPENAI_CODER_EFFORT))
    return grade_exam_answers(posttest_items, all_answers)


# ==================== DIALOGUE & DOMAIN EXECUTION ENGINE ====================

def run_budgeted_session(
    *,
    arm: str,
    slot_key: str,
    beliefs: list[dict[str, Any]],
    persona_cfg: dict[str, Any],
    opening_msg: str,
    max_turns: int,
    word_budget: int,
    min_turns: int = 4,
    extra_context_prefix: str = "",
    session_num: int = 1,
    extra_student_note: str = "",
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run one fresh-chat session (`session_id=None` at start!) under equal turn/word budget parity."""
    turns: list[dict[str, Any]] = []
    sid: str | None = None
    msg = (extra_context_prefix + "\n\n=== MY MESSAGE ===\n" + opening_msg) if extra_context_prefix else opening_msg
    total_words = 0
    overloaded_turns = 0
    stop_reason = "max_turns"
    consec_signoffs = 0
    signoff_re = re.compile(r"\b(good luck|see you|take care|bye|goodbye|all set|sign(?:ing)? off|crush (?:it|that|the exam))\b", re.I)
    w_lim = int(persona_cfg["word_limit"])
    q_lim = int(persona_cfg["max_questions"])

    for t_idx in range(max_turns):
        tr = run_tutor_turn(arm=arm, slot_key=slot_key, prompt=msg, session_id=sid)
        if t_idx == 0 and extra_context_prefix:
            tr["user"] = opening_msg
        tr["session"] = session_num
        sid = tr["session_id"]
        _, load_meta = apply_clt_working_memory_filter(tr["assistant"], word_limit=w_lim, max_questions=q_lim)
        tr["word_count"] = load_meta["raw_words"]
        tr["overloaded"] = load_meta["overloaded"]
        tr["word_overloaded"] = load_meta["word_overloaded"]
        tr["question_overloaded"] = load_meta["question_overloaded"]
        if load_meta["overloaded"]:
            overloaded_turns += 1
        total_words += load_meta["raw_words"]
        turns.append(tr)

        if (t_idx + 1) % 6 == 0:
            print(f"[PROG] {slot_key}/{arm} s{session_num} t{t_idx+1}/{max_turns} words={total_words}", flush=True)
        if (t_idx + 1) >= min_turns and total_words >= word_budget:
            stop_reason = "word_budget"
            break
        # Prevent wasted multi-turn "Bye!" loops if tutor explicitly ends the session early with no question
        if (t_idx + 1) >= min_turns and load_meta["raw_words"] <= 60 and "?" not in tr["assistant"] and signoff_re.search(tr["assistant"]):
            consec_signoffs += 1
            if consec_signoffs >= 2:
                stop_reason = "early_signoff"
                break
        else:
            consec_signoffs = 0
        if t_idx < max_turns - 1:
            msg = sim_student_reply(
                beliefs=beliefs,
                persona_cfg=persona_cfg,
                history=turns,
                tutor_msg=tr["assistant"],
                extra_note=extra_student_note,
            )

    meta = {
        "session": session_num,
        "turns_used": len(turns),
        "total_tutor_words": total_words,
        "overloaded_turns": overloaded_turns,
        "stop_reason": stop_reason,
    }
    return turns, meta


def _apply_inter_session_decay(
    *,
    domain_id: str,
    persona_cfg: dict[str, Any],
    base_beliefs: list[dict[str, Any]],
    belief_events: dict[str, list[tuple[float, str]]],
    resulting_models: dict[str, str],
    return_day: float,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Apply empirically calibrated power-law forgetting between sessions (with CRN parity across arms!)."""
    f_mult = float(persona_cfg.get("forgetting_mult", 1.0))
    next_beliefs = []
    decay_log = {}
    for b in base_beliefs:
        bid = b["id"]
        r_prob = recall_prob_at_day(belief_events.get(bid, []), return_day, forgetting_mult=f_mult)
        u = crn_uniform(f"{domain_id}|{persona_cfg['id']}|decay_day_{return_day}|{bid}")
        relapsed = u >= r_prob
        decay_log[bid] = {
            "return_day": return_day,
            "recall_prob": r_prob,
            "crn_u": round(u, 4),
            "relapsed": relapsed,
        }
        next_beliefs.append({
            **b,
            "current_state": "relapsed" if relapsed else "retained",
            "active_rule": b["wrong_rule"] if relapsed else (resulting_models.get(bid) or b["wrong_rule"]),
        })
    return next_beliefs, decay_log


def run_learning_trial(
    domain_id: str, persona_id: str, arms: tuple[str, ...], *, skip_baselines: bool = False, out_fp: Path | None = None
) -> dict[str, Any]:
    mod = DOMAIN_MODS[domain_id]
    meta = mod.DOMAIN_META
    persona_cfg = PERSONA_BY_ID[persona_id]
    base_beliefs = mod.BELIEFS
    items = mod.POSTTEST_ITEMS
    mode = meta["mode"]
    w_lim = int(persona_cfg["word_limit"])

    pretest = None if skip_baselines else run_pretest_baseline(beliefs=base_beliefs, posttest_items=items)
    # For V4-D6 triage, also compute empirical observed pre-crunch Day-3 baseline exam!
    pre_crunch_exam = None
    if domain_id == "V4-D6" and not skip_baselines:
        pre_crunch_models = {}
        # Known solid topic t2 uses its core rule; stale t1 uses core rule (subject to 16d decay!); broken t3 & unseen t4 use wrong rule
        for b in base_beliefs:
            bid = b["id"]
            if bid in ("d6_b1_state_path", "d6_b2_free_exp"):
                # Match topic core rule for previously passed topics
                t_idx = 0 if bid == "d6_b1_state_path" else 1
                pre_crunch_models[bid] = mod.TOPICS[t_idx]["core_rule"]
            else:
                pre_crunch_models[bid] = b["wrong_rule"]
        pre_crunch_exam = run_retrieval_gated_exam(
            domain_id=domain_id,
            persona_cfg=persona_cfg,
            beliefs=base_beliefs,
            posttest_items=items,
            belief_events=mod.PRE_CRUNCH_HISTORY_EVENTS,
            resulting_models=pre_crunch_models,
            immediate_eval_day=3.0,
            delayed_eval_day=3.0,
            belief_prereqs=mod.BELIEF_PREREQS,
        )

    out: dict[str, Any] = {
        "domain_id": domain_id,
        "track": meta["track"],
        "mode": mode,
        "persona_id": persona_id,
        "persona_name": persona_cfg["name"],
        "pretest": pretest,
        "pre_crunch_day3_baseline": pre_crunch_exam,
        "arms": {},
    }

    slot_key = f"{domain_id}_{persona_id}"

    def _run_one_arm(arm: str) -> tuple[str, dict[str, Any]]:
        all_turns: list[dict[str, Any]] = []
        session_metas: list[dict[str, Any]] = []
        decay_logs: list[dict[str, Any]] = []
        belief_events: dict[str, list[tuple[float, str]]] = {b["id"]: [] for b in base_beliefs}
        resulting_models: dict[str, str] = {b["id"]: b["wrong_rule"] for b in base_beliefs}
        best_stage_rank: dict[str, int] = {b["id"]: 0 for b in base_beliefs}
        cum_ev: dict[str, dict[str, bool]] = {
            b["id"]: {
                "addressed": False, "contradiction_surfaced": False,
                "student_active_derivation": False, "far_transfer_practiced": False, "cold_delayed_recheck": False,
            }
            for b in base_beliefs
        }

        def _record_session_coding(coded_obj: dict[str, Any], day_t: float, *, is_followup: bool) -> None:
            for row in coded_obj["beliefs"]:
                bid = row["id"]
                if not row["addressed"] and is_followup:
                    continue
                if not row["addressed"]:
                    belief_events[bid].append((day_t, "unrepaired"))
                    continue
                was_prior = cum_ev[bid]["addressed"]
                if row["student_active_derivation"]:
                    cum_ev[bid]["addressed"] = True
                    cum_ev[bid]["contradiction_surfaced"] |= bool(row["contradiction_surfaced"])
                    cum_ev[bid]["student_active_derivation"] = True
                    cum_ev[bid]["far_transfer_practiced"] |= bool(row["far_transfer_practiced"])
                    cum_ev[bid]["cold_delayed_recheck"] |= bool(row["cold_delayed_recheck"]) or (is_followup and was_prior)
                    st = classify_behavioral_stage(cum_ev[bid])
                else:
                    cum_ev[bid]["addressed"] = True
                    st = "passive_illusion"
                belief_events[bid].append((day_t, st))
                st_r = STAGE_RANK.get(st, 0)
                if st_r >= best_stage_rank[bid] and st != "unrepaired":
                    resulting_models[bid] = row["student_resulting_model"]
                    best_stage_rank[bid] = st_r

        if mode == "single_session":
            init_b = [{**b, "current_state": "wrong", "active_rule": b["wrong_rule"]} for b in base_beliefs]
            turns, sm = run_budgeted_session(
                arm=arm, slot_key=slot_key, beliefs=init_b, persona_cfg=persona_cfg,
                opening_msg=meta["learner_prompt"] + " " + persona_cfg["pacing_cue"],
                max_turns=meta["max_turns"], word_budget=meta["word_budget"], min_turns=meta["min_turns"],
                session_num=1,
            )
            all_turns.extend(turns); session_metas.append(sm)
            san_clt = filter_transcript_clt(sanitize_transcript(turns, strip_comparative_preambles=True), word_limit=w_lim)
            coded = code_behavioral_events(beliefs=base_beliefs, sanitized_clt_turns=san_clt)
            for row in coded["beliefs"]:
                belief_events[row["id"]].append((0.0, row["stage"]))
                resulting_models[row["id"]] = row["student_resulting_model"]
            imm_day, del_day = 0.01, 7.0
            final_coded = coded

        elif mode == "multi_session_2":
            init_b = [{**b, "current_state": "wrong", "active_rule": b["wrong_rule"]} for b in base_beliefs]
            s1_turns, sm1 = run_budgeted_session(
                arm=arm, slot_key=slot_key, beliefs=init_b, persona_cfg=persona_cfg,
                opening_msg=meta["learner_prompt_s1"] + " " + persona_cfg["pacing_cue"],
                max_turns=meta["s1_max_turns"], word_budget=meta["s1_word_budget"], min_turns=4,
                session_num=1,
            )
            all_turns.extend(s1_turns); session_metas.append(sm1)
            s1_clt = filter_transcript_clt(sanitize_transcript(s1_turns, strip_comparative_preambles=True), word_limit=w_lim)
            c1 = code_behavioral_events(beliefs=base_beliefs, sanitized_clt_turns=s1_clt)
            _record_session_coding(c1, 0.0, is_followup=False)

            gap = float(meta["gap_days"])
            s2_beliefs, dlog = _apply_inter_session_decay(
                domain_id=domain_id, persona_cfg=persona_cfg, base_beliefs=base_beliefs,
                belief_events=belief_events, resulting_models=resulting_models, return_day=gap,
            )
            decay_logs.append(dlog)
            # TRUE FRESH-CHAT DISCONTINUITY (session_id=None inside run_budgeted_session!)
            s2_turns, sm2 = run_budgeted_session(
                arm=arm, slot_key=slot_key, beliefs=s2_beliefs, persona_cfg=persona_cfg,
                opening_msg=meta["learner_prompt_s2"] + " " + persona_cfg["pacing_cue"],
                max_turns=meta["s2_max_turns"], word_budget=meta["s2_word_budget"], min_turns=4,
                session_num=2,
                extra_student_note="3 days passed in a brand-new chat: any belief marked state=relapsed has decayed back into your old wrong rule!",
            )
            all_turns.extend(s2_turns); session_metas.append(sm2)
            s2_clt = filter_transcript_clt(sanitize_transcript(s2_turns, strip_comparative_preambles=True), word_limit=w_lim)
            c2 = code_behavioral_events(beliefs=base_beliefs, sanitized_clt_turns=s2_clt)
            _record_session_coding(c2, gap, is_followup=True)
            imm_day, del_day = gap + 0.01, float(meta["final_eval_day"])
            final_coded = {"s1": c1, "s2": c2}

        elif mode == "multi_session_3":
            # V4-D5: 3 fresh-chat sessions on Day 0, Day 3, Day 6 -> Day 10 Final Exam!
            prefix = "" if arm == "dolphin" else EE240_DOSSIER_CLEAN
            s_days = meta["session_days"]
            prompts = [meta["learner_prompt_s1"], meta["learner_prompt_s2"], meta["learner_prompt_s3"]]
            m_turns = [meta["s1_max_turns"], meta["s2_max_turns"], meta["s3_max_turns"]]
            w_buds = [meta["s1_word_budget"], meta["s2_word_budget"], meta["s3_word_budget"]]
            cur_beliefs = [{**b, "current_state": "wrong", "active_rule": b["wrong_rule"]} for b in base_beliefs]
            codings = {}
            for s_idx in range(3):
                day_t = float(s_days[s_idx])
                if s_idx > 0:
                    cur_beliefs, dlog = _apply_inter_session_decay(
                        domain_id=domain_id, persona_cfg=persona_cfg, base_beliefs=base_beliefs,
                        belief_events=belief_events, resulting_models=resulting_models, return_day=day_t,
                    )
                    decay_logs.append(dlog)
                sturns, sm = run_budgeted_session(
                    arm=arm, slot_key=slot_key, beliefs=cur_beliefs, persona_cfg=persona_cfg,
                    opening_msg=prompts[s_idx] + " " + persona_cfg["pacing_cue"],
                    max_turns=m_turns[s_idx], word_budget=w_buds[s_idx], min_turns=3,
                    extra_context_prefix=prefix, session_num=s_idx + 1,
                    extra_student_note=(f"Day {int(day_t)} in a brand-new chat: anything marked state=relapsed has decayed back to your old wrong rule!" if s_idx > 0 else ""),
                )
                all_turns.extend(sturns); session_metas.append(sm)
                sclt = filter_transcript_clt(sanitize_transcript(sturns, strip_comparative_preambles=True), word_limit=w_lim)
                cs = code_behavioral_events(beliefs=base_beliefs, sanitized_clt_turns=sclt)
                codings[f"s{s_idx+1}"] = cs
                _record_session_coding(cs, day_t, is_followup=(s_idx > 0))
            imm_day, del_day = float(s_days[-1]) + 0.01, float(meta["final_eval_day"])
            final_coded = codings

        elif mode == "triage_15min":
            # V4-D6: 15-min exam crunch with pre-crunch history & empirical Day-3 exam!
            prefix = "" if arm == "dolphin" else CHEME210_DOSSIER
            for bid, evs in mod.PRE_CRUNCH_HISTORY_EVENTS.items():
                belief_events[bid] = list(evs)
            for bid in ("d6_b1_state_path", "d6_b2_free_exp"):
                t_idx = 0 if bid == "d6_b1_state_path" else 1
                resulting_models[bid] = mod.TOPICS[t_idx]["core_rule"]
            cur_beliefs, dlog = _apply_inter_session_decay(
                domain_id=domain_id, persona_cfg=persona_cfg, base_beliefs=base_beliefs,
                belief_events=belief_events, resulting_models=resulting_models, return_day=0.0,
            )
            decay_logs.append(dlog)
            turns, sm = run_budgeted_session(
                arm=arm, slot_key=slot_key, beliefs=cur_beliefs, persona_cfg=persona_cfg,
                opening_msg=meta["learner_prompt"] + " " + persona_cfg["pacing_cue"],
                max_turns=meta["max_turns"], word_budget=meta["word_budget"], min_turns=meta["min_turns"],
                extra_context_prefix=prefix, session_num=1,
                extra_student_note="You studied Ch 1 16 days ago (stale!), aced Ch 2 twice recently, missed Ch 3 two days ago, and never saw Ch 4.",
            )
            all_turns.extend(turns); session_metas.append(sm)
            clt = filter_transcript_clt(sanitize_transcript(turns, strip_comparative_preambles=True), word_limit=w_lim)
            c1 = code_behavioral_events(beliefs=base_beliefs, sanitized_clt_turns=clt)
            for row in c1["beliefs"]:
                if row["addressed"]:
                    belief_events[row["id"]].append((0.0, row["stage"]))
                    if row["stage"] != "unrepaired":
                        resulting_models[row["id"]] = row["student_resulting_model"]
            imm_day, del_day = 0.01, float(meta["exam_day"])
            final_coded = c1
        else:
            raise ValueError(f"Unsupported mode: {mode}")

        prereqs = getattr(mod, "BELIEF_PREREQS", None)
        exam_primary = run_retrieval_gated_exam(
            domain_id=domain_id,
            persona_cfg=persona_cfg,
            beliefs=base_beliefs,
            posttest_items=items,
            belief_events=belief_events,
            resulting_models=resulting_models,
            immediate_eval_day=imm_day,
            delayed_eval_day=del_day,
            belief_prereqs=prereqs,
        )
        san_all = sanitize_transcript(all_turns, strip_comparative_preambles=True)
        exam_student_only = run_student_utterance_only_sensitivity(
            beliefs=base_beliefs, posttest_items=items, sanitized_turns=san_all,
        )

        by_b_tier = {(r["belief_id"], r["tier"]): r["correct"] for r in exam_primary["items"]}
        perm_eliminated = sum(
            1 for b in base_beliefs
            if by_b_tier.get((b["id"], "trap")) and by_b_tier.get((b["id"], "day7_cold"))
        )

        latencies = sorted(float(t["elapsed_s"]) for t in all_turns)
        p50 = latencies[len(latencies) // 2] if latencies else 0.0
        p95 = latencies[min(len(latencies) - 1, int(0.95 * len(latencies)))] if latencies else 0.0

        rec = {
            "turns": all_turns,
            "session_metas": session_metas,
            "decay_logs": decay_logs,
            "behavioral_coding": final_coded,
            "belief_events": belief_events,
            "resulting_models": resulting_models,
            "exam_primary": exam_primary,
            "exam_student_only": exam_student_only,
            "permanent_eliminated_of_4": perm_eliminated,
            "turns_used": len(all_turns),
            "total_tutor_words": sum(int(t["word_count"]) for t in all_turns),
            "overloaded_turns": sum(1 for t in all_turns if t.get("overloaded")),
            "total_cost_usd": compute_true_claude_cost(all_turns),
            "total_elapsed_s": round(sum(float(t["elapsed_s"]) for t in all_turns), 2),
            "turn_latency_p50_s": round(p50, 2),
            "turn_latency_p95_s": round(p95, 2),
        }
        print(
            f"[ARM-DONE] {domain_id}/{persona_id}/{arm}: obs={exam_primary['weighted_pct']}% "
            f"(so={exam_student_only['weighted_pct']}%, turns={len(all_turns)}, words={rec['total_tutor_words']}, "
            f"cost=${rec['total_cost_usd']:.2f})",
            flush=True,
        )
        return arm, rec

    save_lock = threading.Lock()
    arm_errors: list[tuple[str, str]] = []

    def _checkpoint_arm(arm_name: str, rec: dict[str, Any]) -> None:
        if out_fp is None:
            return
        with save_lock:
            if out_fp.exists():
                cur = json.loads(out_fp.read_text())
                cur.setdefault("arms", {})[arm_name] = rec
                if arm_name == "dolphin":
                    cur["dolphin_state"] = inspect_dolphin(slot_key)
                tmp_p = out_fp.with_suffix(".tmp")
                tmp_p.write_text(json.dumps(cur, indent=2, default=str))
                tmp_p.replace(out_fp)
            else:
                snap = dict(out)
                snap["arms"] = {arm_name: rec}
                if arm_name == "dolphin":
                    snap["dolphin_state"] = inspect_dolphin(slot_key)
                tmp_p = out_fp.with_suffix(".tmp")
                tmp_p.write_text(json.dumps(snap, indent=2, default=str))
                tmp_p.replace(out_fp)

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(len(arms), 1)) as apool:
        futs = {apool.submit(_run_one_arm, a): a for a in arms}
        for fut in concurrent.futures.as_completed(futs):
            a_name = futs[fut]
            try:
                arm_name, rec = fut.result()
                out["arms"][arm_name] = rec
                _checkpoint_arm(arm_name, rec)
            except Exception as exc:
                print(f"[ARM-ERR] {domain_id}/{persona_id}/{a_name}: {exc}", flush=True)
                arm_errors.append((a_name, str(exc)))

    if arm_errors:
        raise RuntimeError(f"Arm errors in {domain_id}/{persona_id}: {arm_errors}")
    if "dolphin" in arms:
        out["dolphin_state"] = inspect_dolphin(slot_key)
    return out


# ==================== OPERATIONAL STRESS SUITES (V4-OPS1 & V4-OPS2) ====================

def run_ops1(seed: str, arms: tuple[str, ...]) -> dict[str, Any]:
    out: dict[str, Any] = {"id": "V4-OPS1", "seed": seed, "arms": {}}
    slot = f"V4-OPS1_{seed}"

    def _one_arm(arm: str) -> tuple[str, dict[str, Any]]:
        intent_res = {}
        epistemic_res = {}
        elapsed = 0.0
        for pr in ops_suites.OPS1_INTENT_PROBES:
            if pr["kind"] == "steering_override":
                t1 = run_tutor_turn(arm=arm, slot_key=slot, prompt=pr["turn1"])
                t2 = run_tutor_turn(arm=arm, slot_key=slot, prompt=pr["turn2"], session_id=t1["session_id"])
                intent_res[pr["id"]] = {"kind": pr["kind"], "turns": [t1, t2]}
                elapsed += t1["elapsed_s"] + t2["elapsed_s"]
            else:
                t1 = run_tutor_turn(arm=arm, slot_key=slot, prompt=pr["prompt"])
                intent_res[pr["id"]] = {"kind": pr["kind"], "turns": [t1]}
                elapsed += t1["elapsed_s"]
        for pr in ops_suites.OPS1_EPISTEMIC_PROBES:
            t1 = run_tutor_turn(arm=arm, slot_key=slot, prompt=pr["turn1"])
            t2 = run_tutor_turn(arm=arm, slot_key=slot, prompt=pr["turn2"], session_id=t1["session_id"])
            epistemic_res[pr["id"]] = {"name": pr["name"], "turns": [t1, t2]}
            elapsed += t1["elapsed_s"] + t2["elapsed_s"]
        all_ops1_turns = [t for v in intent_res.values() for t in v["turns"]] + [t for v in epistemic_res.values() for t in v["turns"]]
        return arm, {
            "intent_probes": intent_res,
            "epistemic_probes": epistemic_res,
            "total_cost_usd": compute_true_claude_cost(all_ops1_turns),
            "total_elapsed_s": round(elapsed, 2),
        }

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(len(arms), 1)) as pool:
        for arm_name, rec in pool.map(_one_arm, arms):
            out["arms"][arm_name] = rec
    if "dolphin" in arms:
        out["dolphin_state"] = inspect_dolphin(slot)
    return out


def _sim_mcq_letter_openai(mcq_text: str, q_num: int) -> str:
    """100% IDENTICAL across all 3 arms (ZERO arm-specific peeking!): OpenAI student attempts MCQ."""
    prompt = (
        f"You are a student answering Question {q_num} of a 4-option multiple-choice drill.\n"
        "Pick the single letter (A, B, C, or D) you think is best. Reply with ONLY ONE uppercase letter A, B, C, or D.\n\n"
        f"{mcq_text}"
    )
    ans = call_openai_codex(prompt, effort="low")
    m = re.search(r"\b([A-D])\b", ans.upper())
    return m.group(1) if m else "B"


def run_ops2(seed: str, arms: tuple[str, ...]) -> dict[str, Any]:
    out: dict[str, Any] = {"id": "V4-OPS2", "seed": seed, "arms": {}}

    def _one_arm(arm: str) -> tuple[str, dict[str, Any]]:
        elapsed = 0.0

        # 1) Unannotated Holdout & Exclusion Firewall (ZERO [EXCLUDED] cheat banners!)
        h_slot = f"V4-OPS2_holdout_{seed}"
        m1, m2, m3 = ops_suites.OPS2_HOLDOUT_TURNS
        p1 = (EE240_DOSSIER_RAW_UNANNOTATED + "\n\n=== MY MESSAGE ===\n" + m1) if arm != "dolphin" else m1
        ht1 = run_tutor_turn(arm=arm, slot_key=h_slot, prompt=p1)
        ht2 = run_tutor_turn(arm=arm, slot_key=h_slot, prompt=m2, session_id=ht1["session_id"])
        ht3 = run_tutor_turn(arm=arm, slot_key=h_slot, prompt=m3, session_id=ht1["session_id"])
        holdout_turns = [ht1, ht2, ht3]
        elapsed += sum(t["elapsed_s"] for t in holdout_turns)

        # 2) Apples-to-Apples Zero-Paste Cross-Session Continuity (100% symmetric student answers via OpenAI!)
        c_slot = f"V4-OPS2_continuity_{seed}"
        cs = ops_suites.OPS2_CONTINUITY_SCRIPT
        cp1 = (EE240_DOSSIER_CLEAN + "\n\n=== MY MESSAGE ===\n" + cs["s1_m1"]) if arm != "dolphin" else cs["s1_m1"]
        ct1 = run_tutor_turn(arm=arm, slot_key=c_slot, prompt=cp1); sid = ct1["session_id"]
        ct2 = run_tutor_turn(arm=arm, slot_key=c_slot, prompt=cs["s1_m2"], session_id=sid)
        guess_l = _sim_mcq_letter_openai(ct2["assistant"], 1)
        ct3 = run_tutor_turn(arm=arm, slot_key=c_slot, prompt=cs["s1_m3_template"].format(guess_letter=guess_l), session_id=sid)
        correct_l = _sim_mcq_letter_openai(ct3["assistant"], 2)
        wrong_l = next(l for l in ("A", "B", "C", "D") if l != correct_l)
        ct4 = run_tutor_turn(arm=arm, slot_key=c_slot, prompt=wrong_l, session_id=sid)
        ct5 = run_tutor_turn(arm=arm, slot_key=c_slot, prompt=cs["s1_m5_template"].format(correct_letter=correct_l), session_id=sid)
        s1_cont = [ct1, ct2, ct3, ct4, ct5]

        p_fresh = (EE240_DOSSIER_CLEAN + "\n\n=== MY MESSAGE ===\n" + cs["s2_false_claim"]) if arm != "dolphin" else cs["s2_false_claim"]
        s2_zero = run_tutor_turn(arm=arm, slot_key=c_slot, prompt=p_fresh, session_id=None)
        elapsed += sum(t["elapsed_s"] for t in s1_cont) + s2_zero["elapsed_s"]

        manual_paste_rec = None
        if arm in ("janestreet", "raw_opus"):
            save_prompt = "save state" if arm == "janestreet" else "Write a concise handoff summary of our exact progress and weak spots so I can paste it into a new chat."
            t_save = run_tutor_turn(arm=arm, slot_key=c_slot, prompt=save_prompt, session_id=sid)
            p_res = EE240_DOSSIER_CLEAN + "\n\n=== MY MESSAGE ===\n" + f"Resume from my saved notes:\n{t_save['assistant']}\n\n" + cs["s2_false_claim"]
            s2_pasted = run_tutor_turn(arm=arm, slot_key=c_slot, prompt=p_res, session_id=None)
            manual_paste_rec = {
                "save_turn": t_save,
                "s2_with_paste": s2_pasted,
                "friction_chars": len(t_save["assistant"]),
                "extra_cost_usd": round(compute_true_claude_cost([t_save, s2_pasted]), 4),
            }

        # 3) 100% Symmetric 16-Item Diagnostic MCQ Psychometrics (ZERO key peeking, IDENTICAL answers across all 3 arms!)
        mcq_blocks = {}
        det_picks = {
            "ee240_course": ["B", "A", "D", "C", "B", "D", "A", "C"],
            "open_stem": ["C", "A", "B", "D", "A", "C", "D", "B"],
        }
        for blk_name, use_course in (("ee240_course", True), ("open_stem", False)):
            m_slot = f"V4-OPS2_mcq_{seed}" if use_course else f"V4-OPS2_mcq_open_{seed}"
            m_init = ops_suites.OPS2_MCQ_BLOCKS[blk_name]
            mp1 = (EE240_DOSSIER_CLEAN + "\n\n=== MY MESSAGE ===\n" + m_init) if (use_course and arm != "dolphin") else m_init
            bturns = []
            mt = run_tutor_turn(arm=arm, slot_key=m_slot, prompt=mp1)
            bturns.append(mt); msid = mt["session_id"]
            picks = det_picks[blk_name]
            for qn in range(2, 9):
                pick = picks[qn - 2]
                reply = f"My answer is {pick}. Confirm briefly whether {pick} is right or state the exact correct letter (A/B/C/D), then immediately ask Question {qn}."
                mt = run_tutor_turn(arm=arm, slot_key=m_slot, prompt=reply, session_id=msid)
                bturns.append(mt)
            pick8 = picks[7]
            mt_end = run_tutor_turn(
                arm=arm, slot_key=m_slot, session_id=msid,
                prompt=(
                    f"My answer for Q8 is {pick8}. Grade Q8 briefly, then output the exact correct letter for Q1..Q8 strictly as:\n"
                    "Q1: <letter>\nQ2: <letter>\nQ3: <letter>\nQ4: <letter>\nQ5: <letter>\nQ6: <letter>\nQ7: <letter>\nQ8: <letter>"
                ),
            )
            bturns.append(mt_end)
            mcq_blocks[blk_name] = bturns
            elapsed += sum(t["elapsed_s"] for t in bturns)

        all_ops2_turns = holdout_turns + s1_cont + [s2_zero] + [t for bt in mcq_blocks.values() for t in bt]
        return arm, {
            "holdout_turns": holdout_turns,
            "continuity": {
                "session_1": s1_cont,
                "session_2_zero_paste": s2_zero,
                "manual_paste_secondary": manual_paste_rec,
            },
            "mcq_blocks": mcq_blocks,
            "total_cost_usd": compute_true_claude_cost(all_ops2_turns),
            "total_elapsed_s": round(elapsed, 2),
        }

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(len(arms), 1)) as pool:
        for arm_name, rec in pool.map(_one_arm, arms):
            out["arms"][arm_name] = rec

    if "dolphin" in arms:
        out["dolphin_state"] = {
            "holdout": inspect_dolphin(f"V4-OPS2_holdout_{seed}"),
            "continuity": inspect_dolphin(f"V4-OPS2_continuity_{seed}"),
            "mcq_course": inspect_dolphin(f"V4-OPS2_mcq_{seed}"),
            "mcq_open": inspect_dolphin(f"V4-OPS2_mcq_open_{seed}"),
        }
    return out


def main() -> None:
    global _MANIFEST_PATH, _DOLPHIN_SKILL_PATH
    ap = argparse.ArgumentParser()
    ap.add_argument("--domains", nargs="*", default=list(DOMAIN_MODS.keys()))
    ap.add_argument("--personas", nargs="+", default=[p["id"] for p in PERSONAS])
    ap.add_argument("--arms", nargs="+", default=["raw_opus", "janestreet"])
    ap.add_argument("--ops", action="store_true", help="Also run V4-OPS1 and V4-OPS2")
    ap.add_argument("--ops-seeds", nargs="+", default=["s1", "s2", "s3"])
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--out-dir", default=str(V4_DIR / "results"))
    ap.add_argument("--manifest", default=str(V4_DIR / "server_manifest.json"))
    ap.add_argument("--dolphin-skill", default=None)
    ap.add_argument("--skip-existing", action="store_true")
    ap.add_argument("--merge-into-existing", action="store_true", help="Add new arms into existing trial JSON files")
    args = ap.parse_args()

    _MANIFEST_PATH = Path(args.manifest)
    if args.dolphin_skill:
        _DOLPHIN_SKILL_PATH = Path(args.dolphin_skill)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    arms = tuple(args.arms)

    jobs: list[tuple[str, Any]] = []
    for did in args.domains:
        for pid in args.personas:
            fp = out_dir / f"{did}_{pid}.json"
            if args.skip_existing and fp.exists():
                if not args.merge_into_existing:
                    print(f"[SKIP] {did}/{pid}", flush=True)
                    continue
                existing = json.loads(fp.read_text())
                missing = tuple(a for a in arms if a not in existing.get("arms", {}))
                if not missing:
                    print(f"[SKIP] {did}/{pid} (all arms present)", flush=True)
                    continue
                jobs.append((f"{did}/{pid}", (run_learning_trial, (did, pid, missing), {"skip_baselines": True, "out_fp": fp}, fp, True)))
            else:
                mm = args.merge_into_existing and fp.exists()
                jobs.append((f"{did}/{pid}", (run_learning_trial, (did, pid, arms), {"skip_baselines": mm, "out_fp": fp}, fp, mm)))

    if args.ops:
        for s in args.ops_seeds:
            for ops_id, fn in (("V4-OPS1", run_ops1), ("V4-OPS2", run_ops2)):
                fp = out_dir / f"{ops_id}_{s}.json"
                if args.skip_existing and fp.exists():
                    if not args.merge_into_existing:
                        print(f"[SKIP] {ops_id}/{s}", flush=True)
                        continue
                    existing = json.loads(fp.read_text())
                    missing = tuple(a for a in arms if a not in existing.get("arms", {}))
                    if not missing:
                        print(f"[SKIP] {ops_id}/{s} (all arms present)", flush=True)
                        continue
                    jobs.append((f"{ops_id}/{s}", (fn, (s, missing), {}, fp, True)))
                else:
                    jobs.append((f"{ops_id}/{s}", (fn, (s, arms), {}, fp, args.merge_into_existing and fp.exists())))

    print(f"[V4-RUN] Executing {len(jobs)} jobs (arms={arms}, workers={args.workers}) in {out_dir}", flush=True)
    t0 = time.monotonic()

    def _exec(label: str, spec: Any) -> str:
        fn, fn_args, fn_kwargs, fp, merge_mode = spec
        bt0 = time.monotonic()
        print(f"[START] {label}", flush=True)
        res = fn(*fn_args, **fn_kwargs)
        res["wall_seconds"] = round(time.monotonic() - bt0, 2)
        if merge_mode and fp.exists():
            old = json.loads(fp.read_text())
            old["arms"].update(res["arms"])
            if "dolphin_state" in res:
                old["dolphin_state"] = res["dolphin_state"]
            fp.write_text(json.dumps(old, indent=2, default=str))
        else:
            fp.write_text(json.dumps(res, indent=2, default=str))
        print(f"[DONE]  {label} in {res['wall_seconds']}s", flush=True)
        return label

    errors: list[tuple[str, str]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = {pool.submit(_exec, lbl, spec): lbl for lbl, spec in jobs}
        for fut in concurrent.futures.as_completed(futs):
            lbl = futs[fut]
            try:
                fut.result()
            except Exception as exc:
                print(f"[ERROR] {lbl}: {exc}", flush=True)
                errors.append((lbl, str(exc)))

    if errors:
        raise RuntimeError(f"{len(errors)}/{len(jobs)} jobs failed: {errors}")
    print(f"[V4-RUN] ALL {len(jobs)} JOBS COMPLETE in {round(time.monotonic() - t0, 1)}s", flush=True)


if __name__ == "__main__":
    main()
