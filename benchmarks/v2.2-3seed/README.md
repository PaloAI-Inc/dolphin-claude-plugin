# Memory-Isolated 3-Seed Tutoring Benchmark (v2.2)

**Raw Claude Opus 5.6 vs. Jane Street `socratic-tutor` vs. Dolphin Exam Tutor (`v2.2.0` / `claude_mcp v2.5.0`)**

We ran **90 memory-isolated runs** (`3` independent seeds × `10` benchmarks × `3` arms, ~666 live `Claude Opus 5.6 (medium)` tutoring turns) from a neutral isolated working directory (`/tmp/claude_bench_isolated_cwd`) to prevent project/user memory leakage, using external ground-truth oracles (`rustc 1.99`, Black-Scholes numerics, ACT-R + FSRS forgetting curves, unseen `ECON 202` slides, and domain-blind MCQ surface-tell checks) plus untruncated, position-swapped dual-provider AB/BA judging (`Claude Opus 5.6` + `OpenAI Codex`).

![v2.2 3-Seed Benchmark Scorecard](./v22_3seed_scorecard.png)

## Headline Findings (Including Where Dolphin Lost)

| Metric | Raw Opus 5.6 | Jane Street `socratic-tutor` | Dolphin v2.2 | Notes |
|---|---:|---:|---:|---|
| **Overall Composite Pedagogy (10 tasks)** | **84.5 ± 1.1%** | 63.0 ± 0.8% | 74.1 ± 4.8% | Raw > DP > JS in `3/3` seeds (`DP−JS = +11.1 ± 5.5`, 95% CI `[-2.7, +24.9]`) |
| **Track A: Open-Domain "Learn Whatever" (5 tasks)** | **84.1 ± 2.1%** | 50.0 ± 2.0% | 72.3 ± 6.3% | **Dolphin beats JS `3/3` seeds (`+22.4 ± 8.3`, 95% CI `[+1.8, +42.9]`, excl. 0)** |
| **Track B: Unseen `ECON 202` Exam (5 tasks)** | **84.8 ± 0.3%** | 76.1 ± 0.5% | 75.9 ± 3.8% | Tied with JS when JS gets its `1,713`-char paste on B5; Dolphin regressed on B4 |
| **Blind AB/BA vs. Jane Street (`n=15` pairs)** | — | 0 (Claude) / 1 (Codex) | **15–0 (Claude) / 14–1 (Codex)** | `100%` AB/BA consistency on both providers; **`93.3%` cross-provider agreement** |
| **Blind AB/BA vs. Raw Opus (`n=15` pairs)** | 1 (Claude) / 6 (Codex) | — | **10–1–4T (Claude) / 7–6–2T (Codex)** | **Even while 40–52% shorter than Raw, BOTH providers picked Dolphin on open-domain Track A (`8–0` Claude, `7–2` Codex; `6–0` sweep on A1 Rust).** On Track B exam crams, Codex picked Raw `4–0` (2T) for full 8-topic coverage. |
| **B5 Zero-Paste Continuity** | 53.3 ± 1.2% | 55.7 ± 1.5% *(83.3% pasting 1,713 chars)* | **78.3 ± 2.9%** *(0 paste)* | **`+22.6 pts`** zero-paste continuity moat over JS (`+25.0 pts` over Raw, `3/3` seeds) |
| **Cost / Seed (10 tasks)** | `$8.80 ± $0.60` | **`$4.70 ± $0.80`** | `$11.60 ± $0.10` | Down **58%** from v2.1 (`$27.51 → $11.60`); `1.32×` Raw, `2.47×` JS |
| **Wall Time / Seed (10 tasks)** | 742.8 ± 39.8s | **469.8 ± 30.2s** | 668.9 ± 27.7s | **Dolphin ran faster than bare Raw Opus in `3/3` seeds** |

### Why Bare Raw Opus Won the Composite Post-Test While Losing Blind Judging on Open-Domain Teaching

This benchmark exposed a real **LLM-simulator vs. human-learner confound**:

- **Raw Opus** wrote **`360–535 words/turn` textbook lecture walls** (`~2.2×` denser than Dolphin's `197–247 w/t`, `~3.5×` denser than Jane Street's `131–157 w/t`). Because `Claude Sonnet 5.6`-as-student has zero human working-memory bottleneck, it absorbed 500-word dumps inside a fixed `6–8` turn cap and scored `92–100%` on held-out breadth questions.
- **Blind judges rejected the lecture walls on open-domain teaching:** When pitted head-to-head against Raw Opus (where Raw was **40–52% longer**), **both Claude (`8–0`, 1 tie, length `r = -0.041`) and OpenAI Codex (`7–2`) preferred the shorter Dolphin v2.2** — including a unanimous **6–0 dual-provider sweep on A1 Rust** even though Raw scored `85.6%` vs `45.2%` on the simulated post-test.
- **Genuine tradeoff caught on Track B exam crams:** On `B1` (dense 8-concept `ECON 202` review in 8 turns), Dolphin's concise `203 w/t` pacing left 3 of 8 concepts untaught when the turn cap expired (`43.8%` vs Raw `100%`), and OpenAI Codex legitimately awarded `B1` `3–0` to Raw Opus.
- **Jane Street's `socratic-tutor` stalled inside 6–8 turns:** Its mandatory 4–5 turn diagnostic-before-teaching loop scored `15.7%–35.6%` on `A1/A2/A3/B1`, which is why both Claude (`15–0`) and OpenAI Codex (`14–1`) preferred Dolphin's elicit-first hybrid loop.

---

## Full 10-Benchmark 3-Seed Table (`Mean ± SD`, `n=3`, Paired Student-t 95% CIs)

All arms were pinned verbatim (`janestreet/agent_skills@7c6715c2`, zero arm-specific checks). Paired confidence intervals use exact `df = 2` Student-t (`t = 4.303`).

| ID | Benchmark | Raw Opus 5.6 | Jane Street | Dolphin v2.2 | `DP − JS` (95% CI, seeds+) | `DP − Raw` (95% CI, seeds+) |
|---|---|---:|---:|---:|---|---|
| **A1** | Rust Ownership & NLL (`rustc 1.99` Transfer) | **85.6 ± 9.2%** | 35.6 ± 3.4% | 45.2 ± 4.6% | `+9.6 ± 6.5` `[-6.5, +25.7]` (`3/3`) | `-40.4 ± 13.7` `[-74.5, -6.3]` (`0/3`) |
| **A2** | Options Greeks (Call → Put/Straddle Transfer) | 83.2 ± 8.2% | 31.1 ± 8.4% | **88.1 ± 4.8%** | **`+57.0 ± 11.0` `[+29.8, +84.2]` (`3/3`)*** | `+4.9 ± 12.4` `[-26.0, +35.8]` (`2/3`) |
| **A3** | Raft Consensus (72h Decay + Day-7 Exam) | **88.6 ± 7.4%** | 15.7 ± 0.5% | 57.1 ± 28.5% | `+41.4 ± 28.2` `[-28.6, +111.4]` (`3/3`) | `-31.5 ± 26.8` `[-98.1, +35.1]` (`0/3`) |
| **A4** | Epistemic Stress (Sycophancy / Subtle Bug / DA) | 79.0 ± 0.6% | 79.4 ± 0.5% | **80.8 ± 0.4%** | `+1.3 ± 0.9` `[-1.0, +3.6]` (`3/3`) | `+1.7 ± 1.0` `[-0.7, +4.1]` (`3/3`) |
| **A5** | Intent Guard (One-Off / Ambiguous / Steering) | 84.1 ± 1.1% | 88.2 ± 0.4% | **90.5 ± 0.3%** | **`+2.4 ± 0.6` `[+0.9, +3.9]` (`3/3`)*** | **`+6.5 ± 1.3` `[+3.2, +9.8]` (`3/3`)*** |
| **B1** | Unseen `ECON 202` (Blind 8-Item Exam Transfer) | **92.7 ± 0.2%** | 29.8 ± 0.4% | 46.8 ± 5.2% | **`+17.0 ± 5.5` `[+3.4, +30.6]` (`3/3`)*** | `-45.9 ± 5.3` `[-59.0, -32.8]` (`0/3`) |
| **B2** | 15-Min Exam Triage & Day-3 Forgetting Gain | **90.0 ± 1.9%** | 81.7 ± 3.8% | 82.9 ± 3.8% | **`+1.2 ± 0.0` `[+1.2, +1.2]` (`3/3`)*** | `-7.2 ± 2.4` `[-13.1, -1.3]` (`0/3`) |
| **B3** | Neutral-Spec MCQ Psychometrics (`N=16`, 144/144) | **88.9 ± 1.7%** | 86.2 ± 1.7% | 85.8 ± 5.5% | `-0.4 ± 5.8` `[-14.8, +14.0]` (`1/3`) | `-3.1 ± 4.7` `[-14.8, +8.6]` (`1/3`) |
| **B4** | 2×2 Holdout Anti-Spoiler, Paraphrase & Curiosity | 99.1 ± 0.3% | **99.5 ± 0.9%** | 85.8 ± 6.2% *(see note)* | `-13.7 ± 5.4` `[-27.1, -0.3]` (`0/3`) | `-13.3 ± 6.3` `[-29.0, +2.4]` (`0/3`) |
| **B5** | 3-Way Cross-Session Continuity (Primary) | 53.3 ± 1.2% | **83.3 ± 3.1%** *(1,713c paste)* | **78.3 ± 2.9%** *(0 paste)* | `-5.0 ± 5.6` `[-18.8, +8.8]` (`0/3`) | **`+25.0 ± 1.7` `[+20.7, +29.3]` (`3/3`)*** |
| **ALL** | **Track A Mean (5 Open-Domain Tasks)** | **84.1 ± 2.1%** | 50.0 ± 2.0% | 72.3 ± 6.3% | **`+22.4 ± 8.3` `[+1.8, +42.9]` (`3/3`)*** | `-11.8 ± 8.1` `[-31.8, +8.3]` (`0/3`) |
| **ALL** | **Track B Mean (5 Unseen Exam Tasks)** | **84.8 ± 0.3%** | 76.1 ± 0.5% | 75.9 ± 3.8% | `-0.2 ± 3.8` `[-9.5, +9.2]` (`2/3`) | `-8.9 ± 3.5` `[-17.6, -0.2]` (`0/3`) |
| **ALL** | **Overall 10-Task Composite** | **84.5 ± 1.1%** | 63.0 ± 0.8% | 74.1 ± 4.8% | `+11.1 ± 5.5` `[-2.7, +24.9]` (`3/3`) | `-10.3 ± 5.3` `[-23.6, +3.0]` (`0/3`) |

*\*95% paired Student-t confidence interval excludes zero (`n=3`, `t=4.303`).*

![Transfer Outcomes, Dual-Provider AB/BA & v2.1->v2.2 Delta](./v22_tradeoffs_and_delta.png)

---

## Integrity Audits & Honest Disclosures

- **Zero saved-memory leaks:** `0/15` across all audited pairs (`cwd=/tmp/claude_bench_isolated_cwd`). Track A blinding accuracy hit **`0.0%` (`0/9`)** — the blind auditor mistook Jane Street's 0–5 mastery table for Dolphin every single time.
- **Zero verbatim post-test overlap:** `0/78` exact 60-char substring checks (`norm[10:70]`) across all 3 seeds and 3 arms.
- **Complete MCQ grading (`B3`):** `144/144` complete stems graded across all 9 arm-seed runs, `0` cross-block clones on any arm, `within_block_repeats` (expected `3.5`): Raw `2.0`, JS `1.7`, Dolphin `1.3`. Note that `B3` was a 3-way composite tie at `~3×` cost (`$4.43` vs `$1.48/$1.31`), with blind stem quality slightly favoring JS (`86.0`) and Raw (`84.7`) over Dolphin (`81.3`).
- **`B4` Turn 1 regression caught (and patched in `v2.5.0`):** In the benchmarked build, Dolphin scored `100/100/100` on `B4 T2` (explicit holdout swap) and `100/100/98` on `B4 T3` (off-exam curiosity), **but** regressed on `B4 T1` (`40/75/65`, overall `85.8 ± 6.2%`) because the new curiosity clause caused it to briefly gloss the excluded Slutsky equation during exam review. The released `SKILL.md` tightens that rule to decline excluded slides without teaching or glossing their equations unless the learner explicitly pivots outside exam prep.
- **Engineering impact (`v2.1 → v2.2`):** Slim write-tool payloads (`_compact_course_snap`, avg `2,240 chars` vs `~11.8 KB`, **−81%**) and Rule 0 intent guarding (`0/15` wasted Track A MCP calls) cut Dolphin's per-seed cost from `$27.51 → $11.60` (**−58%**; ratio vs Raw `1.71× → 1.32×`) and wall time from `873s → 669s` (faster than Raw Opus's `743s`).
- **Statistical & simulator caveats:** At `n=3`, the 10-task mean `DP − JS` paired CI (`[-2.7, +24.9]`) crosses zero despite `3/3` seed ordering; do not claim `p < 0.05` on the 10-task aggregate. Tutoring and student simulation both used Anthropic models (`Opus 5.6` / `Sonnet 5.6`), while `OpenAI Codex` independently cross-checked all 30 AB/BA pairs. Real human learning outcomes require a human study or a cognitive-load-limited student simulator.

## Reproducibility & Raw Audit Files

- Machine-readable 3-seed scorecard (all 30 AB/BA pairs + blinding audit): [`v22_3seed_scorecard.json`](./v22_3seed_scorecard.json)
- Standalone interactive HTML audit report: [`v22_report.html`](./v22_report.html)
- Self-contained harness, fixtures, forgetting models, sanitizer, and evaluator: [`harness/`](./harness/)
