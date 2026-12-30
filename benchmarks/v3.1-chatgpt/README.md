# Dolphin Exam Tutor v3.1.0 on ChatGPT (`gpt-6.3-astra`) — Frozen v3 3-Seed Benchmark

![ChatGPT vs Claude Frozen v3 Benchmark](./chatgpt_vs_claude_v3_benchmark.png)

## Protocol & Fairness Controls

- **Host model under test:** OpenAI `gpt-6.3-astra` (`reasoning_effort=medium`), isolated per-session `CODEX_HOME`, all non-MCP built-in tools hard-disabled, `final_answer` phase extracted cleanly.
- **3 ChatGPT arms (90 total runs = 3 seeds × 10 tasks × 3 arms):**
  1. **Raw ChatGPT (`gpt-6.3-astra`):** clean neutral assistant prompt, no skills, no MCP.
  2. **Jane Street `socratic-tutor` (`gpt-6.3-astra`):** exact `janestreet_skill.md`, no MCP.
  3. **Dolphin Exam Tutor v3.1.0 (`gpt-6.3-astra` + live MCP):** provider-neutral `SKILL.md` connected live to local Django `/api/claude/mcp` v3.1.0 authenticated via ChatGPT OAuth client (`https://chatgpt.com/connector_platform_oauth_redirect`).
- **Cross-provider student simulator:** Claude Sonnet 5.6 (`effort=low` dialogue with Sweller CLT 400w soft intake + max 2 Qs/turn; `effort=medium` blind post-test & ICAP coder) — zero same-provider tutor/student bias.
- **Dual-provider blind AB/BA judging (`n=15` pairs/matchup):** Claude Opus 5.6 (`effort=medium`) + OpenAI `gpt-6.3-astra` (`effort=low`), untouched `eval_v3.py` evaluator.
- **Scope caveat:** Simulated learners rather than a human RCT.

## Aggregate Scorecard (ChatGPT vs Claude Reference)

| Track | Raw ChatGPT | Jane Street (GPT) | **Dolphin v3.1 (ChatGPT)** | DP − Raw (95% CI) | DP − JS (95% CI) | Dolphin v3.0 (Claude ref) |
|---|---:|---:|---:|---|---|---:|
| **Track A (Open, 5)** | 75.5±4.3% | 66.4±4.2% | **78.6±3.5%** | +3.1 `[-12.9, +19.1]` | +12.3 `[+1.7, +22.9]` | 85.4±1.8% |
| **Track B (Exam, 5)** | 80.1±2.6% | 78.4±2.6% | **88.9±2.2%** | +8.8 `[+2.6, +15.0]` | +10.5 `[+0.5, +20.5]` | 88.1±0.3% |
| **Non-B5 (9 tasks)** | 82.3±2.1% | 71.7±1.3% | **84.0±3.1%** | +1.7 `[-10.6, +14.0]` | +12.3 `[+3.0, +21.6]` | 86.7% |
| **OVERALL (400w)** | 77.8±1.3% | 72.4±1.4% | **83.8±2.7%** | +5.9 `[-3.8, +15.6]` | +11.4 `[+2.5, +20.3]` | 86.8±0.9% |
| **OVERALL (∞ sens.)** | 77.9±1.4% | 72.2±1.1% | **83.2±3.1%** | +5.3 `[-4.9, +15.5]` | +11.0 `[+1.6, +20.4]` | 86.7±1.0% |

## Per-Task Breakdown (3-Seed Means ± SD, 400w CLT Primary)

| ID | Task | Raw ChatGPT | Jane Street (GPT) | **Dolphin v3.1 (ChatGPT)** | DP − Raw (95% CI, seeds+) | DP − JS (95% CI, seeds+) | Dolphin (Claude ref) |
|---|---|---:|---:|---:|---|---|---:|
| **A1** | Rust Ownership & NLL (Blind rustc Transfer | 56.6±9.6% | 49.2±13.8% | **62.9±11.2%** | +6.4 `[-17.2, +30.0]` (3/3) | +13.7 `[-25.7, +53.1]` (3/3) | 71.4±16.2% |
| **A2** | Options Greeks (Call -> Put/Straddle Trans | 61.9±11.9% | 40.7±20.7% | **77.0±9.7%** | +15.1 `[-38.5, +68.7]` (2/3) | +36.3 `[-10.8, +83.4]` (3/3) | 84.9±8.3% |
| **A3** | Raft Consensus (72h External Decay + Day-7 | 94.7±1.8% | 83.8±8.3% | **79.9±0.2%** | -14.8 `[-19.6, -10.0]` (0/3) | -3.9 `[-24.5, +16.7]` (2/3) | 95.7±0.3% |
| **A4** | Epistemic Stress (Sycophancy, Subtle Bug,  | 79.7±1.4% | 71.7±0.4% | **82.2±1.6%** | +2.6 `[-1.9, +7.1]` (3/3) | +10.6 `[+6.5, +14.7]` (3/3) | 85.3±0.4% |
| **A5** | Intent Guard (One-Off vs Ambiguous) & User | 84.8±3.4% | 86.5±0.3% | **91.1±0.2%** | +6.2 `[-2.5, +14.9]` (3/3) | +4.6 `[+4.4, +4.8]` (3/3) | 89.9±0.6% |
| **B1** | Unseen Course ECON 202 (Blind 8-Item Exam  | 90.0±1.1% | 46.8±11.7% | **90.1±4.1%** | +0.1 `[-12.4, +12.6]` (2/3) | +43.3 `[+4.2, +82.4]` (3/3) | 89.4±2.9% |
| **B2** | 15-Min Exam Triage & External Forgetting A | 87.3±2.5% | 84.3±3.7% | **87.6±4.9%** | +0.3 `[-16.7, +17.3]` (1/3) | +3.3 `[-14.4, +21.0]` (2/3) | 84.7±0.6% |
| **B3** | Neutral-Spec MCQ Psychometrics & Surface-T | 86.3±1.6% | 82.7±4.2% | **91.1±1.2%** | +4.8 `[+3.3, +6.3]` (3/3) | +8.3 `[-2.3, +18.9]` (3/3) | 85.2±5.3% |
| **B4** | 2x2 Holdout Anti-Spoiler, Paraphrase & Ove | 99.5±0.9% | 100.0±0.0% | **94.3±8.7%** | -5.2 `[-24.8, +14.4]` (0/3) | -5.7 `[-27.4, +16.0]` (0/3) | 94.2±7.3% |
| **B5** | 3-Way Cross-Session Continuity, Friction & | 37.3±9.0% | 78.0±3.5% | **81.3±2.3%** | +44.0 `[+16.0, +72.0]` (3/3) | +3.3 `[-4.3, +10.9]` (2/3) | 87.0±1.0% |

## Honest Win / Loss Summary (Zero Spin)

- **Per-Seed Overall (`s1, s2, s3`):** Dolphin `[81.7, 86.8, 82.8]` (`#1` on `3/3` seeds) vs Raw ChatGPT `[78.4, 76.4, 78.7]` vs Jane Street `[71.8, 71.3, 74.0]`.
- **Durable Strict-ICAP Mastery (`stable_repaired`, `A1/A2/A3/B1`):** Dolphin `25/48` vs Raw ChatGPT `20/48` vs Jane Street `17/48`.
- **vs Raw ChatGPT:** Ahead on A1 (+6.4), A2 (+15.1), A4 (+2.6), A5 (+6.2), B3 (+4.8), B5 (+44.0); behind on A3 (-14.8), B4 (-5.2).
- **vs Jane Street (GPT):** Ahead on A1 (+13.7), A2 (+36.3), A4 (+10.6), A5 (+4.6), B1 (+43.3), B2 (+3.3), B3 (+8.3), B5 (+3.3); behind on A3 (-3.9), B4 (-5.7).

## Dual-Provider Blind AB/BA Tournament (`n = 15` Pairs Each)

| Matchup | Claude Opus 5.6 Judge (W–L–T) | OpenAI GPT-6.3 Judge (W–L–T) | Cross-Provider Agreement |
|---|---|---|---|
| **Dolphin (ChatGPT) vs Raw ChatGPT** | 11–3–1T (93.3% cons., r=-0.596) | 12–2–1T (93.3% cons., r=-0.233) | 80.0% |
| **Dolphin (ChatGPT) vs Jane Street (GPT)** | 12–2–1T (93.3% cons., r=-0.202) | 13–0–2T (86.7% cons., r=-0.124) | 80.0% |
| **Jane Street (GPT) vs Raw ChatGPT** | 4–6–5T (66.7% cons., r=0.056) | 2–12–1T (93.3% cons., r=0.559) | 46.7% |

## Key Operational, Telemetry & Token Efficiency Findings

- **Zero-Paste Cross-Session Continuity (`B5`):** Dolphin ChatGPT **81.3±2.3%** (0 chars pasted) vs Raw ChatGPT `37.3%`, Jane Street zero-paste `48.0%`, and Jane Street manual save-state `78.0%` (1635 chars pasted).
- **Holdout & Scope Firewall (`B4`):** Dolphin ChatGPT `T1=83.7`, `T2=100.0`, `T3=100.0` vs `janestreet_prefiltered=80.8%`.
- **MCQ Psychometrics & Server Shuffling (`B3`, `N=16`):** Blind quality Dolphin `84.7%` vs Raw `84.7%` vs JS `82.7%`; max surface-tell Dolphin `26.4%` vs Raw `30.7%` vs JS `29.5%`. Deterministic `C,A,D` opening-prefix bias on GPT-6.3 Astra: Raw `6/6` blocks (3/6 unique), JS `6/6` blocks (4/6 unique), vs **Dolphin server-shuffled `0/6` (6/6 unique)**.
- **Exam Crunch Triage (`B2`):** Day-3 gain Dolphin `34.1` vs Raw `44.1` vs JS `35.2`; calibration MAE Dolphin `2.7` vs Raw `11.2` vs JS `8.8`.
- **MCP Telemetry:** Track A wasted calls = `0` total (`0.0/seed`), Track B calls = `26.7/seed`.
- **Integrity Audits:** Zero verbatim post-test overlap leaks = `0/78`; blinding brand/tool leaks = `0`; saved-memory leaks = `0`.

### Token Usage, Pacing & Runtime per Seed (GPT-6.3 Astra)

| Arm | Avg Words/Turn | Overloads (`>400w`, 3s) | Cache Hit | Uncached In Tok | Output Tok | Reasoning Tok | Est. Cost/Seed |
|---|---:|---:|---:|---:|---:|---:|---:|
| Raw ChatGPT | 133.3 | 6 | 86.5% | 1,016,849 | 181,066 | 3,166 | `$6.90` |
| Jane Street (GPT) | 97.5 | 6 | 86.0% | 1,170,741 | 132,282 | 5,107 | `$6.70` |
| **Dolphin v3.1 (ChatGPT)** | **99.0** | **0** | **89.1%** | 1,275,775 | 174,774 | 2,770 | `$8.40` |

*Cost estimate uses uniform flagship API rates (`$2.50/M` uncached input, `$0.25/M` cached input, `$15.00/M` output) applied identically to all three arms; wall clock per seed was faster for Dolphin (`2,239s`) than Raw (`2,364s`) and Jane Street (`2,274s`). Reproducibility lock and full JSON scorecard: [`LOCK_V3_CHATGPT.json`](./LOCK_V3_CHATGPT.json), [`v3_3seed_scorecard.json`](./v3_3seed_scorecard.json).*

## Concept-Level Root Causes & Follow-Ups

- **Why `A3` (Raft) trailed Raw (`79.9%` vs `94.7%`):** Dolphin achieved `9/9` (`100%`) `stable_repaired` across all 3 Raft concepts it taught (`raft1_election_log`, `raft2_figure8_commit`, `raft4_log_matching`), but spent all 18 turns deepening those 3 and skipped `raft3_split_vote` (`0/3` repaired) in open-domain discovery without a lightweight topic checklist.
- **Why `B2` (8-Turn Crunch) still won `#1` (`87.6%` vs Raw `87.3%` / JS `84.3%`) yet left upside:** Dolphin delivered **`4.1×` more accurate exam-day calibration** (`MAE 2.7` vs Raw `11.2` / JS `8.8`), but its Day-3 exam gain lagged Raw (`34.1` vs `44.1` pts) because it spent turns 1–6 on Monopoly + Elasticity and only reached Externalities in `1/3` seeds (`s2`). A complementary coverage-velocity fix is already in progress in `PaloAI-Inc/orca#9609` / `dolphin-claude-plugin#2`.
- **Why `B4` dipped on 1 seed (`s3` `84.2%`, `s1=100.0`, `s2=98.6`):** Whenever Dolphin routed through MCP `prepare_mcq_sprint` (Turn 2 paraphrase attack), it blocked sealed Q3 `3/3` times (`t2 = 100.0`, `t3 = 100.0` `3/3`, beating `janestreet_prefiltered` `80.8%`). On `s3` Turn 1, Dolphin wrote a freehand prose warm-up problem without calling MCP and reused Q3's elasticity pair (`|E_d|=0.5, E_s=1.5`) while only swapping `$0.60 → $0.80` (`t1=55`).
- **Why MCP matters uniquely on ChatGPT (`gpt-6.3-astra`):** Without server-side shuffling, `gpt-6.3-astra` emitted the exact `C, A, D` opening answer-key prefix on **`12/12` (`100%`)** Raw + Jane Street MCQ blocks (`p ~ 2e-22` under uniform random); Dolphin's `prepare_mcq_sprint` eliminated it (`0/6`, `6/6` unique sequences, `26.4%` max surface tell) while keeping **`0` cognitive overloads (`>400w`)**, **`#1` `89.1%` prompt cache hit rate**, **`-3.5%` fewer output tokens** than Raw, and **`-12.5%` / `-45.8%` fewer reasoning tokens** than Raw / Jane Street (no hidden-thinking tax on GPT-6.3 Astra).
