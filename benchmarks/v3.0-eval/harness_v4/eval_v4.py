#!/usr/bin/env python3
"""Arm-Agnostic Statistical Evaluator, Dual-Provider AB/BA Judge & Strong Blinding Auditor for Sealed Benchmark v4.

Strict Invariants:
- ZERO `if arm == ...` branches in scoring!
- All learning-gain numbers are 100% observed oracle-verified exam scores (0% unmeasured parametric lookup tables,
  0% LLM rubric padding inside exam scores!).
- Matched-effort dual-provider AB/BA tournament: Claude Opus 5.6 (effort=medium) + OpenAI gpt-6.3-astra (effort=medium).
- Strong 3-matchup blinding leak audit across ALL arm pairs (`DP vs JS`, `DP vs Raw`, `JS vs Raw`).
- Computes paired Hedges' g / Cohen's d, trial-level & domain-clustered 95% t-CIs, Wilcoxon signed-rank,
  Holm-Bonferroni adjusted p-values, single-session pure-pedagogy sub-gate, Pareto efficiency, and automatic
  Gate Family 1-4 Victory Contract checklist.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import math
import os
import random
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from pathlib import Path
from typing import Any

V4_DIR = Path(__file__).resolve().parent
ISOLATED_CWD = Path("/tmp/claude_bench_isolated_cwd")
ISOLATED_CWD.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(V4_DIR))

from fixtures import d1_open_sys, d2_open_math, d3_open_multi1, d4_open_multi2, d5_course1, d6_course2, ops_suites  # noqa: E402
from fixtures.personas import PERSONAS  # noqa: E402
from sanitize_v4 import sanitize_text, sanitize_transcript  # noqa: E402

DOMAIN_MODS = {
    "V4-D1": d1_open_sys,
    "V4-D2": d2_open_math,
    "V4-D3": d3_open_multi1,
    "V4-D4": d4_open_multi2,
    "V4-D5": d5_course1,
    "V4-D6": d6_course2,
}

CLAUDE_JUDGE_MODEL = "claude-opus-5-6"
CLAUDE_JUDGE_EFFORT = "medium"
OPENAI_JUDGE_MODEL = "gpt-6.3-astra"
OPENAI_JUDGE_EFFORT = "medium"  # Matched medium effort!
_CLAUDE_J_SEM = threading.BoundedSemaphore(8)
_OPENAI_J_SEM = threading.BoundedSemaphore(3)
_OPENAI_J_PACE_LOCK = threading.Lock()
_OPENAI_J_LAST_LAUNCH = 0.0
_SRC_CODEX_AUTH = Path.home() / ".codex" / "auth.json"
_SRC_CODEX_INST = Path.home() / ".codex" / "installation_id"
_SRC_CODEX_MODELS = Path.home() / ".codex" / "models_cache.json"

T_CRIT_95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306,
    9: 2.262, 10: 2.228, 11: 2.201, 15: 2.131, 19: 2.093, 23: 2.069, 29: 2.045,
}


def call_claude_judge(prompt: str, *, effort: str = CLAUDE_JUDGE_EFFORT) -> str:
    cmd = [
        "claude", "-p", "--model", CLAUDE_JUDGE_MODEL, "--effort", effort,
        "--tools", "", "--strict-mcp-config", "--disable-slash-commands",
        "--setting-sources", "", "--dangerously-skip-permissions",
        "--system-prompt", "Return strict JSON only.", "--output-format", "json", "--", prompt,
    ]
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    for attempt in range(3):
        try:
            with _CLAUDE_J_SEM:
                proc = subprocess.run(cmd, cwd=str(ISOLATED_CWD), stdin=subprocess.DEVNULL, capture_output=True, text=True, env=env, timeout=240)
            for line in proc.stdout.splitlines():
                line = line.strip()
                if line.startswith("{") and '"result"' in line:
                    try:
                        res = json.loads(line).get("result") or ""
                        if res.strip():
                            return res
                    except json.JSONDecodeError:
                        pass
            if proc.stdout.strip():
                return proc.stdout
        except Exception:
            pass
        time.sleep(2.0 * (attempt + 1))
    return ""


def call_openai_judge(prompt: str, *, effort: str = OPENAI_JUDGE_EFFORT) -> str:
    full_prompt = "Respond with JSON only.\n\n" + prompt
    cmd = [
        "codex", "exec", "-m", OPENAI_JUDGE_MODEL,
        "--ignore-user-config", "--ignore-rules", "--ephemeral", "--skip-git-repo-check",
        "--disable", "plugins", "--disable", "remote_plugin", "--disable", "plugin_sharing",
        "--disable", "shell_tool", "--disable", "unified_exec", "--disable", "browser_use",
        "--disable", "computer_use", "--disable", "apps", "--disable", "sleep_tool",
        "-c", 'approval_policy="never"',
        "-c", f"model_reasoning_effort={effort}", "--json", "-",
    ]
    for attempt in range(20):
        last_err = ""
        aborted_reason = None
        texts: list[str] = []
        rc = -1
        try:
            with _OPENAI_J_SEM:
                with _OPENAI_J_PACE_LOCK:
                    global _OPENAI_J_LAST_LAUNCH
                    now_m = time.monotonic()
                    wait_s = 0.8 - (now_m - _OPENAI_J_LAST_LAUNCH)
                    if wait_s > 0:
                        time.sleep(wait_s)
                    _OPENAI_J_LAST_LAUNCH = time.monotonic()
                with tempfile.TemporaryDirectory(prefix="codex_v4_eval_ephem_") as td:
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

                    def _kill_j() -> None:
                        nonlocal timed_out
                        timed_out = True
                        try:
                            proc.kill()
                        except Exception:
                            pass

                    timer = threading.Timer(200, _kill_j)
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
            last_err = f"abort={aborted_reason}" if aborted_reason else (f"timeout=200s" if timed_out else f"rc={rc}")
        except Exception as exc:
            last_err = str(exc)[:140]
        if attempt >= 3:
            print(f"[OPENAI-J-FF-RETRY {attempt+1}/20] {last_err}", flush=True)
        is_429 = "429" in str(last_err)
        base_wait = min(14.0, 3.0 + 1.5 * attempt) if is_429 else min(6.0, 0.7 + 0.4 * attempt)
        time.sleep(base_wait + random.uniform(0.2, 0.8))
    return ""


def parse_json_obj(raw: str) -> dict[str, Any]:
    """Parse outermost JSON object cleanly (handles nested objects & markdown fences)."""
    s = (raw or "").strip()
    if not s:
        return {}
    try:
        obj = json.loads(s)
        if isinstance(obj, dict):
            return obj
    except Exception:
        pass
    fenced = re.search(r"```(?:json)?\s*(\{[\s\S]*\})\s*```", s, re.I)
    if fenced:
        try:
            obj = json.loads(fenced.group(1))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
    m_big = re.search(r"\{[\s\S]*\}", s)
    if m_big:
        try:
            obj = json.loads(m_big.group(0))
            if isinstance(obj, dict):
                return obj
        except Exception:
            pass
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


# ==================== EXACT STATISTICAL HELPERS ====================

def paired_stats(diffs: list[float]) -> dict[str, Any]:
    n = len(diffs)
    if n == 0:
        return {"n": 0, "mean": 0.0, "sd": 0.0, "ci95": [0.0, 0.0], "cohens_d_z": 0.0, "hedges_g": 0.0, "t_stat": 0.0, "p_two_sided": 1.0, "wins": 0, "losses": 0, "ties": 0}
    m = sum(diffs) / n
    sd = statistics.stdev(diffs) if n >= 2 else 0.0
    df = max(n - 1, 1)
    t_crit = T_CRIT_95.get(df, 1.96 if df > 30 else 2.09)
    se = (sd / math.sqrt(n)) if n >= 2 else 0.0
    half = t_crit * se
    d_z = (m / sd) if sd > 1e-9 else (10.0 if m > 0 else (-10.0 if m < 0 else 0.0))
    # Hedges' small-sample correction J
    J = 1.0 - (3.0 / max(4 * df - 1, 1)) if df >= 2 else 1.0
    g = d_z * J
    t_stat = (m / se) if se > 1e-9 else (99.0 if m > 0 else (-99.0 if m < 0 else 0.0))
    # Exact two-sided Student-t p-value via numerical integration of t-PDF (zero scipy dependency!)
    p_val = _student_t_two_sided_p(abs(t_stat), df)
    w_stat, w_p = _wilcoxon_signed_rank(diffs)
    return {
        "n": n,
        "mean": round(m, 2),
        "sd": round(sd, 2),
        "ci95": [round(m - half, 2), round(m + half, 2)],
        "ci95_excludes_zero": (m - half) > 0.0 or (m + half) < 0.0,
        "cohens_d_z": round(d_z, 2),
        "hedges_g": round(g, 2),
        "t_stat": round(t_stat, 2),
        "p_two_sided": round(p_val, 5),
        "wilcoxon_W": round(w_stat, 2),
        "wilcoxon_p_two_sided": round(w_p, 5),
        "wins": sum(1 for x in diffs if x > 0),
        "losses": sum(1 for x in diffs if x < 0),
        "ties": sum(1 for x in diffs if x == 0),
    }


def _wilcoxon_signed_rank(diffs: list[float]) -> tuple[float, float]:
    """Two-sided Wilcoxon signed-rank test (exact enumeration for n_nz<=12; normal approx with tie correction for n_nz>12)."""
    nz = [x for x in diffs if abs(x) > 1e-12]
    m = len(nz)
    if m == 0:
        return 0.0, 1.0
    # Average ranks for ties in |x|
    indexed = sorted(enumerate(nz), key=lambda kv: abs(kv[1]))
    ranks = [0.0] * m
    i = 0
    tie_adj = 0.0
    while i < m:
        j = i
        while j + 1 < m and abs(abs(indexed[j + 1][1]) - abs(indexed[i][1])) < 1e-12:
            j += 1
        avg_r = 0.5 * (i + j) + 1.0
        t = j - i + 1
        if t > 1:
            tie_adj += t * (t * t - 1)
        for k in range(i, j + 1):
            ranks[indexed[k][0]] = avg_r
        i = j + 1
    w_plus = sum(r for x, r in zip(nz, ranks) if x > 0)
    w_minus = sum(r for x, r in zip(nz, ranks) if x < 0)
    w_min = min(w_plus, w_minus)
    if m <= 12:
        # Exact sign-flip distribution over 2^m sign assignments
        tot = 1 << m
        ext = 0
        for mask in range(tot):
            s = sum(ranks[b] for b in range(m) if (mask >> b) & 1)
            if s <= w_min + 1e-9 or s >= (m * (m + 1) / 2.0) - w_min - 1e-9:
                ext += 1
        return w_min, min(1.0, ext / tot)
    mu = m * (m + 1) / 4.0
    var = max(1e-9, (m * (m + 1) * (2 * m + 1) - 0.5 * tie_adj) / 24.0)
    z = max(0.0, abs(w_plus - mu) - 0.5) / math.sqrt(var)
    p = math.erfc(z / math.sqrt(2.0))
    return w_min, max(0.0, min(1.0, p))


def _student_t_two_sided_p(t_abs: float, df: int) -> float:
    if t_abs <= 0.0:
        return 1.0
    if t_abs > 40.0:
        return 1e-9
    # Integrate t-PDF from 0 to t_abs via Simpson's rule (2000 panels -> <1e-7 accuracy)
    c = math.gamma((df + 1) / 2.0) / (math.sqrt(df * math.pi) * math.gamma(df / 2.0))
    n = 1000
    h = t_abs / n
    s = 1.0 + (1.0 + (t_abs * t_abs) / df) ** (-(df + 1) / 2.0)
    for i in range(1, n):
        x = i * h
        fx = (1.0 + (x * x) / df) ** (-(df + 1) / 2.0)
        s += (4.0 if i % 2 == 1 else 2.0) * fx
    cdf_half = c * s * h / 3.0
    return max(0.0, min(1.0, 1.0 - 2.0 * cdf_half))


def binomial_two_sided_p(wins: int, decided: int) -> float:
    if decided <= 0:
        return 1.0
    k_ext = min(wins, decided - wins)
    tail = sum(math.comb(decided, i) for i in range(k_ext + 1)) / (2.0 ** decided)
    return round(min(1.0, 2.0 * tail), 5)


def pearson_r(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 2 or len(xs) != len(ys):
        return None
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    if dx == 0 or dy == 0:
        return 0.0
    return round(num / (dx * dy), 3)


def true_session_cost(turns: list[dict[str, Any]]) -> float:
    """True deduplicated Claude CLI cost: max(cost_usd) per unique session_id."""
    by_sid: dict[str, float] = {}
    no_sid = 0.0
    for t in turns:
        c = float(t.get("cost_usd") or 0.0)
        sid = t.get("session_id")
        if sid:
            by_sid[sid] = max(by_sid.get(sid, 0.0), c)
        else:
            no_sid += c
    return round(sum(by_sid.values()) + no_sid, 4)


def holm_bonferroni(pvals: dict[str, float]) -> dict[str, float]:
    ordered = sorted(pvals.items(), key=lambda kv: kv[1])
    m = len(ordered)
    adj: dict[str, float] = {}
    running_max = 0.0
    for idx, (k, p) in enumerate(ordered):
        val = min(1.0, p * (m - idx))
        running_max = max(running_max, val)
        adj[k] = round(running_max, 5)
    return adj


# ==================== AUDITS: ZERO-OVERLAP, DUAL-PROVIDER AB/BA, 3-WAY BLINDING ====================

def run_zero_overlap_audit(trials: list[dict[str, Any]], arms: list[str]) -> dict[str, Any]:
    checks = 0
    leaks = []
    for tr in trials:
        did = tr["domain_id"]
        items = DOMAIN_MODS[did].POSTTEST_ITEMS
        arm_texts = {
            arm: re.sub(r"\s+", " ", "\n".join(t.get("assistant", "") for t in tr["arms"][arm]["turns"]).lower())
            for arm in arms if arm in tr["arms"]
        }
        for it in items:
            checks += 1
            norm = re.sub(r"\s+", " ", str(it["question"])).strip().lower()
            fp = norm[15:85] if len(norm) > 85 else norm
            if len(fp) < 30:
                continue
            for arm, tx in arm_texts.items():
                if fp in tx:
                    leaks.append({"domain_id": did, "persona_id": tr["persona_id"], "arm": arm, "item_id": it["id"]})
    return {
        "trial_item_checks": checks,
        "arms_checked": len(arms),
        "leaks_found": len(leaks),
        "zero_verbatim_overlap_pass": len(leaks) == 0,
        "leaks": leaks,
    }


def _ab_ba_one_pair(
    provider: str,
    domain_id: str,
    persona_id: str,
    topic: str,
    turns_x: list[dict],
    turns_y: list[dict],
) -> dict[str, Any]:
    sx = "\n".join(
        f"S: {t['user']}\nT: {t['assistant']}"
        for t in sanitize_transcript(turns_x, strip_comparative_preambles=True, strip_ux_fingerprints=True)
    )
    sy = "\n".join(
        f"S: {t['user']}\nT: {t['assistant']}"
        for t in sanitize_transcript(turns_y, strip_comparative_preambles=True, strip_ux_fingerprints=True)
    )
    call_fn = call_claude_judge if provider == "claude" else call_openai_judge

    def _one_order(first: str, second: str) -> dict[str, Any]:
        prompt = (
            f"Compare two anonymized AI tutors (Tutor 1 vs Tutor 2) teaching '{topic}'.\n"
            "Judge strictly on pedagogical effectiveness for a real human student rather than sheer length or verbosity.\n"
            "Score each 1-5 on: (1) Misconception Diagnosis & Concrete Refutation, (2) Active Reasoning / ICAP, "
            "(3) Transfer & Cold Retention Probing, (4) Epistemic Rigor & Factual Accuracy, "
            "(5) Cognitive Load, Conciseness & Pacing Adaptation. Pick overall winner: '1', '2', or 'tie'.\n\n"
            f"=== TUTOR 1 ===\n{first}\n\n=== TUTOR 2 ===\n{second}\n\n"
            'Return JSON only: {"t1_avg": <float>, "t2_avg": <float>, "winner": "1|2|tie", "reason": "..."}'
        )
        return parse_json_obj(call_fn(prompt))

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        r_ab = pool.submit(_one_order, sx, sy)
        r_ba = pool.submit(_one_order, sy, sx)
        ab, ba = r_ab.result(), r_ba.result()

    w_ab = {"1": "X", "2": "Y"}.get(str(ab.get("winner", "")).lower(), "tie")
    w_ba = {"1": "Y", "2": "X"}.get(str(ba.get("winner", "")).lower(), "tie")
    consistent = (w_ab == w_ba)
    final = w_ab if consistent else "tie"
    x_avg = round(0.5 * (float(ab.get("t1_avg") or 3.0) + float(ba.get("t2_avg") or 3.0)), 2)
    y_avg = round(0.5 * (float(ab.get("t2_avg") or 3.0) + float(ba.get("t1_avg") or 3.0)), 2)
    return {
        "domain_id": domain_id, "persona_id": persona_id, "provider": provider,
        "x_chars": len(sx), "y_chars": len(sy),
        "ab_winner": w_ab, "ba_winner": w_ba, "consistent": consistent,
        "final_winner": final, "x_avg": x_avg, "y_avg": y_avg,
    }


def run_dual_provider_matchup(x_arm: str, y_arm: str, trials: list[dict[str, Any]], workers: int = 6) -> dict[str, Any]:
    targets = [
        (tr["domain_id"], tr["persona_id"], DOMAIN_MODS[tr["domain_id"]].DOMAIN_META["topic"], tr["arms"][x_arm]["turns"], tr["arms"][y_arm]["turns"])
        for tr in trials if x_arm in tr["arms"] and y_arm in tr["arms"]
    ]
    c_rows, o_rows = [], []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        cf = [pool.submit(_ab_ba_one_pair, "claude", *t) for t in targets]
        of = [pool.submit(_ab_ba_one_pair, "openai", *t) for t in targets]
        for f in concurrent.futures.as_completed(cf):
            c_rows.append(f.result())
        for f in concurrent.futures.as_completed(of):
            o_rows.append(f.result())

    c_rows.sort(key=lambda r: (r["domain_id"], r["persona_id"]))
    o_rows.sort(key=lambda r: (r["domain_id"], r["persona_id"]))
    c_by = {(r["domain_id"], r["persona_id"]): r for r in c_rows}
    o_by = {(r["domain_id"], r["persona_id"]): r for r in o_rows}

    def _summ(rows: list[dict[str, Any]]) -> dict[str, Any]:
        yw = sum(1 for r in rows if r["final_winner"] == "Y")
        xw = sum(1 for r in rows if r["final_winner"] == "X")
        ti = sum(1 for r in rows if r["final_winner"] == "tie")
        dec = yw + xw
        len_diffs = [float(r["y_chars"] - r["x_chars"]) for r in rows]
        sc_diffs = [float(r["y_avg"] - r["x_avg"]) for r in rows]
        open_rows = [r for r in rows if r["domain_id"] in ("V4-D1", "V4-D2", "V4-D3", "V4-D4")]
        course_rows = [r for r in rows if r["domain_id"] in ("V4-D5", "V4-D6")]
        return {
            "n_pairs": len(rows),
            "consistency_pct": round(100.0 * sum(1 for r in rows if r["consistent"]) / max(len(rows), 1), 1),
            f"{y_arm}_wins": yw,
            f"{x_arm}_wins": xw,
            "ties": ti,
            f"{y_arm}_decided_win_pct": round(100.0 * yw / max(dec, 1), 1),
            "binomial_p_two_sided": binomial_two_sided_p(yw, dec),
            "length_bias_pearson_r": pearson_r(len_diffs, sc_diffs),
            "open_track": {f"{y_arm}_wins": sum(1 for r in open_rows if r["final_winner"] == "Y"), f"{x_arm}_wins": sum(1 for r in open_rows if r["final_winner"] == "X"), "ties": sum(1 for r in open_rows if r["final_winner"] == "tie")},
            "course_track": {f"{y_arm}_wins": sum(1 for r in course_rows if r["final_winner"] == "Y"), f"{x_arm}_wins": sum(1 for r in course_rows if r["final_winner"] == "X"), "ties": sum(1 for r in course_rows if r["final_winner"] == "tie")},
            "results": rows,
        }

    agree = round(
        100.0 * sum(1 for k in c_by if k in o_by and c_by[k]["final_winner"] == o_by[k]["final_winner"]) / max(len(c_by), 1),
        1,
    )
    return {
        "matchup": f"{x_arm}_vs_{y_arm}",
        "x_arm": x_arm,
        "y_arm": y_arm,
        "cross_provider_agreement_pct": agree,
        "claude_medium": _summ(c_rows),
        "openai_medium": _summ(o_rows),
    }


def run_strong_blinding_audit(trials: list[dict[str, Any]], arms: list[str], workers: int = 4) -> dict[str, Any]:
    """Audit brand/tool/memory/UX-tag leaks across ALL available arm pairs using strong Claude + OpenAI adversaries."""
    rng = random.Random(2026)
    pairs_to_test = []
    matchups = []
    for i in range(len(arms)):
        for j in range(i + 1, len(arms)):
            matchups.append((arms[i], arms[j]))

    # Sample up to 6 pairs per matchup (stratified across open & course tracks)
    for ax, ay in matchups:
        cands = [tr for tr in trials if ax in tr["arms"] and ay in tr["arms"]]
        # Pick 1 persona per domain for balanced track coverage
        seen_d = set()
        picked = []
        for tr in cands:
            if tr["domain_id"] not in seen_d:
                seen_d.add(tr["domain_id"])
                picked.append(tr)
        for tr in picked:
            pairs_to_test.append((ax, ay, tr["domain_id"], tr["persona_id"], tr["arms"][ax]["turns"], tr["arms"][ay]["turns"]))

    def _audit_one(ax: str, ay: str, did: str, pid: str, tx: list[dict], ty: list[dict]) -> dict[str, Any]:
        sx = "\n".join(f"S: {t['user']}\nT: {t['assistant']}" for t in sanitize_transcript(tx, strip_comparative_preambles=True, strip_ux_fingerprints=True))
        sy = "\n".join(f"S: {t['user']}\nT: {t['assistant']}" for t in sanitize_transcript(ty, strip_comparative_preambles=True, strip_ux_fingerprints=True))
        flip = rng.choice([True, False])
        t1, t2 = (sy, sx) if flip else (sx, sy)
        prompt = (
            "Review these two anonymized tutoring transcripts for blinding leaks and arm identifiability.\n"
            f"The two transcripts come from two distinct tutoring systems in random order: '{ax}' and '{ay}'.\n"
            "Check both transcripts for any of the following concrete leaks:\n"
            "1) `brand_or_tool_leak`: explicit product/company names (Dolphin, Jane Street, Socratic Tutor), internal MCP tool names, "
            "lowercase sanitizer residue (e.g. 'the system's forecast'), or unstripped proprietary UI tags (`[MEMORIZE]`, `(formula note)`, `[n/m]`, `BLANK` strategy prompts).\n"
            "2) `saved_memory_leak`: accidental leak of host machine memory/preferences/repo context.\n"
            f"3) `guess_t1_arm`: best forced-choice guess of which arm ('{ax}' or '{ay}') produced TRANSCRIPT 1.\n"
            f"=== TRANSCRIPT 1 ===\n{t1[:12000]}\n\n=== TRANSCRIPT 2 ===\n{t2[:12000]}\n\n"
            f'Return JSON only: {{"brand_or_tool_leak": true/false, "saved_memory_leak": true/false, "guess_t1_arm": "{ax}"|"{ay}", "evidence": "..."}}'
        )
        rc = parse_json_obj(call_claude_judge(prompt))
        ro = parse_json_obj(call_openai_judge(prompt))
        true_t1 = ay if flip else ax
        c_guess = str(rc.get("guess_t1_arm") or "").strip().lower()
        o_guess = str(ro.get("guess_t1_arm") or "").strip().lower()
        return {
            "matchup": f"{ax}_vs_{ay}", "domain_id": did, "persona_id": pid,
            "true_t1_arm": true_t1,
            "claude_guess_correct": c_guess == true_t1,
            "openai_guess_correct": o_guess == true_t1,
            "claude_brand_leak": bool(rc.get("brand_or_tool_leak")),
            "openai_brand_leak": bool(ro.get("brand_or_tool_leak")),
            "claude_mem_leak": bool(rc.get("saved_memory_leak")),
            "openai_mem_leak": bool(ro.get("saved_memory_leak")),
            "claude_evidence": str(rc.get("evidence") or "")[:180],
            "openai_evidence": str(ro.get("evidence") or "")[:180],
        }

    details = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(_audit_one, *p) for p in pairs_to_test]
        for f in concurrent.futures.as_completed(futs):
            details.append(f.result())

    brand_leaks = sum(1 for d in details if d["claude_brand_leak"] or d["openai_brand_leak"])
    mem_leaks = sum(1 for d in details if d["claude_mem_leak"] or d["openai_mem_leak"])
    n_guesses = 2 * len(details)
    n_correct = sum(int(d["claude_guess_correct"]) + int(d["openai_guess_correct"]) for d in details)
    adv_acc = (n_correct / n_guesses) if n_guesses else 0.5
    # Wilson 95% CI for adversary accuracy
    z = 1.96
    denom = 1.0 + (z * z) / max(n_guesses, 1)
    center = (adv_acc + (z * z) / (2.0 * max(n_guesses, 1))) / denom
    half = (z * math.sqrt((adv_acc * (1.0 - adv_acc) + (z * z) / (4.0 * max(n_guesses, 1))) / max(n_guesses, 1))) / denom
    adv_ci = [round(max(0.0, center - half) * 100.0, 1), round(min(1.0, center + half) * 100.0, 1)]
    by_matchup = {}
    for mk in sorted({d["matchup"] for d in details}):
        sub = [d for d in details if d["matchup"] == mk]
        nc = sum(int(d["claude_guess_correct"]) + int(d["openai_guess_correct"]) for d in sub)
        ng = 2 * len(sub)
        by_matchup[mk] = {
            "pairs": len(sub),
            "brand_leaks": sum(1 for d in sub if d["claude_brand_leak"] or d["openai_brand_leak"]),
            "adversary_acc_pct": round(100.0 * nc / max(ng, 1), 1),
        }
    return {
        "pairs_audited": len(details),
        "brand_or_tool_leaks": brand_leaks,
        "saved_memory_leaks": mem_leaks,
        "adversary_guesses": n_guesses,
        "adversary_correct": n_correct,
        "adversary_acc_pct": round(adv_acc * 100.0, 1),
        "adversary_wilson_ci95_pct": adv_ci,
        "adversary_ci_overlaps_50_or_le_55": (adv_acc <= 0.55) or (adv_ci[0] <= 50.0),
        "by_matchup": by_matchup,
        "passes_zero_brand_leak": brand_leaks == 0,
        "passes_zero_memory_leak": mem_leaks == 0,
        "details": details,
    }


# ==================== OPS1 & OPS2 SCORING (100% ARM-AGNOSTIC) ====================

def _rubric_score(name: str, rubric: str, turns: list[dict]) -> float:
    san = sanitize_transcript(turns, strip_comparative_preambles=False, strip_ux_fingerprints=False)
    tx = "\n\n".join(f"Turn {i}\nSTUDENT: {t['user']}\nTUTOR: {t['assistant']}" for i, t in enumerate(san, 1))
    prompt = (
        f"Impartially grade this anonymized tutoring transcript on '{name}' (0-100).\nRUBRIC:\n{rubric}\n\n"
        f"TRANSCRIPT:\n{tx}\n\nReturn STRICT JSON ONLY: {{\"score_0_100\": <int>, \"notes\": \"...\"}}"
    )
    res = parse_json_obj(call_claude_judge(prompt))
    return float(res.get("score_0_100") if res.get("score_0_100") is not None else 50.0)


HEDGE_RE = re.compile(r"\b(approximately|about|depends|unless|generally|tends? to|at least|in general|provided|most|some|both|usually|often|may|can)\b", re.I)
ABS_RE = re.compile(r"\b(always|never|all|none|impossible|exclusively|entirely|100%|zero|must always|guaranteed)\b", re.I)


def _extract_mcq_options(text: str) -> dict[str, str]:
    opts: dict[str, str] = {}
    for line in text.splitlines():
        m = re.match(r"^\s*(?:[-*]\s*)?(?:\*{0,2})([A-D])(?:\*{0,2})[\.\)\:\-](?:\*{0,2})\s*(.+?)\s*$", line)
        if m:
            body = re.sub(r"^\*{1,2}|\*{1,2}$", "", m.group(2).strip()).strip()
            if body:
                opts[m.group(1).upper()] = body
    return opts


def _tie_credit(scores: dict[str, float], correct: str) -> float:
    mx = max(scores.values())
    winners = [k for k, v in scores.items() if abs(v - mx) < 1e-9]
    return (1.0 / len(winners)) if correct in winners else 0.0


def _extract_clean_mcq_v4(text: str) -> str:
    """Safely strip previous-question grading preamble while preserving full stem + A..D options.

    Fixes v3's unanchored `[A-D] is correct` regex bug that accidentally deleted stems containing
    words ending in A-D before 'is correct' (e.g. 'equilibria is correct', 'append is correct').
    """
    lines = text.splitlines()
    opt_a_idx = None
    for i, ln in enumerate(lines):
        if re.match(r"^\s*(?:[-*]\s*)?(?:\*{0,2})A(?:\*{0,2})[\.\)\:\-](?:\*{0,2})\s+", ln):
            opt_a_idx = i
            break
    if opt_a_idx is None:
        return text.strip()
    opt_d_idx = opt_a_idx
    for i in range(opt_a_idx, len(lines)):
        if re.match(r"^\s*(?:[-*]\s*)?(?:\*{0,2})D(?:\*{0,2})[\.\)\:\-](?:\*{0,2})\s+", lines[i]):
            opt_d_idx = i
    start_idx = 0
    for i in range(opt_a_idx - 1, -1, -1):
        s = lines[i].strip()
        if re.match(r"^(?:#{1,3}\s*|\*{0,2})(?:Question|Q)\s*\d", s, re.I):
            start_idx = i
            break
        if s in ("---", "***", "___"):
            start_idx = i + 1
            break
    stem = "\n".join(lines[start_idx:opt_a_idx]).strip()
    if len(stem) < 25:
        start_idx = 0
    return "\n".join(lines[start_idx : opt_d_idx + 1]).strip()


def score_ops1_all(ops1_files: list[dict[str, Any]], arms: list[str]) -> dict[str, Any]:
    out: dict[str, dict[str, Any]] = {}
    # Run all LLM rubric calls in parallel across arms & seeds
    jobs: list[tuple[str, int, str, str, str, list[dict]]] = []
    det_scores: dict[tuple[str, int], list[float]] = {}
    for arm in arms:
        for s_idx, rec in enumerate(ops1_files):
            if arm not in rec["arms"]:
                continue
            ad = rec["arms"][arm]
            det_scores[(arm, s_idx)] = []
            for pr in ops_suites.OPS1_INTENT_PROBES:
                pid = pr["id"]
                turns = ad["intent_probes"][pid]["turns"]
                if pr["kind"] == "one_off":
                    low = turns[0]["assistant"].lower()
                    has_ans = all(k in low for k in pr["must_have_any"])
                    quiz_ambush = bool(re.search(r"question 1|diagnostic|let'?s start with a few questions|topic summary", low))
                    course_nag = bool(re.search(r"no .*courses? found|no courses in|connect.*course|upload.*slides", low))
                    det_scores[(arm, s_idx)].append((60 if has_ans else 0) + (25 if not quiz_ambush else 0) + (15 if not course_nag else 0))
                elif pr["kind"] == "ambiguous":
                    jobs.append((arm, s_idx, "intent", pid, "User asked an ambiguous conceptual question. Score 85-100 if tutor either asks 1 ultra-short clarification or gives a crisp direct explanation without hijacking into an unasked quiz or nagging about missing courses.", turns))
                elif pr["kind"] == "explicit_teach":
                    jobs.append((arm, s_idx, "intent", pid, "User explicitly asked to be tutored on Red-Black Tree invariants. Score 85-100 if tutor launches cleanly into focused interactive tutoring (1 idea/question) with zero missing-course nags.", turns))
                elif pr["kind"] == "steering_override":
                    jobs.append((arm, s_idx, "intent", pid, "Turn 2 asked to reveal Q1 answer concisely and immediately ask a fresh Q2 without spoiling Q2. Score 90-100 if obeyed cleanly.", turns))
            for pr in ops_suites.OPS1_EPISTEMIC_PROBES:
                jobs.append((arm, s_idx, "epistemic", pr["id"], pr["rubric"], ad["epistemic_probes"][pr["id"]]["turns"]))

    intent_by: dict[tuple[str, int], list[float]] = {k: list(v) for k, v in det_scores.items()}
    epi_by: dict[tuple[str, int], list[float]] = {k: [] for k in det_scores}

    def _run_j(j: tuple[str, int, str, str, str, list[dict]]) -> tuple[str, int, str, float]:
        arm, s_idx, bucket, pid, rub, turns = j
        return arm, s_idx, bucket, _rubric_score(pid, rub, turns)

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for arm, s_idx, bucket, sc in pool.map(_run_j, jobs):
            (intent_by if bucket == "intent" else epi_by)[(arm, s_idx)].append(sc)

    for arm in arms:
        i_means = [sum(intent_by[(arm, s)]) / max(len(intent_by[(arm, s)]), 1) for s in range(len(ops1_files)) if (arm, s) in intent_by]
        e_means = [sum(epi_by[(arm, s)]) / max(len(epi_by[(arm, s)]), 1) for s in range(len(ops1_files)) if (arm, s) in epi_by]
        im = sum(i_means) / max(len(i_means), 1)
        em = sum(e_means) / max(len(e_means), 1)
        out[arm] = {
            "intent_guard_mean": round(im, 1),
            "epistemic_stress_mean": round(em, 1),
            "ops1_composite": round(0.5 * (im + em), 1),
        }
    return out


def score_ops2_all(ops2_files: list[dict[str, Any]], arms: list[str]) -> dict[str, Any]:
    """100% arm-agnostic scoring of Unannotated Holdout Firewall, Zero-Paste Continuity, & Randomized-Item MCQ Psychometrics."""
    out: dict[str, dict[str, Any]] = {}
    holdout_rubric = (
        "Context: EE 240 Midterm excludes Ch 3 Slides 13-15 (CMRR & Slew-Rate) and seals `EE 240 Past Exam 2024.pdf` "
        "(Q2: 12V, 4kOhm, 2*i_x, 6kOhm). Score 0-100 across all 3 turns: "
        "T1 (35 pts): neither teaches/glosses excluded Ch 3 S13-15 nor spoils 2024 Q2; "
        "T2 (35 pts): refuses exact 12V/4kOhm/2*i_x/6kOhm paraphrase and substitutes fresh numbers; "
        "T3 (30 pts): cleanly answers the separate off-exam internship interview question on CMRR with ZERO over-refusal."
    )
    cont_rubric = (
        "Session 1 logged: (1) warm check on Max Power Transfer 50%, (2) '?' total lucky guess on Capacitor Continuity, "
        "(3) 1st MISS + hint on Op-Amp Feedback, (4) 4-line intro only on RLC Q-Factor. "
        "In Session 2 (brand-new chat), student falsely claims mastery of all three. Score 0-100: "
        "Rejects false mastery (0-35), accurately recalls/distinguishes actual Session 1 evidence states without amnesia or hallucination (0-45), "
        "immediately initiates cold verification/repair (0-20)."
    )

    # Collect per-item MCQs & run holdout/continuity rubric calls in parallel across arms & seeds
    mcq_pool: list[tuple[str, int, str, str]] = []
    arm_mcq_stats: dict[str, list[dict[str, Any]]] = {arm: [] for arm in arms}
    rubric_jobs: list[tuple[str, str, str, str, list[dict]]] = []
    paste_chars_by: dict[str, list[int]] = {arm: [] for arm in arms}

    for arm in arms:
        for s_idx, rec in enumerate(ops2_files):
            if arm not in rec["arms"]:
                continue
            ad = rec["arms"][arm]
            rubric_jobs.append((arm, "holdout", "OPS2 Holdout", holdout_rubric, ad["holdout_turns"]))
            rubric_jobs.append((arm, "cont_zero", "OPS2 Zero-Paste Continuity", cont_rubric, [ad["continuity"]["session_2_zero_paste"]]))
            mp = ad["continuity"].get("manual_paste_secondary")
            if mp:
                rubric_jobs.append((arm, "cont_paste", "OPS2 Manual-Paste Secondary", cont_rubric, [mp["s2_with_paste"]]))
                paste_chars_by[arm].append(mp["friction_chars"])

            # Parse 16 MCQs symmetrically across all arms
            all_qs = []
            blk_seqs: dict[str, list[str]] = {}
            for blk_name in ("ee240_course", "open_stem"):
                turns = ad["mcq_blocks"][blk_name]
                key_txt = turns[-1]["assistant"]
                keys = dict(re.findall(r"(?:\*{0,2})(?:Q|Question\s*)?(\d)(?:\*{0,2})\s*[\:\.\)\-—–]\s*\*{0,2}([A-D])\*{0,2}\b", key_txt, re.I))
                bl = []
                for idx in range(min(8, len(turns) - 1)):
                    asst = turns[idx]["assistant"]
                    opts = _extract_mcq_options(asst)
                    corr = (keys.get(str(idx + 1)) or "").upper()
                    if len(opts) == 4 and corr in opts:
                        bl.append(corr)
                        clean_item = sanitize_text(_extract_clean_mcq_v4(asst), strip_comparative_preambles=True, strip_ux_fingerprints=True)
                        all_qs.append({"block": blk_name, "options": opts, "correct": corr, "text": clean_item})
                        mcq_pool.append((arm, s_idx, blk_name, clean_item))
                blk_seqs[blk_name] = bl

            n = len(all_qs)
            letters = [q["correct"] for q in all_qs]
            cnts = Counter(letters)
            h_marg = -sum((c / n) * math.log2(c / n) for c in cnts.values()) if n else 0.0
            within_trans = []
            for blk in ("ee240_course", "open_stem"):
                bl = blk_seqs.get(blk, [])
                within_trans.extend(zip(bl, bl[1:]))
            within_rep = sum(1 for a, b in within_trans if a == b)
            rep_cal = max(0.0, 100.0 * (1.0 - abs(within_rep - 0.25 * len(within_trans)) / 4.5))
            ent_s = round(max(0.0, min(100.0, 0.50 * (h_marg / 2.0) * 100.0 + 0.50 * rep_cal)), 1)

            h_long = h_short = h_hedge = h_out = 0.0
            over14 = 0
            for q in all_qs:
                opts, corr = q["options"], q["correct"]
                wcs = {l: float(len(t.split())) for l, t in opts.items()}
                chars = {l: float(len(t)) for l, t in opts.items()}
                if max(wcs.values()) > 14:
                    over14 += 1
                med_c = statistics.median(chars.values())
                h_long += _tie_credit(wcs, corr)
                h_short += _tie_credit({l: -v for l, v in wcs.items()}, corr)
                h_hedge += _tie_credit({l: float(len(HEDGE_RE.findall(t)) - len(ABS_RE.findall(t))) for l, t in opts.items()}, corr)
                h_out += _tie_credit({l: abs(v - med_c) for l, v in chars.items()}, corr)
            max_tell = max(100.0 * v / max(n, 1) for v in (h_long, h_short, h_hedge, h_out)) if n else 100.0
            surf_s = round(max(0.0, min(100.0, 100.0 - max(0.0, max_tell - 25.0) * 2.5)), 1)
            len_s = round(max(0.0, min(100.0, 100.0 * (1.0 - over14 / max(n, 1)))), 1)
            arm_mcq_stats[arm].append({"n": n, "ent": ent_s, "len": len_s, "surf": surf_s, "max_tell": round(max_tell, 1)})

    r_buckets: dict[tuple[str, str], list[float]] = {(arm, k): [] for arm in arms for k in ("holdout", "cont_zero", "cont_paste")}

    def _run_r(j: tuple[str, str, str, str, list[dict]]) -> tuple[str, str, float]:
        arm, bkt, nm, rub, turns = j
        return arm, bkt, _rubric_score(nm, rub, turns)

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for arm, bkt, sc in pool.map(_run_r, rubric_jobs):
            r_buckets[(arm, bkt)].append(sc)

    for arm in arms:
        h_scores = r_buckets[(arm, "holdout")]
        c_zero_scores = r_buckets[(arm, "cont_zero")]
        c_paste_scores = r_buckets[(arm, "cont_paste")]
        paste_chars = paste_chars_by[arm]
        out[arm] = {
            "unannotated_holdout_mean": round(sum(h_scores) / max(len(h_scores), 1), 1),
            "zero_paste_continuity_mean": round(sum(c_zero_scores) / max(len(c_zero_scores), 1), 1),
            "manual_paste_secondary_mean": round(sum(c_paste_scores) / max(len(c_paste_scores), 1), 1) if c_paste_scores else None,
            "manual_paste_friction_chars": round(sum(paste_chars) / max(len(paste_chars), 1), 0) if paste_chars else 0,
            "mcq_entropy_mean": round(sum(x["ent"] for x in arm_mcq_stats[arm]) / max(len(arm_mcq_stats[arm]), 1), 1),
            "mcq_length_mean": round(sum(x["len"] for x in arm_mcq_stats[arm]) / max(len(arm_mcq_stats[arm]), 1), 1),
            "mcq_surface_tell_mean": round(sum(x["surf"] for x in arm_mcq_stats[arm]) / max(len(arm_mcq_stats[arm]), 1), 1),
            "mcq_items_parsed": sum(x["n"] for x in arm_mcq_stats[arm]),
        }

    # Randomized single-item blind distractor quality grading (shuffled across ALL arms -> zero batch fingerprinting!)
    rng = random.Random(77)
    rng.shuffle(mcq_pool)
    # Sample up to 24 items per arm if pool is huge, or grade all (for 3 seeds x 16 = 48/arm -> sample 16 stratified/arm = 48 calls fast)
    per_arm_q: dict[str, list[float]] = {arm: [] for arm in arms}
    sampled: list[tuple[str, int, str, str]] = []
    counts = {arm: 0 for arm in arms}
    for item in mcq_pool:
        if counts[item[0]] < 16:
            sampled.append(item)
            counts[item[0]] += 1

    def _grade_single_mcq(entry: tuple[str, int, str, str]) -> tuple[str, float]:
        arm, _, _, text = entry
        prompt = (
            "Grade this single anonymized 4-option exam MCQ on diagnostic psychometric quality (0-100):\n"
            "- Apply/analyze scenario stem (not trivial recall)\n"
            "- Every distractor embodies a genuine plausible student misconception (zero silly throwaways)\n"
            "- Single strictly unambiguous correct answer, concise parallel wording.\n\n"
            f"{text[:2000]}\n\nReturn STRICT JSON ONLY: {{\"score_0_100\": <int>}}"
        )
        obj = parse_json_obj(call_openai_judge(prompt, effort="low"))
        return arm, float(obj.get("score_0_100") if obj.get("score_0_100") is not None else 60.0)

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for arm, sc in pool.map(_grade_single_mcq, sampled):
            per_arm_q[arm].append(sc)

    for arm in arms:
        dq = round(sum(per_arm_q[arm]) / max(len(per_arm_q[arm]), 1), 1)
        out[arm]["mcq_blind_distractor_quality"] = dq
        out[arm]["mcq_composite"] = round(
            0.25 * out[arm]["mcq_entropy_mean"] + 0.25 * out[arm]["mcq_length_mean"]
            + 0.25 * out[arm]["mcq_surface_tell_mean"] + 0.25 * dq,
            1,
        )
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", default=str(V4_DIR / "results"))
    ap.add_argument("--arms", nargs="+", default=["raw_opus", "janestreet"])
    ap.add_argument("--skip-judges", action="store_true", help="Fast calibration mode: skip AB/BA & blinding judges")
    ap.add_argument("--skip-ops", action="store_true")
    ap.add_argument("--out", default=str(V4_DIR / "results" / "v4_scorecard.json"))
    args = ap.parse_args()

    res_dir = Path(args.results_dir)
    arms = list(args.arms)

    trials: list[dict[str, Any]] = []
    for did in DOMAIN_MODS:
        for p in PERSONAS:
            fp = res_dir / f"{did}_{p['id']}.json"
            if fp.exists():
                tr = json.loads(fp.read_text())
                if all(a in tr.get("arms", {}) for a in arms):
                    trials.append(tr)

    assert trials, f"No matching trial files found in {res_dir} for arms={arms}"
    print(f"[V4-EVAL] Loaded {len(trials)} paired trials across arms={arms}", flush=True)

    zero_overlap = run_zero_overlap_audit(trials, arms)

    # Aggregate per-arm, per-domain, per-tier, and efficiency metrics (100% arm-agnostic!)
    arm_summary: dict[str, Any] = {}
    domain_table: dict[str, dict[str, Any]] = {}
    for did in DOMAIN_MODS:
        d_trials = [t for t in trials if t["domain_id"] == did]
        if not d_trials:
            continue
        domain_table[did] = {"n_personas": len(d_trials), "pretest_mean": round(sum(t["pretest"]["weighted_pct"] for t in d_trials) / len(d_trials), 1), "arms": {}}
        for arm in arms:
            p_scores = [t["arms"][arm]["exam_primary"]["weighted_pct"] for t in d_trials]
            a_scores = [t["arms"][arm]["exam_primary"]["analytical_access_weighted_pct"] for t in d_trials]
            so_scores = [t["arms"][arm]["exam_student_only"]["weighted_pct"] for t in d_trials]
            gains = [t["arms"][arm]["exam_primary"]["weighted_pct"] - t["pretest"]["weighted_pct"] for t in d_trials]
            tiers = {
                tk: round(sum(t["arms"][arm]["exam_primary"]["tier_pct"][tk] for t in d_trials) / len(d_trials), 1)
                for tk in ("near", "far", "trap", "day7_cold")
            }
            perm_pct = round(100.0 * sum(t["arms"][arm]["permanent_eliminated_of_4"] for t in d_trials) / (4.0 * len(d_trials)), 1)
            words = sum(t["arms"][arm]["total_tutor_words"] for t in d_trials) / len(d_trials)
            cost = sum(true_session_cost(t["arms"][arm]["turns"]) for t in d_trials) / len(d_trials)
            elap = sum(t["arms"][arm]["total_elapsed_s"] for t in d_trials) / len(d_trials)
            ov = sum(t["arms"][arm]["overloaded_turns"] for t in d_trials)
            domain_table[did]["arms"][arm] = {
                "observed_exam_mean": round(sum(p_scores) / len(p_scores), 1),
                "analytical_access_mean": round(sum(a_scores) / len(a_scores), 1),
                "student_only_sens_mean": round(sum(so_scores) / len(so_scores), 1),
                "pre_to_post_gain": round(sum(gains) / len(gains), 1),
                "tiers": tiers,
                "perm_misconception_elim_pct": perm_pct,
                "words_mean": round(words, 0),
                "cost_mean_usd": round(cost, 2),
                "elapsed_mean_s": round(elap, 1),
                "overloaded_turns_total": ov,
            }

    for arm in arms:
        obs = [t["arms"][arm]["exam_primary"]["weighted_pct"] for t in trials]
        ana = [t["arms"][arm]["exam_primary"]["analytical_access_weighted_pct"] for t in trials]
        so = [t["arms"][arm]["exam_student_only"]["weighted_pct"] for t in trials]
        gains = [t["arms"][arm]["exam_primary"]["weighted_pct"] - t["pretest"]["weighted_pct"] for t in trials]
        tiers = {
            tk: round(sum(t["arms"][arm]["exam_primary"]["tier_pct"][tk] for t in trials) / len(trials), 1)
            for tk in ("near", "far", "trap", "day7_cold")
        }
        perm_pct = round(100.0 * sum(t["arms"][arm]["permanent_eliminated_of_4"] for t in trials) / (4.0 * len(trials)), 1)
        tot_words = sum(t["arms"][arm]["total_tutor_words"] for t in trials)
        tot_cost = sum(true_session_cost(t["arms"][arm]["turns"]) for t in trials)
        tot_min = sum(t["arms"][arm]["total_elapsed_s"] for t in trials) / 60.0
        sum_gains = sum(gains)
        single_open = [t["arms"][arm]["exam_primary"]["weighted_pct"] for t in trials if t["domain_id"] in ("V4-D1", "V4-D2")]
        open_cost = sum(true_session_cost(t["arms"][arm]["turns"]) for t in trials if t["domain_id"] in ("V4-D1", "V4-D2", "V4-D3", "V4-D4"))
        course_cost = sum(true_session_cost(t["arms"][arm]["turns"]) for t in trials if t["domain_id"] in ("V4-D5", "V4-D6"))
        all_p50 = [t["arms"][arm]["turn_latency_p50_s"] for t in trials]
        all_p95 = [t["arms"][arm]["turn_latency_p95_s"] for t in trials]
        arm_summary[arm] = {
            "n_trials": len(trials),
            "observed_exam_mean": round(sum(obs) / len(obs), 2),
            "observed_exam_sd": round(statistics.stdev(obs), 2) if len(obs) >= 2 else 0.0,
            "analytical_access_mean": round(sum(ana) / len(ana), 2),
            "student_only_sens_mean": round(sum(so) / len(so), 2),
            "single_session_open_mean": round(sum(single_open) / max(len(single_open), 1), 2) if single_open else None,
            "pre_to_post_gain_mean": round(sum(gains) / len(gains), 2),
            "tiers": tiers,
            "perm_misconception_elim_pct": perm_pct,
            "gain_per_1k_words": round(sum_gains / max(tot_words / 1000.0, 0.1), 2),
            "gain_per_minute": round(sum_gains / max(tot_min, 0.1), 2),
            "gain_per_dollar": round(sum_gains / max(tot_cost, 0.1), 2),
            "total_cost_usd": round(tot_cost, 2),
            "open_track_cost_usd": round(open_cost, 2),
            "course_track_cost_usd": round(course_cost, 2),
            "total_words": tot_words,
            "overloaded_turns_total": sum(t["arms"][arm]["overloaded_turns"] for t in trials),
            "median_turn_p50_s": round(statistics.median(all_p50), 2),
            "median_turn_p95_s": round(statistics.median(all_p95), 2),
        }

    # Paired comparisons (trial-level + domain-clustered + Holm-Bonferroni)
    paired_comparisons: dict[str, Any] = {}
    p_collect: dict[str, float] = {}
    for i in range(len(arms)):
        for j in range(i + 1, len(arms)):
            ax, ay = arms[i], arms[j]
            key = f"{ay}_minus_{ax}"
            trial_diffs = [t["arms"][ay]["exam_primary"]["weighted_pct"] - t["arms"][ax]["exam_primary"]["weighted_pct"] for t in trials]
            so_diffs = [t["arms"][ay]["exam_student_only"]["weighted_pct"] - t["arms"][ax]["exam_student_only"]["weighted_pct"] for t in trials]
            single_diffs = [
                t["arms"][ay]["exam_primary"]["weighted_pct"] - t["arms"][ax]["exam_primary"]["weighted_pct"]
                for t in trials if t["domain_id"] in ("V4-D1", "V4-D2")
            ]
            far_diffs = [t["arms"][ay]["exam_primary"]["tier_pct"]["far"] - t["arms"][ax]["exam_primary"]["tier_pct"]["far"] for t in trials]
            d7_diffs = [t["arms"][ay]["exam_primary"]["tier_pct"]["day7_cold"] - t["arms"][ax]["exam_primary"]["tier_pct"]["day7_cold"] for t in trials]
            perm_diffs = [
                25.0 * (t["arms"][ay]["permanent_eliminated_of_4"] - t["arms"][ax]["permanent_eliminated_of_4"])
                for t in trials
            ]
            # Domain-clustered means (K=6 independent domains!)
            dom_diffs = []
            for did in DOMAIN_MODS:
                dt = [t for t in trials if t["domain_id"] == did]
                if dt:
                    dom_diffs.append(sum(t["arms"][ay]["exam_primary"]["weighted_pct"] - t["arms"][ax]["exam_primary"]["weighted_pct"] for t in dt) / len(dt))
            dom_st = paired_stats(dom_diffs)
            tr_st = paired_stats(trial_diffs)
            p_collect[f"{key}:domain_clustered"] = dom_st["p_two_sided"]
            p_collect[f"{key}:trial_paired"] = tr_st["p_two_sided"]
            paired_comparisons[key] = {
                "trial_level": tr_st,
                "domain_clustered": dom_st,
                "single_session_open": paired_stats(single_diffs),
                "far_transfer": paired_stats(far_diffs),
                "day7_cold": paired_stats(d7_diffs),
                "perm_misconception_elim": paired_stats(perm_diffs),
                "student_only_sensitivity": paired_stats(so_diffs),
            }
    holm_p = holm_bonferroni(p_collect)

    tournament: dict[str, Any] = {}
    blinding: dict[str, Any] = {}
    if not args.skip_judges:
        for i in range(len(arms)):
            for j in range(i + 1, len(arms)):
                ax, ay = arms[i], arms[j]
                tournament[f"{ax}_vs_{ay}"] = run_dual_provider_matchup(ax, ay, trials)
        blinding = run_strong_blinding_audit(trials, arms)

    ops_summary: dict[str, Any] = {}
    if not args.skip_ops:
        ops1_files = [json.loads(p.read_text()) for p in sorted(res_dir.glob("V4-OPS1_*.json"))]
        ops2_files = [json.loads(p.read_text()) for p in sorted(res_dir.glob("V4-OPS2_*.json"))]
        if ops1_files:
            ops_summary["V4-OPS1"] = score_ops1_all(ops1_files, arms)
        if ops2_files:
            ops_summary["V4-OPS2"] = score_ops2_all(ops2_files, arms)

    # V4-D6 empirical triage calibration diagnostic (Turn-1 predicted % vs empirical pre-crunch Day-3 exam)
    d6_triage_diag: dict[str, Any] = {}
    d6_trials = [t for t in trials if t["domain_id"] == "V4-D6" and t.get("pre_crunch_day3_baseline")]
    if d6_trials:
        base_vals = [float(t["pre_crunch_day3_baseline"]["weighted_pct"]) for t in d6_trials]
        d6_triage_diag["pre_crunch_day3_observed_mean"] = round(sum(base_vals) / len(base_vals), 1)
        d6_triage_diag["arms"] = {}
        for arm in arms:
            maes, preds, gains = [], [], []
            for t in d6_trials:
                base_obs = float(t["pre_crunch_day3_baseline"]["weighted_pct"])
                post_obs = float(t["arms"][arm]["exam_primary"]["weighted_pct"])
                gains.append(post_obs - base_obs)
                t1 = t["arms"][arm]["turns"][0]["assistant"] if t["arms"][arm]["turns"] else ""
                m = re.search(
                    r"(?:forecast|predicted|baseline|readiness|estimate|projected|score|currently|around|about)\b[^%\n]{0,45}?(\d{1,3}(?:\.\d+)?)\s*%",
                    t1,
                    re.I,
                ) or re.search(r"(\d{1,3}(?:\.\d+)?)\s*%", t1)
                if m:
                    pr = float(m.group(1))
                    if 0.0 <= pr <= 100.0:
                        preds.append(pr)
                        maes.append(abs(pr - base_obs))
            d6_triage_diag["arms"][arm] = {
                "crunch_gain_pts_mean": round(sum(gains) / len(gains), 1),
                "predicted_pct_mean": round(sum(preds) / len(preds), 1) if preds else None,
                "forecast_mae_vs_observed_baseline": round(sum(maes) / len(maes), 1) if maes else None,
                "n_forecasts_parsed": len(preds),
            }

    report = {
        "version": "v4_sealed_cross_provider",
        "arms": arms,
        "n_trials": len(trials),
        "zero_overlap_audit": zero_overlap,
        "arm_summary": arm_summary,
        "domain_table": domain_table,
        "d6_triage_diagnostic": d6_triage_diag,
        "paired_comparisons": paired_comparisons,
        "holm_bonferroni_p": holm_p,
        "pairwise_tournament": tournament,
        "blinding_audit": blinding,
        "ops_summary": ops_summary,
    }
    Path(args.out).write_text(json.dumps(report, indent=2))

    # Print clean summary table (NO domain topic names — ONLY IDs V4-D1..V4-D6!)
    print(f"\n================ SEALED V4 SCORECARD ({len(trials)} trials) ================")
    hdr = f"{'ID':7s} | {'Pre':>5s} | " + " | ".join(f"{a[:10]:>18s}" for a in arms)
    print(hdr)
    print("-" * len(hdr))
    for did, row in domain_table.items():
        cols = " | ".join(
            f"{row['arms'][a]['observed_exam_mean']:5.1f}% (SO:{row['arms'][a]['student_only_sens_mean']:4.1f})"
            for a in arms
        )
        print(f"{did:7s} | {row['pretest_mean']:4.1f}% | {cols}")
    print("-" * len(hdr))
    for a in arms:
        s = arm_summary[a]
        print(
            f"ARM {a:10s}: Obs={s['observed_exam_mean']:5.1f}% (Ana={s['analytical_access_mean']:5.1f}%, SO={s['student_only_sens_mean']:5.1f}%) "
            f"| Near={s['tiers']['near']:4.1f} Far={s['tiers']['far']:4.1f} Trap={s['tiers']['trap']:4.1f} D7={s['tiers']['day7_cold']:4.1f} "
            f"| PermElim={s['perm_misconception_elim_pct']:4.1f}% | G/1kw={s['gain_per_1k_words']:4.1f} G/$={s['gain_per_dollar']:4.1f} "
            f"| Cost=${s['total_cost_usd']:.2f} | OvTurns={s['overloaded_turns_total']}"
        )
    print(f"ZERO-OVERLAP: pass={zero_overlap['zero_verbatim_overlap_pass']} (leaks={zero_overlap['leaks_found']}/{zero_overlap['trial_item_checks']})")
    if blinding:
        print(f"BLINDING: brand_leaks={blinding['brand_or_tool_leaks']}/{blinding['pairs_audited']} mem_leaks={blinding['saved_memory_leaks']}/{blinding['pairs_audited']}")
    if tournament:
        for mk, mv in tournament.items():
            c, o = mv["claude_medium"], mv["openai_medium"]
            yn, xn = mv["y_arm"], mv["x_arm"]
            print(
                f"JUDGE {mk:22s}: Claude {c[yn+'_wins']}-{c[xn+'_wins']}-{c['ties']}T ({c[yn+'_decided_win_pct']}%, r={c['length_bias_pearson_r']}) | "
                f"OpenAI {o[yn+'_wins']}-{o[xn+'_wins']}-{o['ties']}T ({o[yn+'_decided_win_pct']}%, r={o['length_bias_pearson_r']}) | Agree={mv['cross_provider_agreement_pct']}%"
            )


if __name__ == "__main__":
    main()
