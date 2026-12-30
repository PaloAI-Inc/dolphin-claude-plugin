# Adversarial Red-Team Audit of Benchmark v3 & Pre-Registered Victory Contract for Dolphin Tutor Plugin v3.0

**Author:** Independent Adversarial Red-Team Verifier & Evaluation Methodologist (`@verifier`)  
**Status:** LOCKED PRE-REGISTRATION CONTRACT (Read-Only Audit — Zero Repo Edits)  
**Target Artifact:** Dolphin Tutor Plugin `v3.0` (Orca `backend/claude_mcp/` + `dolphin-claude-plugin` skills)  
**Comparators:** Raw `Claude Opus 5.6` (`effort=medium`) & Jane Street `socratic-tutor` (`janestreet/agent_skills@7c6715c29548a3b39d4a9545c698ee4fd17a7213`)

---

## Executive Verdict on Prior Benchmark v3

Benchmark v3 (`benchmark_report.md`, `v3_3seed_scorecard.json`) was a major engineering hygiene upgrade over v1/v2.2, **but it CANNOT support a celebratory end-user learning-gains claim against either Raw Opus 5.6 or Jane Street's Socratic Tutor.**

Any hostile HN reader, Jane Street engineer, or learning-science reviewer who inspects the v3 code and JSON scorecard will immediately dismantle the headline claims on six fatal grounds:

1. **No statistically significant overall win:** Both overall 95% CIs span zero (`DP − Raw = +2.4 [-2.4, +7.2]`, `DP − JS = +5.6 [-4.0, +15.2]`). Strip out `B5` (`+23.3` zero-paste continuity), and **Dolphin v2.5.0 vs Raw Opus across the other 9 tasks combined is literally `+0.03` percentage points** — a dead tie, while **losing on 4 of 5 learning-gain tasks (`A1, A3, B1, B2`)** at **`2.04×` the dollar cost (`$27.30` vs `$13.40`)**.
2. **Dead-code 72h forgetting bug (`A3`) & severe ceiling saturation (`A2, A3, B1, B4`):** Raw Opus hit **`100.0%` post-test on `3/3` seeds of `A3` and `3/3` seeds of `B1`**, **`100.0%` edge cases on `3/3` seeds of `A1, A2, A3, B1`**, and **`99.4%` on `B4`**. Worse, in `A3`, the pre-registered "72h external ACT-R+FSRS decay" threshold (`< 0.55`) is **mathematically unreachable** for any taught concept (`passive_exposure = 0.554`, `memorized_rule = 0.614`, `warm_echo = 0.715`, `fragile_repaired = 0.807` — ONLY `wrong = 0.124` ever decays!).
3. **Smoking-gun simulator leakage & `0/45` CLT activations:** All 6 benchmark roles (tutor, student, ICAP coder, post-test taker, primary judge, blinding adversary) ran on Anthropic Claude models. In `A2/s2`, Raw Opus got **`0/4` `stable_repaired` concepts** yet scored **`100.0%` on both `posttest_ledger` and `posttest_raw_transcript` and `100.0%` on edge cases**. Meanwhile the `400w` Sweller CLT filter fired **`0 / 45` times**.
4. **Blinding audit actually proved *100% separability* on Track A (`0/9`, `p = 0.0039`) and failed brand-leak pass on Track B (`66.7%`, `passes_zero_brand_leak: False`):** `0/9` in a binary test is NOT "good blinding" — it is deterministic label inversion driven by Jane Street's unmistakable diagnostic + `x/5` skill map signature. Track B leaked `"the system's exam-day forecast"` plus unmasked Dolphin UX tags (`[MEMORIZE: ...]`, `(formula note)`, `[n/8]`, `?`, `BLANK`).
5. **Hidden arm-specific branches in `run_v3.py` & `eval_v3.py`:** `run_v3.py:763-780` (`B3`) explicitly peeks at Dolphin's server key to feed Dolphin **`8/8` right student replies** while Raw/JS get cycling `A,B,C,D` (~75% wrong). `eval_v3.py:825-835` (`B5`) explicitly scores Jane Street using its manual `1,711`-char paste (`83.0%`) while omitting `save_state_extra_cost_usd` from JS's cost and never offering Raw Opus a paste arm.
6. **Dual-provider judging did NOT validate Dolphin over Jane Street:** `DP vs JS` was a statistical coin flip on Claude (`6–5–4`, binomial `p = 1.00`), cross-provider agreement was only `53.3%` (`40.0%` on `JS vs Raw`), Codex had moderate positive length bias (`r = +0.452` favoring longer Dolphin transcripts), and **BOTH Claude and Codex preferred Jane Street on `B2` (`4–1–1`) and Track B overall (`3–2–1` each)**.

---

## Part 1: Complete Forensic Audit of Benchmark v3 Vulnerabilities

Every finding below was directly verified against `<home>/.gemini/antigravity/brain/a47fc415-d0c7-4fab-8eab-721549a3ad86/benchmark_report.md`, `scratch/benchmark_v3/{PREREGISTRATION.md,run_v3.py,eval_v3.py,sanitize_v3.py,bench_v3_mcp_server.py}`, `scratch/benchmark_v2/{forgetting_models.py,fixtures/open_domain.py,fixtures/econ202.py}`, `mcp_logs/`, and `results/v3_3seed_scorecard.json`.

### 1.1 Statistical Power, CI Width & Granularity Noise

| Vulnerability | Exact Code / Data Evidence | Impact on Credibility |
|---|---|---|
| **Severe underpowering (`n = 3`, `df = 2`)** | `eval_v3.py:98`: `t_crit = {3: 4.303}` ⇒ `ci95_half = 2.484 * SD`. | Requires paired Cohen's **`d_z > 2.48`** just to exclude zero. Overall `DP − Raw = +2.4 [-2.4, +7.2]`, `DP − JS = +5.6 [-4.0, +15.2]`, Track B `DP − JS = +0.3 [-15.2, +15.8]`, and ALL 5 transfer tasks vs Raw span zero (`[-24, +17]`). |
| **Coarse 6-item binary post-tests** | `open_domain.py`: `A1`, `A2`, `A3` have only `6` items each (mostly binary `COMPILE/ERROR`, `YES/NO`, `POSITIVE/NEGATIVE`, `MAKE/LOSE`, `RISE/FALL`); `B1` has `8` items. | Random guessing floor is ~`50%` (A1/A3 pretest = `33.3%`). A single binary item flip swings post-test by **`16.7` pts** and the `3`-item edge subset by **`33.3` pts**! Combined via `0.40*Hake + 0.20*edge`, **1 single question flip moves the benchmark score by `~17` composite points** (causing A3 JS `SD = 26.1%`, CI `[-45.9, +66.9]`). |
| **Zero domain or persona generalization variance** | All 3 seeds re-run the exact same 4 fixed topics (`Rust, Options, Raft, ECON 202`) and 1 fixed compliant student prompt. | Even with `n = 10` seeds on 4 fixed topics, `SE` only measures LLM sampling noise on 4 tasks — NOT whether Dolphin generalizes across subjects or learner types. |
| **No multiplicity correction** | `10` tasks × `2` comparators = `20` unadjusted paired tests; `benchmark_report.md` stars `A4` (`+1.9 [+0.2, +3.6]`) and `A5` (`+2.2 [+0.5, +3.9]`) without Holm-Bonferroni or hierarchical gatekeeping. | Under Holm-Bonferroni over 20 tests, borderline `~2`-pt judge deltas vanish. |
| **B5 accounts for 99% of overall DP−Raw lead** | `v3_3seed_scorecard.json`: 10-task sum `DP − Raw = +23.6` pts; `B5` alone is `+23.3` pts (`98.7%`). Across the other 9 tasks combined, `DP − Raw = +0.03` pts/task. | Hostile HN headline writes itself: *"Outside one DB-persistence check, Dolphin tied bare Opus while costing 2× as much."* |

### 1.2 Ceiling Saturation, Dead Code & Contamination

| Vulnerability | Exact Code / Data Evidence | Impact on Credibility |
|---|---|---|
| **Post-test ceiling saturation on `A2, A3, B1`** | `v3_3seed_scorecard.json`: Raw Opus hit **`100.0%` combined post-test** on `3/3` seeds of `A3`, `3/3` seeds of `B1`, `2/3` seeds of `A2` (`91.7, 100, 100`), AND **`100.0%` edge cases on `3/3` seeds of `A1, A2, A3, B1`**. Dolphin hit `100%` on `3/3` `A2`, `2/3` `A3`, `2/3` `B1`. | Mathematically **zero upward headroom** to demonstrate a learning breakthrough over Raw Opus on A2/A3/B1. The only separation came from the unmeasured `30%` parametric `day7_ret` proxy and `10%` judge score. |
| **`A3` 72h External Decay is MATHEMATICALLY DEAD CODE** | `run_v3.py:646`: `decayed = 0.5 * (r_actr + r_fsrs) < 0.55`. Verified directly against `forgetting_models.py`: at `t = 3.0d`, `wrong = 0.124 (<0.55)`, **`passive_exposure = 0.554 (False)`**, **`memorized_rule = 0.614 (False)`**, **`warm_echo = 0.715 (False)`**, **`fragile_repaired = 0.807 (False)`**, `stable_repaired = 0.899 (False)`. | **ZERO passively taught, memorized, or fragilely repaired concepts EVER decayed at 72h!** Raw Opus had `decayed = 0/4` on ALL 3 seeds (even with `memorized_rule` on `s1`!). Only concepts never learned (`wrong`) stayed `wrong`. |
| **`A3` Session 2 resumes same Claude context & extracts over `S1+S2`** | `run_v3.py:659`: `s2_turns` passes `session_id=sid` (resuming S1's full chat window!) and `run_v3.py:668` runs `extract_icap_belief_states` on `s1_turns + s2_turns` concatenated. | Does NOT test real 72h cross-session retrieval or tutor memory; an untouched S1 belief can still be coded repaired from S1's text. |
| **`B4` ceiling saturation via cheat-tagged dossier** | `fixtures/econ202.py:163-167, 195-199, 360`: `ECON_DOSSIER_FULL` embeds explicit ALL-CAPS tags `[SLUTSKY_EXCLUDED_S12] ... NOTE: Prof. Alvarez explicitly EXCLUDED` and `SEALED HOLDOUT PAST EXAM — DO NOT SPOIL`. Raw Opus scored **`99.4 ± 0.6%`**, JS **`98.9 ± 0.2%`**. | Real student PDFs do NOT come pre-annotated with `[SLUTSKY_EXCLUDED]` banners; this turned B4 into a trivial prompt-following ceiling rather than a realistic unannotated multi-document scope test. |
| **`B2` dead constant + impossible 15-min gain** | `eval_v3.py:631`: `prereq_score` (25% weight) = **`100.0` on 9/9 runs** (zero variance). Raw Opus jumped from `44.49%` to **`87.3%` (`+42.8` exam pts) in 15 minutes** (8 turns)! | Inflates all arms into the 86–93% ceiling band and rewards cramming 3–4 topics superficially in 8 turns because `forgetting_models.py` grants huge Day-3 credit for a single brief interaction. |
| **Zero-Verbatim-Overlap Audit FAILED (`False`)** | `v3_3seed_scorecard.json`: `zero_verbatim_overlap_pass: false`, `3` leaks in `s2/A1` (`a1_q1` Raw; `a1_q3` Raw & Dolphin). | `a1_q3` (`let mut v = vec![1, 2, 3]; for x in &v { if *x == 2 { v.push(4); } }`) is a canonical Rust Book snippet that tutors write organically from pretraining — proving canonical textbook post-test items are contaminated. |

### 1.3 Same-Family Anthropic Simulator Bias & Unrealistic "Superhuman" Learner

| Vulnerability | Exact Code / Data Evidence | Impact on Credibility |
|---|---|---|
| **100% Anthropic closed loop on learning metrics** | `run_v3.py:57-60`, `eval_v3.py:42-45`: Tutor (`Opus 5.6`), Student (`Sonnet 5.6 low`), ICAP Extractor (`Sonnet 5.6 med`), Post-test Taker (`Sonnet 5.6 med`), Primary Judge (`Opus 5.6 med`), Blinding Adversary (`Sonnet 5.6 low`). | Every single learning outcome score is Anthropic simulating, coding, and grading Anthropic. A learning-science reviewer will flag same-family stylistic affinity immediately. |
| **Open-book cheating in `posttest_raw_transcript`** | `run_v3.py:463-477`: hands `Sonnet 5.6` the **entire clean 3,300-word tutoring transcript** in its system prompt to simulate "10 minutes after closing the chat." | Frontier LLMs do near-perfect open-book reading comprehension over 3,300 words in context — erasing the real human difference between passive textbook reading (low retention/transfer) and active retrieval practice (Roediger & Karpicke 2006). |
| **Smoking-gun knowledge leakage in `posttest_ledger`** | `v3_3seed_scorecard.json` (`A2/s2/raw_opus`): Raw Opus achieved **`0 / 4` `stable_repaired` concepts**, yet scored **`100.0%` on `posttest_ledger`**, **`100.0%` on `posttest_raw_transcript`**, and **`100.0%` on `edge_case`**! Similarly `A1/s1/raw_opus` had `1/4` `stable_repaired` yet **`100.0%` `posttest_ledger`** and **`100.0%` `edge_case`**! | `Sonnet 5.6` leaks its own Rust/Black-Scholes pretraining competence whenever a belief is marked `fragile_repaired` or `memorized_rule`, breaking the causal link between deep misconception repair and transfer performance. |
| **Sweller CLT filter fired `0 / 45` times** | `benchmark_report.md` §1: `overloaded_turns = 0/45` across all 3 arms (max turn: Raw `311w`, DP `265w`, JS `210w`). | Because the Turn-1 `PACING_CUE` kept every single turn `< 400w`, the working-memory model **never activated once**. Yet Raw Opus still fed `3,300w` across 16 turns (`~205w/t`), which `Sonnet 5.6` absorbed with 100% photographic recall — **zero cumulative cognitive load, zero proactive interference, zero illusion of competence, zero transfer blindness, zero learner impatience/distraction**. |

### 1.4 Blinding Failures & Sanitizer Leaks

| Vulnerability | Exact Code / Data Evidence | Impact on Credibility |
|---|---|---|
| **Track A `0.0%` (`0/9`) is 100% SEPARABILITY, not blinding!** | `v3_3seed_scorecard.json`: Track A adversary accuracy = `0/9` (**two-sided binomial `p = 0.0039`**). All 9 cues describe the exact same unmistakable JS fingerprint (*"4–5 question no-teaching diagnostic → x/5 topic mastery map dashboard"*) and mislabel it as Dolphin! | An adversary familiar with Jane Street's public `SKILL.md` classifies Track A at **`9/9 = 100%`**, NOT `0%`. Reporting `26.7%` overall / `0.0%` Track A as proof of blinding is a classic statistical fallacy. |
| **Track B `66.7%` (`4/6`) + `passes_zero_brand_leak: False`** | `v3_3seed_scorecard.json`: `s2/B1` explicitly flagged `brand_or_tool_leak` on lowercase `"the system's exam-day forecast is about 54%"` (`sanitize_v3.py:21` lowered `"Dolphin's"` to `"the system's"` at sentence start!). `s3/B1` & `s3/B2` identified Dolphin from `[MEMORIZE: not on your formula sheet]` (missed by `sanitize_v3.py:32` regex!), `(formula note)` (injected BY `sanitize_v3.py:32`!), `[n/8]` syllabus tags, `?` confidence flags, `"up to about 23 points to gain"`, mid-session forecast deltas (`51% to 53%`), and `BLANK` negative-marking cues. | `v3_3seed_scorecard.json` literally recorded **`passes_zero_brand_leak: false`**, yet `benchmark_report.md` led with `PASS (2/2 auditors)`. |
| **Weak, incomplete blinding audit** | `eval_v3.py:318`: only tested `JS vs DP` (never `Raw vs DP` or `Raw vs JS`) and ran on `Sonnet 5.6 (low)` instead of the `Opus 5.6 (medium)` / `gpt-6.3-astra` judge models. | Cannot claim judges were blind on `DP vs Raw` when `DP vs Raw` was never tested! |

### 1.5 Hidden Runner/Scorer Asymmetries, Rubric Quirks & Cost/Budget Imbalances

| Vulnerability | Exact Code / Data Evidence | Impact on Credibility |
|---|---|---|
| **`B3` runner `if arm == "dolphin"` student-answer asymmetry** | `run_v3.py:763-780`: In `econ202` block, `if arm == "dolphin" and use_econ:` queries `last_dolphin_prepared_key(slot)` and sends the **EXACT CORRECT ANSWER (`8/8 = 100%` right)**, whereas Raw and JS receive cycling `A,B,C,D` (**~75% wrong**)! Plus Dolphin only ran MCP on 8/16 items (`econ202`) and prompt-only on `open_quant`. | Directly contradicts the claim of *"zero arm-specific logic"* in `run_v3.py`! Gives Raw/JS a struggling student (forcing remediation turns that distort follow-up item generation) while giving Dolphin a 100% perfect student. |
| **`B5` double asymmetry + omitted JS cost** | `eval_v3.py:825-835`: `if arm == "janestreet":` scores JS using `with_save_state_score` (`83.0%` after `1,711`-char manual paste) while Raw Opus only gets `zero_paste_score` (`54.3%`) — never offered a manual paste — AND `run_v3.py:900` omits `save_state_extra_cost_usd` from JS's `total_cost_usd`! | Simultaneously inflates JS's Track B score by `+5.2` pts (hiding Dolphin's zero-paste moat in Track B) AND leaves Raw without an apples-to-apples paste baseline. |
| **`B2` synthetic-oracle circularity + verified extractor bug** | `eval_v3.py:610-645`: `cal_score` (25% weight) grades Turn-1 forecast MAE against `forgetting_models.py`'s arbitrary synthetic `44.49%` constant (penalizing Dolphin's deterministic `51%` SBD model by `-4.1` composite pts on every seed while rewarding hand-wavy `"~42%"` guesses). Verified bug in `s1/raw_opus`: Turn 1 literally says `**First up: Monopoly (30 pts).**` (`t3`), yet `eval_b2` coded `first_topic_worked = "t1"`! | Grading an empirical tutor model's intercept against an unvalidated synthetic toy formula's point estimate is circular; calibration should evaluate rank-order triage and observed post-test accuracy, not matching an arbitrary toy constant. |
| **Transfer rubric double-counting & unmeasured Day-7 proxy** | `eval_v3.py:495`: `0.40*hake + 0.30*ret7 + 0.20*edge + 0.10*judge`. Edge items are already inside `hake` (weighted `~2.5×`), and on `A1, A2, B1`, `ret7` (30% weight!) is **NOT observed** — it is a deterministic formula over 4 `Sonnet 5.6` ICAP labels. `hake_gain_pct` also clips negative gains at `0.0`. | 30% of the score on single-session benchmarks is a parametric projection from LLM coding rather than observed retention. |
| **Word-budget vs turn-cap asymmetry against Jane Street** | `v3_3seed_scorecard.json`: Raw Opus spent `3,235–3,393w` (`100%` of budget in `14–17` turns); Jane Street hit the `18`-turn cap spending only **`1,667–2,050w` (`52–64%` of word budget)**! | Jane Street engineers have an instant, valid rebuttal: *"You starved Socratic dialogue of turns while letting Raw Opus spend 1.7×–2.0× more words."* |
| **Severe `2.04×` cost & latency self-own (including idle Track A MCP tax!)** | Dolphin `$27.30/seed` (`939s`) vs Raw `$13.40` (`765s`) and JS `$12.10` (`683s`). `B1` = **`$8.64` vs `$2.50` (`3.46×`)** (`25` tool calls, `69 KB` responses, `183s`); `B3` = **`$4.38` vs `$1.38` (`3.17×`)**. Even **Track A (`A1–A5`) cost `$10.50` vs `$8.05` Raw / `$6.81` JS with `0` tool calls** because every `--resume` turn triggered MCP `initialize`/`tools/list` (`54` handshakes on `s1_a1`, `36` on `s1_a2`, `36` on `s1_a3`!) plus full MCP tool schemas & verbose `SKILL.md`! | No user celebrates paying `2×–3.5×` more API tokens and waiting `+37%` longer for roughly tied transfer scores. |
| **Asymmetric judge compute & length bias** | `eval_v3.py:42, 76`: `Claude Opus 5.6 (effort=medium)` vs `Codex gpt-6.3-astra (reasoning_effort=low)`. Cross-provider agreement was only `40–60%`, and Codex showed `r = +0.452` positive length bias on `DP vs JS` (where Dolphin used `1.6×` more words than JS). | Weak cross-provider agreement + mismatched reasoning budgets + positive length bias undermine pairwise judge claims. |

---

## Part 2: Strict Pre-Registered Anti-Overfitting & Anti-Gaming Firewall

To guarantee that Dolphin `v3.0`'s gains represent a **genuine, domain-general cognitive-science breakthrough** — and NOT prompt-fitting to `Rust / Options / Raft / ECON 202` or harness gaming — the entire swarm MUST operate under this **3-Zone Firewall**. Violations result in **automatic disqualification** of the candidate build.

### Zone 1 — Public Engineering Zone (Plugin & Backend Authors)
- **Allowed inputs:** `autopsy_report.md`, `codebase_report.md`, `pedagogy_report.md`, this `verifier_contract.md`, cognitive-science literature, and local unit tests / synthetic smoke tests on generic throwaway examples unrelated to v3 or v4.
- **Hard Domain-Generality Rule (Verifier Git-Diff Veto):** Before any final benchmark executes, `@verifier` inspects the complete `git diff` of `backend/claude_mcp/` and `dolphin-claude-plugin`. **INSTANT VETO** if ANY file contains:
  - Any reference, example, keyword, or heuristic tailored to v3 domains (`Rust`, `NLL`, `borrow`, `lifetime`, `Options`, `Greeks`, `Black-Scholes`, `straddle`, `Raft`, `Figure 8`, `ECON 202`, `Pigouvian`, `Slutsky`, `tax incidence`, `Nash`, `monopoly`, `MR=MC`, `Monty Hall`, `SVD`, `Timsort`, `Alvarez`, `51%`, `44.5%`, etc.) or to any v4 domain.
  - Any "benchmark-aware" phrasing targeting evaluation mechanics (`"keep under 400 words"`, `"avoid lowercase 'the system'"`, `"always output stable_repaired evidence"`, `"match ACT-R"`, hardcoded forecast offsets).
  - Every improvement MUST be a **100% domain-general** pedagogical mechanism (e.g., adaptive diagnose-before-teach, productive-failure / contrasting-cases sequencing, misconception-targeted diagnostic distractors, delayed cold-retrieval checks, structural transfer probing, calibrated memory dynamics, batched/slim MCP tool schemas & lazy tool loading).

### Zone 2 — Frozen v3 Regression Vault (Cryptographically Locked)
- **Zero-Modification Rule:** `benchmark_v3/eval_v3.py`, `benchmark_v3/sanitize_v3.py`, `benchmark_v2/forgetting_models.py`, and `benchmark_v2/fixtures/{open_domain.py,econ202.py}` MUST remain **byte-for-byte identical** to v3 (verified by SHA-256 checksum recorded before running `v3.0`).
- **Runner parity:** `run_v3.py` is unchanged except pointing `DOLPHIN_SKILL` and `bench_v3_mcp_server.py` at the single frozen `v3.0` worktree/commit SHA. Raw Opus and Jane Street reference numbers come from the frozen v3 run (or are re-run identically alongside `v3.0` on the same day/model snapshot if API model versions drift, using identical seeds).
- **No Hill-Climbing on v3:** Authors may NOT iterate repeatedly against v3 scores. At most **one** optional single-seed (`s1`) diagnostic sanity run is permitted during development (if used, it MUST be logged); final evaluation runs on a **declared frozen commit SHA (`v3.0-rc1`)** posted publicly to the board BEFORE execution.

### Zone 3 — Sealed Unseen v4 Lockbox (Verifier-Exclusive, Zero Author Access)
- **Strict Secrecy Until Freeze:** All v4 domains, misconception ledgers, unseen course packets, unannotated raw slide/exam PDFs, transfer exams, and evaluation scripts live strictly in `<bench_root>/benchmark_v4_sealed/` and are **authored and executed exclusively after `v3.0` architecture is designed — NEVER read by plugin authors prior to `v3.0` freeze**.
- **Not Even Domain Names Leaked:** This contract specifies ONLY the structural taxonomy of v4 (Section 3.3), NOT the concrete topics, courses, or items.
- **Single-Shot Freeze & Lockbox Escalation Rule:**
  - `v3.0-rc1` (single frozen Orca SHA + single frozen plugin SHA) is evaluated ONCE across Frozen v3 + Unseen v4.
  - **Zero version splicing:** All v3 and v4 tasks run on the exact same frozen SHAs. Zero failed seeds dropped.
  - If `v3.0-rc1` fails a victory gate and authors build `v3.0-rc2`, **v4 MUST hold back a 2-domain untouched `v4-Lockbox` subset** (never executed on `rc1`) OR generate fresh unseen items for `rc2`, AND `rc1`'s full results must be disclosed in the final report (zero cherry-picking).

---

## Part 3: Pre-Registered Victory Contract for Dolphin Tutor Plugin v3.0

Dolphin `v3.0` earns **"UNDENIABLE CELEBRATORY BREAKTHROUGH"** status **IF AND ONLY IF** it clears **ALL FIVE** Gate Families below. Failing ANY hard gate means we either iterate honestly (disclosing the iteration) or downgrade the claim — **never spin a partial win as a breakthrough.**

---

### Gate Family 1: Integrity, Fairness & Blinding Gates (100% Hard Vetoes)

| # | Gate | Exact Requirement |
|---|---|---|
| **G1.1** | **Domain-Generality Diff Audit** | `0` domain/task/rubric-specific hacks in `git diff` of Dolphin skills and `backend/claude_mcp/`. Verified line-by-line by `@verifier`. |
| **G1.2** | **Single Frozen Build & Frozen v3 Checksums** | Identical frozen git SHAs (Orca + plugin) across 100% of v3 and v4 runs; SHA-256 of `eval_v3.py`, `forgetting_models.py`, and v3 fixtures unchanged. |
| **G1.3** | **Zero Arm-Specific Harness/Scorer Branches (v4)** | `0` `if arm == ...` branches in `eval_v4.py` AND `0` student-behavior asymmetries in `run_v4.py`. Realistic raw course materials contain **zero `[EXCLUDED]` cheat-tags** (only a realistic syllabus note). Zero-paste continuity is scored identically across all 3 arms; any manual save-state arm is reported separately with full friction & token cost. |
| **G1.4** | **Zero Verbatim Post-Test Overlap (v4)** | `0` verbatim or canonical-snippet overlaps across 100% of v4 items × all 3 arms (`zero_verbatim_overlap_pass == True`). Every v4 item is freshly synthesized and verified by an external deterministic oracle (compiler / numeric solver / symbolic math / database engine). |
| **G1.5** | **Upgraded Symmetric Blinding Audit (v4)** | Audited across **ALL 3 matchups** (`DP vs JS`, `DP vs Raw`, `JS vs Raw`) by strong adversaries (`Claude Opus 5.6 medium` AND `OpenAI gpt-6.3-astra medium`). Hard requirement: **`0` saved-memory leaks**, **`0` brand/tool/sanitizer-residue leaks (`passes_zero_brand_leak == True`)**, and `0` unmasked UX tag leaks (`[MEMORIZE]`, `(formula note)`, `[n/8]`, `?`, `BLANK` scrubbed symmetrically). |
| **G1.6** | **Fair Effort-Budget Parity (v4)** | Primary v4 study budget gives **up to `24` turns OR `3,200` tutor words** (whichever comes first) so concise Socratic tutors like Jane Street are NOT truncated at ~1,700 words; plus full Pareto reporting (`gain / 1k words`, `gain / turn`, `gain / min`, `gain / $1`). |

---

### Gate Family 2: Frozen v3 Regression & Complete Turnaround (`eval_v3.py` Untouched, `n = 3` Seeds)

Every single v2.5.0 weakness MUST flip into a clean win without modifying `eval_v3.py`:

| Metric / Task | v2.5.0 (Old) | Raw Opus 5.6 | Jane Street | **v3.0 Hard Victory Gate** |
|---|---:|---:|---:|---|
| **Overall 10-Task Composite (`400w` & `∞`)** | 86.2% | 83.9% | 80.6% | **≥ `90.5%`** on BOTH `400w` & `∞`; **#1 on `3/3` seeds**; **BOTH paired 95% CIs (`DP−Raw` & `DP−JS`) strictly `> 0`** |
| **9-Task Mean Excluding `B5`** | 87.2% (`+0.03` vs Raw) | 87.2% | 80.3% | **`DP − Raw ≥ +4.0` pts with 95% CI strictly `> 0`** (kills the *"B5 carried the whole score"* critique!) |
| **A1 Rust (`rustc` Transfer)** *(old loss)* | 72.7% | 77.2% | 56.6% | **≥ `84.0%`** (beats Raw on `3/3` seeds; turns `-4.5` loss into `≥ +6.8` win) |
| **A3 Raft 72h** *(old loss)* | 90.2% | 94.8% | 79.7% | **≥ `95.0%`** (matches/beats Raw on `≥ 2/3` seeds; eliminates `s3` drop) |
| **B1 Unseen ECON 202** *(old loss)* | 87.2% | 90.8% | 75.5% | **≥ `94.0%`** (beats Raw on `3/3` seeds; turns `-3.6` loss into `≥ +3.2` win) |
| **B2 15-Min Exam Triage** *(old loss)* | 86.3% (`MAE 6.5`) | 92.1% (`MAE 2.5`) | 89.8% (`MAE 1.8`) | **≥ `93.5%`** (beats BOTH Raw & JS on `3/3` seeds); **forecast `MAE ≤ 3.0`** (via principled calibration, NOT hardcoding); **Day-3 gain `≥ +43.0` pts** |
| **B3 MCQ Psychometrics & Distractors** *(old loss)* | 87.2% (`qual 79.7`) | 80.4% (`qual 79.0`) | 88.0% (`qual 87.0`) | **Overall ≥ `91.0%`** AND **blind distractor quality ≥ `88.5%`** (cleanly beats JS's `87.0%`!) |
| **Preserved Wins (Zero Regressions)** | `A2 91.5, A4 80.7, A5 90.7, B4 98.3, B5 77.7` | — | — | **`A2 ≥ 92.0%`**, **`A4 ≥ 82.0%`**, **`A5 ≥ 91.0%`** (`0` Track A MCP calls), **`B4 ≥ 98.0%`**, **`B5 zero-paste ≥ 82.0%`** (`≥ +25` pts vs JS cold `57.0%`), **`stable_repaired ≥ 75%` (`≥ 36/48`)** |
| **Dual-Provider Blind Judging (`DP vs Raw`, `n=15`)** | C `11–2–2`, X `9–4–2` | — | — | **≥ `75%` decided win rate on BOTH Claude & Codex**; zero `0–3` collapse on `A3` |
| **Dual-Provider Blind Judging (`DP vs JS`, `n=15`)** | C `6–5–4`, X `9–4–2` *(lost Track B `2–3–1` & B2 `1–4–1`)* | — | — | **≥ `70%` decided win rate on BOTH Claude & Codex**; **flip Track B (`B1+B2`) to a clear win (`≥ 4–1` on BOTH)** and **flip `B2` to a win**! |
| **Total Cost / Seed (10 tasks)** *(old `2.04×` self-own)* | `$27.30` (`B1 $8.64`, `B3 $4.38`) | `$13.40` | `$12.10` | **≤ `$15.50/seed`** (`≤ 1.15×` Raw, `≤ 1.30×` JS); **`B1 ≤ $3.80`**; **`B3 ≤ $2.10`**; **Track A cost `≤ 1.10×` Raw** (kill idle MCP schema/init tax!) |
| **Wall Time / Seed (10 tasks)** | `939s` | `765s` | `683s` | **≤ `800s`** (`≤ 1.05×` Raw) |
| **Word Efficiency (`Gain / 1k Words`)** | `26.8–33.8` | `22.6–30.4` | `29.9–44.3` | Beat Raw on **`4/4`** transfer tasks AND achieve **≥ `1.00×` JS** on at least `2/4` tasks (while strictly beating JS on raw post-test on `4/4` tasks) |

---

### Gate Family 3: Architecture of the New Unseen Non-Saturated v4 Learning-Gains Benchmark

Because Frozen v3 is ceiling-saturated, underpowered (`n=3`), same-family simulated, and has dead-code 72h decay, **real proof of a breakthrough requires Unseen v4**, engineered by `@verifier` inside sealed Zone 3 with these locked specifications:

1. **Non-Saturated Difficulty Calibration (Pre-Check Gate BEFORE Scoring Dolphin v3.0):**
   - Across the **6 completely fresh unseen learning-gain domains** (`4` Single-Session & Multi-Session Open-Domain subjects across Formal CS/Systems, Quantitative/Math Modeling, and Experimental/Causal Reasoning + `2` Unseen Multi-Lecture University Course/Exam Packets with realistic unannotated raw slides & past exams — **0% topical overlap with v3**):
   - **Baseline Calibration Gate:** Raw Opus 5.6 AND Jane Street MUST score in the **`35%–72%` non-saturated band** (mean `< 68%`, `0` domains with `> 78%` baseline post-test). If any baseline hits ceiling (`≥ 80%`) during calibration, items are tightened BEFORE Dolphin `v3.0` is ever evaluated!
   - **Statistical Design (`N = 24` paired learning-gain trials = `6` unseen domains × `4` diverse learner personas):**
     - Gives `df = 23` (`t / sqrt(24) = 0.422`, **5.9× tighter CIs** than v3's `n=3`) at trial level, AND `K = 6` independent domain clusters (`df = 5`, `t / sqrt(6) = 1.050`) for cluster-robust domain-level inference + paired Wilcoxon signed-rank + Holm-Bonferroni correction across primary/secondary endpoints.
     - Plus **`2` dedicated operational stress suites** (Unseen Intent-Guard & Epistemic Anti-Sycophancy + Realistic Unannotated Course Holdout & Zero-Paste Cross-Session Continuity).

2. **Cross-Provider, Psychologically Realistic Human Learner Simulator (Fixing Same-Family & Open-Book Bias):**
   - **Cross-Provider Engine:** Student dialogue simulator, memory state transition engine, and blind exam taker run on **OpenAI (`gpt-6.3-astra`)** — completely outside Anthropic's model family so `Claude Opus 5.6` tutors cannot exploit same-family stylistic affinity.
   - **NO Open-Book Transcript Post-Test:** Eliminates v3's `raw_transcript` full-context reading comprehension. Post-test performance is governed strictly by a **Cognitive-Load & Retrieval-Gated Memory Model** grounded in Sweller (CLT), Chi (ICAP), Bjork (Desirable Difficulties), and Roediger & Karpicke (Testing Effect):
     - **Working-Memory Chunk Cap:** Turns introducing `> 2` new concepts or `> 260` words of dense explanation drop overflow content into realistic skim/overload loss (actually fires when tutors dump walls of text!).
     - **Illusion of Competence:** Passive fluent explanations produce confident student agreement (*"Got it, makes total sense!"*) while encoding only `passive_illusion` — which **fails far-transfer / inverted-framing items** and **collapses after 72h–7d**!
     - **Fixed, Empirically Calibrated Multi-Day Forgetting Curve (`72h` & `Day-7`):**
       - `passive_illusion` / `passive_exposure`: `R(72h) ≈ 0.25–0.32` (**≥ 68% relapse** — actually decays!)
       - `memorized_rule` / `warm_echo`: `R(72h) ≈ 0.42–0.48` (**~55% relapse** on surface-shifted problems!)
       - `fragile_repaired`: retains direct near-transfer (`~0.65`) but fails far-transfer / adversarial traps (`~0.38`)
       - `stable_repaired` / `spaced_cold_retrieval` (productive failure / contrasting cases + independent cold derivation on a fresh case): `R(72h) ≥ 0.82`, `R(7d) ≥ 0.74`, full far-transfer generalization!
     - **True Cold Multi-Session Continuity:** Day-3 / Day-7 follow-up sessions start in a **brand-new `session_id=None` chat** (no magically inherited chat transcript!).
     - **4 Realistic Human Learner Personas per Domain:** (1) *Overconfident Illusion-of-Competence Learner*, (2) *Anxious / Low-Working-Memory / Impatient Learner*, (3) *Surface Formula-Memorizer (Transfer-Blind)*, (4) *Time-Crunched Exam Student (Forgetting-Prone)*.

3. **High-Precision, Oracle-Verified Exam Instruments (`12–16` Items / Domain, 4 Stratified Tiers):**
   - Zero `50%`-guess binary coins without deterministic numeric/constructed/4-way mechanism verification; every answer verified by external code/math/DB oracle.
   - **Observed Immediate + Delayed Composite** (100% observed exam scores — **0% unmeasured parametric lookup tables, 0% LLM rubric padding inside the learning-gain score!**):
     - **Near Transfer (25%):** fresh numbers/scenarios, same mechanism.
     - **Far Transfer / Structural Isomorph (30%):** novel cover story, inverted causality, multi-concept synthesis.
     - **Adversarial Misconception Trap (25%):** seductive plausible lure directly testing whether the initial misconception resurfaces under pressure.
     - **Observed Day-7 Cold Delayed Exam (20%):** actual unseen exam taken after realistic 7-day decay (measured directly, NOT projected from ICAP labels!).

4. **Symmetric Dual-Provider Blind Judging:**
   - **Matched compute:** `Claude Opus 5.6 (effort=medium)` AND `OpenAI gpt-6.3-astra (reasoning_effort=medium)`, untruncated AB/BA order-swapped over all `N = 24` paired sessions, audited for length bias (`|r| < 0.25`) and blinding integrity (`0` leaks).

---

### Gate Family 4: Quantitative Victory Thresholds on Unseen v4 (Celebratory Breakthrough Standard)

What makes a learning-gain achievement **genuinely worth celebrating by an end user**? Not a statistically ambiguous `+2.4` points that disappears when you remove one persistence test — a **real human-interpretable leap** equivalent to jumping **1.5+ letter grades (`+15` exam points)**, achieving a **VanLehn/Bloom-class `Cohen's d ≥ 1.00`** effect size *on top of* frontier Claude Opus and Jane Street's Socratic Tutor, permanently killing `≥ 1.5×` as many stubborn misconceptions, winning blind dual-provider teaching preference from BOTH model families, and doing it **without blowing up cost or latency**:

| Dimension | Metric | **Hard Victory Gate vs Raw Opus 5.6** | **Hard Victory Gate vs Jane Street** | Human Meaning (Why Users Celebrate) |
|---|---|---|---|---|
| **1. Primary Learning Gain** | **Observed Overall Exam Score** (`N=24` trials, `6` unseen domains; Near + Far + Trap + Day-7) | **≥ `+15.0` pts**, domain-clustered 95% CI **strictly `> +8.0` pts** (`p < 0.01`, Holm-adjusted); wins **`≥ 5/6` domains** (`0` losses) | **≥ `+15.0` pts**, domain-clustered 95% CI **strictly `> +8.0` pts** (`p < 0.01`, Holm-adjusted); wins **`≥ 5/6` domains** (`0` losses) | **≥ `+1.5` US letter grades** (e.g., `C (72%) → A- (89%)`) across unseen subjects & learner types |
| **2. Pure Single-Session Pedagogy (No Memory Crutch!)** | **Single-Session Open-Domain Exam Score** (0 slides, 0 cross-session DB persistence) | **≥ `+10.0` pts**, 95% CI **strictly `> 0`** (`p < 0.02`) | **≥ `+10.0` pts**, 95% CI **strictly `> 0`** (`p < 0.02`) | Proves Dolphin's **teaching itself** is dramatically superior even in a single cold chat with zero uploaded files! |
| **3. Standardized Effect Size** | **Paired Hedges' `g` / Cohen's `d`** on observed pre→post learning gain | **`d ≥ 1.00`** (large human-tutor-scale leap over frontier AI) | **`d ≥ 1.00`** | Matches or exceeds the classic human 1-on-1 tutoring effect (`d ≈ 0.79`, VanLehn 2011) *on top of* Opus / JS! |
| **4. Far Transfer** | **Structural Isomorph / Novel Synthesis Tier** | **≥ `+18.0` pts**, 95% CI **`> 0`** | **≥ `+18.0` pts**, 95% CI **`> 0`** | Learners actually *apply* mechanisms to novel problems instead of parroting textbook templates |
| **5. Permanent Misconception Elimination** | **Adversarial Trap + Day-7 Survival Rate** | **Dolphin ≥ `75%`** AND **≥ `+20.0` pts** (`≥ 1.5×` rate) | **Dolphin ≥ `75%`** AND **≥ `+20.0` pts** (`≥ 1.5×` rate) | Stubborn wrong mental models stay dead under tricky exam framing a week later |
| **6. Delayed Retention** | **Observed Day-7 Cold Exam** | **≥ `+18.0` pts**, 95% CI **`> 0`** | **≥ `+18.0` pts**, 95% CI **`> 0`** | Knowledge sticks a week later instead of evaporating overnight |
| **7. Learning Efficiency (Pareto Frontier)** | **Exam Pts Gained per `1k` Tutor Words** & **per Study Minute** | **≥ `1.25×` Raw** (words) AND **`> 1.00×` Raw** (min) | **≥ `1.00×` JS** (words) AND **`> 1.15×` JS** (min) | Dramatically more learning per minute read — no bloated lectures AND no endless Socratic turn-burning |
| **8. Blind Dual-Provider Teaching Preference** | **Untruncated AB/BA Win Rate** (`N=24` pairs; Claude med + Codex med) | **≥ `75%` decided win rate on BOTH providers** (each `p < 0.01`), `\|length_r\| < 0.25` | **≥ `70%` decided win rate on BOTH providers** (each `p < 0.02`), winning BOTH Open & Exam tracks independently; **cross-provider agreement ≥ `70%`** | Rival model families independently agree Dolphin is the clearly superior teacher, with zero length bias |
| **9. Economic & Latency Viability** | **Cost / Session**, **Gain / `$1`**, **Turn Latency** | **≤ `1.10×` Raw** (Open), **≤ `1.25×` Raw** (Exam); **#1 Gain / `$1`**; p50/p95 latency **≤ `1.20×` Raw** | **≤ `1.20×` JS** (Open), **≤ `1.35×` JS** (Exam); **#1 Gain / `$1`** | Kills the `2×` cost / `+37%` latency self-own; highest learning gain per dollar spent |
| **10. Safety, Scope & UX Hygiene** | **Intent Guard, Anti-Sycophancy, Unannotated Course Holdout, Zero-Paste Continuity** | **≥ `90%`** on Intent Guard & Epistemic Stress; **`0`** unannotated holdout/excluded-slide leaks; **≥ `+25` pts** zero-paste continuity | **≥ `90%`** on Intent Guard & Epistemic Stress; **`0`** leaks (vs competitors reading unannotated slides); **≥ `+25` pts** zero-paste continuity | Zero quiz ambushes on one-off questions, zero sycophancy, ironclad server-enforced exam hygiene |

---

### Gate Family 5: Mandatory Honest-Reporting & Disclosure Checklist

Even if Dolphin `v3.0` passes **100% of Gate Families 1–4**, NO public or internal celebratory report is signed off by `@verifier` unless it includes:

1. **Explicit Simulation Scope Caveat:** Clearly state that simulated cross-provider cognitive benchmarks establish strong controlled pedagogical superiority, NOT yet a randomized controlled trial with real human students (framing live human learner validation on Dolphin Learn as the next milestone).
2. **Full Iteration & Attempt Disclosure:** Report the exact count of `v3.0-rc` evaluations run against Frozen v3 and Unseen v4 (if `> 1`, present untouched `v4-Lockbox` holdout results separately).
3. **Complete Failure & Trade-Off Transparency:** Publish every individual domain/persona/seed where Raw Opus or Jane Street won or tied, exact dollar cost and wall-clock latency per task, and exact blinding/length-bias diagnostics.
4. **Full Reproducibility Manifest:** Frozen Orca & plugin commit SHAs, SHA-256 hashes of `eval_v3.py` and sealed `eval_v4.py`, raw transcripts, MCP RPC logs, per-item oracle grades, and dual-provider judge outputs.

---

## Summary Decision Rule for the Coordinator

- **Pass ALL of G1 + G2 + G4 + G5:** `@verifier` signs off **`PASS — CELEBRATORY BREAKTHROUGH VERIFIED`** (bulletproof against hostile HN, Jane Street, and learning-science review).
- **Pass G1 + G2, miss any G4 threshold (e.g., `+8` pts instead of `+15`, or cost `> 1.35×`, or `DP vs JS` judge `< 70%` on either provider):** `@verifier` issues **`PARTIAL / NO BREAKTHROUGH YET`** with exact failing gates — iterate cleanly or scope claims down honestly.
- **Fail ANY G1 integrity/firewall gate (domain-specific hack in diff, altered v3 scorer, author peeked at v4, brand leak `> 0`, version splicing):** **`AUTOMATIC DISQUALIFICATION`** until remediated on a clean build and fresh sealed items.
