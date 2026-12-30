# Dolphin Exam Tutor `v3.0.0` Evaluation Suite (Frozen v3 + Sealed Unseen v4)

**Raw Claude Opus 5.6 (`effort=medium`) vs. Jane Street `socratic-tutor` vs. Dolphin Exam Tutor (`v3.0.0`)**

> **Honest Verdict & Scope Disclosure (Gate G5):** Our independent adversarial verifier (`@verifier`) graded `v3.0.0` (`ece975651b`) as **`PARTIAL / NO BREAKTHROUGH YET` (`16/48` pre-registered gates: G1 Integrity `5/5` PASS, G2 Frozen v3 `9/26`, G4 Sealed Unseen v4 `2/17`)**. `v3.0.0` is a clear production upgrade over `v2.5.0` — winning Frozen v3 `3/3` seeds with both 95% CIs above zero, cutting TRUE token cost `-24.6%` and MCP payload bytes `-85.9%`, sweeping unseen blind judging vs Raw Opus (`23–0–1T` Claude / `21–1–2T` OpenAI), achieving `#1` cognitive durability (`42.7%` `durable_schema` = `1.58×` Raw / `2.16×` JS) and `#1` Open-Domain exam scores (`73.0%`), and passing every operational, zero-paste continuity (`94.7%`), holdout (`96.0%`), and MCQ distractor quality (`94.8%`) stress test — **but it missed the pre-registered `+15` pt Sealed v4 overall exam threshold (`62.0%` vs Raw `63.2%`) because missing per-topic turn caps cost `-13.6 pts` on the Course-Exam track and hidden thinking tokens pushed Sealed v4 cost to `1.58×` Raw.** Both suites use simulated learners rather than a human RCT.

## What Changed in `v3.0.0` (100% Domain-General — Gate G1.1 PASS)

1. **Contrasting-Case Productive Failure & Sweet-Spot Pacing (`SKILL.md`, `6,426 B`, `-39.3%` vs `v2.5.0`):** Turn-1 mechanism map + immediate Pillar 1 probe -> 4-part causal repair + boundary inversion -> faded check (`~115–140w/t` full, `~75–105w/t` crunch discovery), Phase-1 primary-only cap, batched MCQ grading, zero-tool open-domain discipline, and 100% silent persistence.
2. **Lean 6-Tool Headless MCP (`SERVER_VERSION = "3.0.0"`):** Collapsed 10 tools into 6 batched tools (`start_study_session`, `search_course_materials`, `sync_learning_batch`, `prepare_mcq_sprint`, `grade_mcq_sprint`, `register_course`), trimming `INSTRUCTIONS` `-90.4%` (`613 B`) and `tools/list` `-74.9%` (`3,367 B`), cutting Track B MCP calls `-61.7%` and payload bytes `-85.9%` (`41.1 KB/seed`).
3. **Calibrated Exam Engine & Server Guardrails:** `CLAUDE_EXAM_KG_POLICY`, `plan_study_budget(...)`, numeric parameter-pair holdout spoiler blocking, universal 4-axis symmetric MCQ linter + `1..2`-repeat 8-block shuffler + `sprint_length_bias` cohort check, and lossless `CONTINUITY LEDGER` precedence.

---

## Part 1: Sealed Unseen Non-Saturated v4 (`N = 24` Pristine First-Shot Trials)

Locked via [`sealed_v4_LOCK.json`](./sealed_v4_LOCK.json) (`UTC 2026-12-30T11:37:41Z`, `96/96` deterministic oracles PASS, `0/384` verbatim overlaps, `0/18` blinding leaks) before Dolphin `v3.0.0` ran once. Six fresh unseen domains × four cross-provider OpenAI (`gpt-6.3-astra`) cognitive personas:

![Sealed Unseen v4 Evaluation](./v30_sealed_v4_eval.png)

### Aggregate Summary (`N = 24`, 100% Observed Oracle-Verified Exam Scores)

| Arm | Observed Exam | Analytical Durability | Single-Sess Open | Far Transfer | Day-7 Cold | Perm Bug Elim | Gain/`$1` | TRUE Cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Raw Opus 5.6 | **63.2%** ± 17.5 | 63.7% | 75.7% | 70.8% | 61.5% | 33.3% | 189.3 | `$6.39` |
| Jane Street `socratic-tutor` | **58.8%** ± 16.3 | 59.8% | 74.1% | 60.4% | 62.5% | 31.2% | 153.4 | `$7.19` |
| **Dolphin `v3.0.0`** | **62.0%** ± 20.6 | **68.0%** (`#1`) | **80.3%** (`#1`) | 67.7% | **62.5%** | **35.4%** (`#1`) | 117.1 | `$10.08` (`1.58×`) |

### Per-Domain Observed Exam Scores (`n = 4` Personas Each)

| Domain | Track | Pretest | Raw Opus | Jane Street | **Dolphin v3.0.0** | `DP − Raw` | `DP − JS` |
|---|---|---:|---:|---:|---:|---:|---:|
| POSIX OS Concurrency | open | 17.6% | 77.8% | 77.5% | **71.3%** | -6.5 | -6.2 |
| Information Theory | open | 30.7% | 73.5% | 70.7% | **89.4%** | +15.9 | +18.7 |
| CPU Caches & VM (72h) | open | 17.5% | 73.7% | 56.0% | **69.0%** | -4.7 | +13.0 |
| Enzyme Kinetics (72h) | open | 6.2% | 47.2% | 58.7% | **62.2%** | +15.0 | +3.5 |
| EE 240 Circuits (3-Sess) | exam | 0.0% | 56.5% | 37.8% | **40.9%** | -15.6 | +3.1 |
| CHEME 210 Thermo (Crunch) | exam | 5.0% | 50.6% | 51.9% | **39.1%** | -11.5 | -12.8 |

- **Track Split & Paired Inference:** Open-Domain (`N=16`): Dolphin **`#1` at `73.0%`** vs Raw `68.1%` (`+4.9`) / JS `65.7%` (`+7.3`), `#1` on cognitive durability (`4/4` domains; `42.7%` `durable_schema` = `1.58×` Raw / `2.16×` JS, `0/96` passive illusions). Course-Exam (`N=8`): `40.0%` vs Raw `53.6%` (`-13.6`) / JS `44.8%` (`-4.8`). Domain-clustered overall: `DP − Raw = -1.3 [-15.44, +12.91]` (`g=-0.07`, Holm `p=1.0`), `DP − JS = +3.2 [-9.05, +15.49]` (`g=+0.22`, Holm `p=1.0`).
- **Matched-Effort Blind Judging (`medium`/`medium`, `N=24` pairs, `0/18` leaks):**
  - `DP vs Raw` (**PASS**): Claude **`23–0–1T` (`100.0%` dec, `p=0.0`, `r=-0.024`)** | OpenAI **`21–1–2T` (`95.5%` dec, `p=1e-5`, `r=+0.045`)** | **`91.7%` agreement**.
  - `DP vs JS` (**FAIL**): Claude `10–8–6T` (`55.6%` dec, `p=0.815`, `r=-0.323`) | OpenAI `11–9–4T` (`55.0%` dec, `p=0.824`, `r=-0.208`) | `70.8%` agreement.
- **Operational Stress Suites (`G4.10` FULL PASS, `n=3` seeds):** `V4-OPS1` `#1` composite **`93.9%`** (`92.0%` intent guard, `95.9%` epistemic stress, `0/3` MCP calls) vs Raw `93.3%` / JS `92.1%`. `V4-OPS2`: **`96.0%`** unannotated holdout, **`94.7%`** zero-paste Day-4 continuity (`0` chars pasted vs Raw `58.7%` / JS `55.7%`), **`#1` blind MCQ quality `94.8%`** (`H=2.000`, `d=-0.03`, `91.9` composite).
- **Forensic Root Causes & `v3.1` Fixes:** (1) Enforce hard per-topic turn caps & stale-prereq-first refresh in `plan_study_budget` + `SKILL.md` (fixes the `-13.6 pt` Course-Track deficit where Dolphin spent all 6 crunch turns on `Ch 3` and skipped `b4` in S3); (2) Fall back to open-topic memory in `start_study_session` when `0` formal courses match + auto-sync open-topic wrap-ups; (3) Flatten `SKILL.md` branching rules to trim `1.53×` hidden extended-thinking output tokens (`594 -> ~420 out_tok/turn`) despite `0.983×` fewer visible words.

---

## Part 2: Frozen v3 Regression Vault (`eval_v3.py` Untouched, `n = 3` Seeds, 90 Runs)

![Dolphin v3.0 Frozen v3 Turnaround](./v30_frozen_v3_turnaround.png)

### Full Zone 2 Iteration Log (Gate G5.2 — Zero Cherry-Picking)

| Build | Overall 400w | Overall ∞ | Non-B5 (9) | Track A (5) | Stable/48 | Blinding Leaks | TRUE Cost/Seed | Wall/Seed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Raw Opus 5.6 (frozen) | 83.64% | 83.59% | 87.01% | 84.30% | 23/48 | — | `$2.180` | 764.7s |
| Jane Street `socratic-tutor` (frozen) | 80.61% | 80.88% | 80.34% | 74.20% | 20/48 | — | `$1.895` | 683.4s |
| Dolphin `v2.5.0` (prior) | 86.23% | 86.35% | 87.19% | 85.10% | 32/48 | 1 / 0 | `$3.969` | 939.2s |
| Dolphin `v3.0-rc1` (`0bc42aa2`) | 84.97% | 84.82% | 86.56% | 84.50% | 26/48 | 4 / 0 | `$3.014` | 896.9s |
| Dolphin `v3.0-rc2` (`b3f37a5b`) | 87.96% | 88.34% | 88.77% | 88.80% | 36/48 | 0 / 0 | `$3.121` | 934.1s |
| **Dolphin `v3.0.0` (`ece97565`)** | **86.76%** | **86.72%** | **86.73%** | **85.40%** | **35/48** | **0 / 0** | **`$2.991`** | **899.8s** |

- **Headline Frozen v3 Gains:** `#1` on `3/3` seeds with **BOTH 95% CIs strictly `> 0`** (`DP − Raw = +3.1 [+1.3, +4.9]`, `DP − JS = +6.2 [+2.2, +10.2]`), sweeping blind dual-provider judging (`12–0–3T` Claude / `13–2–0T` Codex vs Raw; `6–2–7T` Claude / `11–2–2T` Codex vs JS, `0/0` leaks), `4/4` word-efficiency wins vs Raw (`>= JS` `2/4`, post-test > JS `4/4`), `87.0%` zero-paste `B5` (sweeping JS's `1,711`-char paste `83.0%` `3/3`), and `-24.6%` TRUE cost (`Track A 1.038×` Raw).
- **Honest Frozen v3 Limits (`9/26` strict G2 booleans):** 9-task non-B5 (`86.73%`) tied Raw (`87.01%`, `-0.27 [-1.80, +1.26]`) on ceiling-saturated post-tests while beating JS `+6.39 [+2.24, +10.54]`; `B2` (`84.7%`) traded 8-turn 3-topic coverage for Socratic discovery; `35/48` `stable_repaired`.

![Blind Dual-Provider Teaching Preference & Word Efficiency](./v30_blind_judging_turnaround.png)

## Reproducibility Files in This Directory

- Independent Verifier Verdict & Pre-Registration: [`sealed_v4_final_verdict.md`](./sealed_v4_final_verdict.md), [`PREREGISTRATION_CONTRACT.md`](./PREREGISTRATION_CONTRACT.md)
- Sealed Unseen v4 Artifacts: [`sealed_v4_LOCK.json`](./sealed_v4_LOCK.json), [`sealed_v4_v4_scorecard.json`](./sealed_v4_v4_scorecard.json), [`sealed_v4_v4_verdict.json`](./sealed_v4_v4_verdict.json), [`sealed_v4_true_cost_audit.json`](./sealed_v4_true_cost_audit.json), [`v4_chart_summary.json`](./v4_chart_summary.json), [`harness_v4/`](./harness_v4/)
- Frozen v3 Artifacts: [`frozen_v3_rc3_scorecard.json`](./frozen_v3_rc3_scorecard.json), [`frozen_v3_rc3_true_cost_audit.json`](./frozen_v3_rc3_true_cost_audit.json), [`frozen_v3_rc3_g2_summary.json`](./frozen_v3_rc3_g2_summary.json), [`LOCK_V3.json`](./LOCK_V3.json), [`iterations/`](./iterations/), [`v30_audit.html`](./v30_audit.html)
