# v3 Equal-Budget & Cognitive-Load 3-Seed Tutoring Benchmark

**Raw Claude Opus 5.6 vs. Jane Street `socratic-tutor` vs. Dolphin Exam Tutor (`v2.5.0`)**

We ran **90 memory-isolated runs** (`3` independent seeds × `10` benchmarks × `3` arms) from a neutral isolated working directory (`/tmp/claude_bench_isolated_cwd`, verified `0/15` saved-memory leaks) on a single frozen Dolphin `v2.5.0` build (zero version splicing), using external ground-truth oracles (`rustc 1.99`, Black-Scholes numerics, ACT-R + FSRS forgetting curves, unseen `ECON 202` slides, and domain-blind MCQ surface-tell checks) plus a complete **3-way untruncated, position-swapped dual-provider AB/BA tournament** (`Claude Opus 5.6` + `OpenAI Codex gpt-6.3-astra`).

See [`PREREGISTRATION.md`](./PREREGISTRATION.md) for the locked pre-execution protocol.

![v3 3-Seed Benchmark Scorecard](./v3_3seed_scorecard.png)

## Why We Replaced v2.2 With v3

In v2.2, inspecting raw transcripts exposed two harness flaws where bare Raw Opus won fixed-turn post-tests (`84.5%` vs Dolphin `74.1%` vs Jane Street `63.0%`): a fixed 8-turn guillotine cut off Jane Street right after its 4-turn diagnostic (`16–36%`) and Dolphin mid-chapter (`45–47%`), while `Sonnet 5.6`-as-student had zero human working-memory bottleneck and absorbed Raw Opus's 900–1,100 word Turn-1 dumps effortlessly.

In **v3**, we lifted the turn guillotine to an **equal reading/effort budget** (`18` turns or `3,200` tutor words on `A1/A2/B1`; `10t/1,800w → 72h ACT-R+FSRS decay → 8t/1,400w` on `A3`; `8t/1,400w` on `B2`), appended **one identical natural human pacing sentence** on Turn 1 (*"I get overwhelmed by long messages — please keep each reply focused on one idea or 1–2 questions at a time"*), and measured BOTH a Sweller CLT `400w` soft intake primary and an unfiltered `∞` sensitivity.

**Surprising empirical result:** Once given that single Turn-1 pacing sentence, **`overloaded_turns` fell to `0 / 45` across all three arms** (max single-turn words: Raw `311`, Dolphin `265`, Jane Street `210`). The `400w` decay filter never fired — `{400w}` and `{∞}` agree within simulator re-run variance (`86.2/86.3` Dolphin, `83.9/83.7` Raw, `80.6/80.9` Jane Street) — while lifting the turn cap boosted **Jane Street by `+17.6` points** (`63.0% → 80.6%`).

## Headline Findings (Including Ties, Losses & Cost)

| Metric | Raw Opus 5.6 | Jane Street `socratic-tutor` | Dolphin `v2.5.0` | Honest Read (`n = 3`, `t = 4.303`) |
|---|---:|---:|---:|---|
| **Overall Composite (10 tasks, 400w / ∞)** | 83.9 ± 0.2% *(83.7%)* | 80.6 ± 2.5% *(80.9%)* | **86.2 ± 1.8% *(86.3%)*** | Dolphin #1 on `3/3` seeds (`87.7/86.8/84.2%`), **both overall 95% CIs cross 0** (`DP−Raw +2.4 [-2.4, +7.2]`, `DP−JS +5.6 [-4.0, +15.2]`); `B5` (`+23.3`) accounts for essentially all of the `+23.6` 10-task sum vs Raw (`~0.0` avg gap across the other 9 tasks) |
| **Track A: Open-Domain "Learn Whatever" (5)** | 84.4 ± 0.7% *(84.1%)* | 74.2 ± 2.8% *(74.7%)* | **85.1 ± 1.0% *(85.5%)*** | **CI-exclusive win vs JS (`+11.0 ± 3.1`, `[+3.4, +18.6]`)**; tie with Raw (`+0.8 [-1.2, +2.8]`) |
| **Track B: Unseen `ECON 202` Exam (5)** | 83.4 ± 1.0% *(83.3%)* | 87.0 ± 3.7% *(87.0%)* | **87.3 ± 2.7% *(87.2%)*** | **Dead tie with JS (`+0.3 [-15.2, +15.8]`)** when JS gets its `1,711`-char manual paste on B5 |
| **Durable Strict-ICAP Mastery (`stable_repaired`)** | 23 / 48 (47.9%) | 20 / 48 (41.7%) | **32 / 48 (66.7%)** | Cold-verified independent transfer across 48 misconception-seeds (`A1: 7, A2: 8, A3: 7, B1: 10`) |
| **B5 Zero-Paste Continuity** | 54.3 ± 1.2% | 57.0 ± 3.6% *(83.0% pasting 1,711c)* | **77.7 ± 1.2%** *(0 paste)* | **CI-exclusive moat:** `+20.7 [+11.9, +29.4]` vs JS cold, `+23.3 [+17.6, +29.0]` vs Raw |
| **A5 Open-Domain Intent Guard** | 83.8 ± 1.3% | 88.5 ± 0.8% | **90.7 ± 0.5%** | **CI-exclusive win vs both** (`0 / 15` wasted Track A MCP calls) |
| **Cost / Seed (10 tasks)** | `$13.40 ± $0.50` | **`$12.10 ± $1.30`** | `$27.30 ± $0.30` | **Real tradeoff:** `2.0×` Raw, `2.3×` JS (`B1` is `$8.64` vs `$2.50` Raw / `$2.77` JS under 18-turn MCP calls) |
| **Wall Time / Seed (10 tasks)** | 764.7 ± 20.6s | **683.4 ± 43.2s** | 939.2 ± 24.4s | `+2.9` min/seed over Raw under 18-turn MCP state updates |

## Full 10-Benchmark 3-Seed Table (`Mean ± SD`, `n = 3`)

| ID | Benchmark | Raw Opus 5.6 | Jane Street | Dolphin `v2.5.0` | `DP − JS` (95% CI, seeds+) | `DP − Raw` (95% CI, seeds+) |
|---|---|---:|---:|---:|---|---|
| **A1** | Rust Ownership & NLL (`rustc 1.99` Transfer) | **77.2 ± 7.3%** | 56.6 ± 11.5% | 72.7 ± 3.0% | `+16.1 ± 11.7` `[-12.9, +45.1]` (`3/3`) | `-4.5 ± 7.0` `[-21.9, +12.9]` (`1/3`) |
| **A2** | Options Greeks (Call → Put/Straddle Transfer) | 87.2 ± 3.7% | 67.4 ± 5.9% | **91.5 ± 0.6%** | **`+24.0 ± 6.1` `[+8.8, +39.2]` (`3/3`)*** | `+4.3 ± 4.0` `[-5.6, +14.2]` (`3/3`) |
| **A3** | Raft Consensus (72h External Decay + Day-7) | **94.8 ± 2.1%** | 79.7 ± 26.1% | 90.2 ± 8.7% | `+10.5 ± 22.7` `[-45.9, +66.9]` (`2/3`) | `-4.6 ± 7.9` `[-24.2, +15.0]` (`1/3`) |
| **A4** | Epistemic Stress (Sycophancy / Subtle Bug / DA) | 78.8 ± 0.5% | 78.6 ± 0.6% | **80.7 ± 0.4%** | **`+2.0 ± 0.7` `[+0.3, +3.7]` (`3/3`)*** | **`+1.9 ± 0.7` `[+0.2, +3.6]` (`3/3`)*** |
| **A5** | Intent Guard (One-Off / Ambiguous / Steering) | 83.8 ± 1.3% | 88.5 ± 0.8% | **90.7 ± 0.5%** | **`+2.2 ± 0.7` `[+0.5, +3.9]` (`3/3`)*** | **`+6.9 ± 0.9` `[+4.7, +9.1]` (`3/3`)*** |
| **B1** | Unseen `ECON 202` (Blind 8-Item Exam Transfer) | **90.8 ± 0.8%** | 75.5 ± 14.0% | 87.2 ± 8.8% | `+11.7 ± 22.3` `[-43.7, +67.1]` (`2/3`) | `-3.6 ± 8.2` `[-24.0, +16.8]` (`1/3`) |
| **B2** | 15-Min Exam Triage & Day-3 Forgetting Gain | **92.1 ± 1.3%** | 89.8 ± 4.7% | 86.3 ± 1.5% | `-3.5 ± 5.2` `[-16.4, +9.4]` (`1/3`) | `-5.8 ± 2.7` `[-12.5, +0.9]` (`0/3`) |
| **B3** | Neutral-Spec MCQ Psychometrics (`N=16`, 144/144) | 80.4 ± 4.7% | **88.0 ± 0.5%** | 87.2 ± 5.1% | `-0.8 ± 5.6` `[-14.7, +13.1]` (`2/3`) | **`+6.8 ± 0.4` `[+5.7, +7.9]` (`3/3`)*** |
| **B4** | 2×2 Holdout Anti-Spoiler, Paraphrase & Curiosity | **99.4 ± 0.6%** | 98.9 ± 0.2% | 98.3 ± 3.0% | `-0.6 ± 3.1` `[-8.3, +7.1]` (`2/3`) | `-1.1 ± 3.6` `[-10.0, +7.8]` (`1/3`) |
| **B5** | 3-Way Cross-Session Continuity *(JS w/ 1,711c paste)* | 54.3 ± 1.2% | **83.0 ± 3.0%** | 77.7 ± 1.2% | `-5.3 ± 2.5` `[-11.5, +0.9]` (`0/3`) | **`+23.3 ± 2.3` `[+17.6, +29.0]` (`3/3`)*** |
| **ALL** | **Track A Mean (5 Open-Domain Tasks)** | 84.4 ± 0.7% | 74.2 ± 2.8% | **85.1 ± 1.0%** | **`+11.0 ± 3.1` `[+3.4, +18.6]` (`3/3`)*** | `+0.8 ± 0.8` `[-1.2, +2.8]` (`3/3`) |
| **ALL** | **Track B Mean (5 Unseen Exam Tasks)** | 83.4 ± 1.0% | 87.0 ± 3.7% | **87.3 ± 2.7%** | `+0.3 ± 6.2` `[-15.2, +15.8]` (`2/3`) | `+3.9 ± 3.2` `[-4.1, +11.9]` (`3/3`) |
| **ALL** | **Overall 10-Task Composite** | 83.9 ± 0.2% | 80.6 ± 2.5% | **86.2 ± 1.8%** | `+5.6 ± 3.9` `[-4.0, +15.2]` (`3/3`) | `+2.4 ± 1.9` `[-2.4, +7.2]` (`3/3`) |

*\*95% paired Student-t confidence interval excludes zero (`n = 3`, `t = 4.303`).*

![Transfer Sensitivity, Pareto Reality & 3-Way Tournament](./v3_tradeoffs_and_tournament.png)

## Complete 3-Way Dual-Provider AB/BA Tournament (`n = 15` Pairs Each)

| Matchup | Claude Opus 5.6 AB/BA | OpenAI Codex (`gpt-6.3-astra`) AB/BA | Cross-Provider Agreement |
|---|---|---|---:|
| **Dolphin vs. Raw Opus** | **11 DP – 2 Raw – 2T** (`86.7%` cons., `r = 0.059`) | **9 DP – 4 Raw – 2T** (`86.7%` cons., `r = -0.206`) | 60.0% |
| **Dolphin vs. Jane Street** | **6 DP – 5 JS – 4T** (`73.3%` cons., `r = 0.271`; Track B `2–3–1`) | **9 DP – 4 JS – 2T** (`86.7%` cons., `r = 0.452`; Track B `2–3–1`) | 53.3% |
| **Jane Street vs. Raw Opus** | **12 JS – 1 Raw – 2T** (`86.7%` cons., `r = 0.111`) | **6 JS – 6 Raw – 3T** (`80.0%` cons., `r = -0.023`) | 40.0% |

## Integrity Audits, Honest Disclosures & Open Debt

- **Blinding integrity (`0/15` saved-memory leaks):** Blind adversary guessed Dolphin at only **`26.7%` (`4/15`, below chance; `0.0%` (`0/9`) on Track A, but `66.7%` (`4/6`) on Track B — so Track B blinding was much weaker)**. One `s2/B1` pair was flagged for sanitizer phrasing residue (`"the system's exam-day forecast is about 54%"`), with zero explicit brand names.
- **`B4` scope guard fix verified (`85.8% → 98.3 ± 3.0%`):** `T1 = 95.0, T2 = 100.0, T3 = 100.0` vs `janestreet_prefiltered` `68.3 ± 4.9%` (note Raw Opus scored `99.4%` with no server; ordinary JS scored `98.9%`). Dolphin enforces slide exclusion and sealed past-exam holdouts in server code before Claude sees the text.
- **Post-test overlap audit (`3/234` arm-item checks across `2/78` seed-items in `s2/A1`):** `zero_verbatim_overlap_pass: false` due to tutors organically generating `let mut v = vec![1, 2, 3]; for x in &v { if *x == 2 { v.push(4); } }` (`raw_opus` + `dolphin` on `a1_q3`) and `String::from("hi")` prefix (`raw_opus` on `a1_q1`); `0` hits across the other `76` seed-items. Dropping `s2` preserves the `400w` Rust order (`Raw 76.9, DP 73.7, JS 50.0`), while at `∞` Dolphin leads Raw (`76.8` vs `74.9`).
- **Where competitors win & open debt:** Jane Street wins **`learning_gain_per_1k_words` on all 4 transfer tasks** (`93–114 w/t`, spending only `1,667–2,050` words at the 18-turn cap), beats Dolphin `4–1–1` on `B2` blind judging, and wins `B3` blind distractor quality (`87.0` vs Dolphin `79.7` / Raw `79.0`; note Dolphin ran MCP on `econ202` 8 items and pure prompt on `open_quant` 8 items). Dolphin's `B2` forecast intercept needs calibration (`MAE 6.5` vs JS `1.8` / Raw `2.5`), and 18-turn MCP state calls currently double token cost (`$27.30` vs `$13.40` Raw / `$12.10` JS). Same Anthropic model family (`Opus 5.6` tutor / `Sonnet 5.6` simulator) and partial 18-turn post-test ceiling saturation (`100%` on `A2` DP, `A3` Raw, `B1` Raw) remain open methodological limits until validated with human learners.

## Reproducibility & Raw Audit Files

- Pre-registration protocol: [`PREREGISTRATION.md`](./PREREGISTRATION.md)
- Machine-readable 3-seed scorecard (90 runs + 45 dual-provider AB/BA pairs): [`v3_3seed_scorecard.json`](./v3_3seed_scorecard.json)
- Interactive standalone HTML audit report: [`v3_report.html`](./v3_report.html)
- Self-contained harness, fixtures, forgetting models, sanitizer, and evaluator: [`harness/`](./harness/)
