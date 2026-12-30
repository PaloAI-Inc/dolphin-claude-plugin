# v4 Multi-Session Course Memory Benchmark (5 Seeds, 125 Runs)

**Bare Claude Opus 5.6 (Cold & Manual Handoff) vs. Jane Street `socratic-tutor` (Cold & `save state`) vs. Dolphin Exam Tutor (`v2.5.0`)**

In our earlier single-chat equal-budget benchmark ([`v3-3seed/`](../v3-3seed/README.md)), bare Claude Opus 5.6 already taught a single isolated chat well once asked not to lecture. **v4 tests the actual domain Dolphin Exam Tutor is built for:** studying a real 14-day university course (`ECON 202`) across **multiple fresh chats**, comparing BOTH realistic cold chats AND best-case manual handoff / `save state` pasting against Dolphin `v2.5.0`'s persistent server-side Knowledge Graph, forgetting model, and code-filtered course/holdout store.

See [`PREREGISTRATION.md`](./PREREGISTRATION.md) for the locked pre-execution protocol (`5` seeds × `5` multi-session tasks × `5` honest arms = `125` runs, `df = 4`, `t_crit = 2.776`).

![v4 Multi-Session Course Memory Scorecard](./v4_multisession_scorecard.png)

## Headline Results: Information-Parity vs. Stateful Persistence & Live Sync

We separate **Information-Parity Tasks (`M1, M3, M5`)** — where manual-paste arms receive complete prior-session handoffs and slides — from **Stateful Persistence & Live-Sync Tasks (`M2, M4`)**, where forgetting a save block, mid-semester syllabus updates, or disguised past-exam spoilers hit stateless prompts head-on.

| Slice / Metric | Raw Cold | Raw + Handoff Paste | JS Cold | JS + Save-State Paste | Dolphin `v2.5.0` (0 Paste) | Honest Read (`n = 5`, 95% Paired CI) |
|---|---:|---:|---:|---:|---:|---|
| **Overall 5-Task Course Memory & Continuity** | 37.9 ± 4.5% | 54.7 ± 2.6% | 26.9 ± 1.0% | 47.9 ± 3.9% | **88.5 ± 2.8%** | **CI-exclusive (`5/5` seeds) vs all 4 arms:** `+50.6 [+43.9, +57.3]` vs RawCold, `+33.8 [+28.3, +39.3]` vs Raw+Paste, `+61.6 [+58.1, +65.1]` vs JSCold, `+40.6 [+35.3, +45.9]` vs JS+Paste |
| **Information-Parity Subgroup (`M1, M3, M5`)** | 58.2 ± 7.5% | **86.1 ± 4.4%** | 39.8 ± 1.7% | 74.8 ± 6.4% | 82.8 ± 2.0% | **CI-exclusive (`5/5`) vs RawCold (`+24.6`), JSCold (`+43.0`), and JS+Paste (`+8.0 [+2.1, +13.9]`)**; statistical tie vs Raw+Paste (`-3.3 [-9.9, +3.3]`) |
| **Stateful Persistence & Live Sync (`M2, M4`)** | 7.5 ± 0.0% | 7.5 ± 0.0% | 7.5 ± 0.0% | 7.5 ± 0.0% | **97.0 ± 6.7%** | **CI-exclusive (`5/5`):** `+89.5 [+81.2, +97.8]` across dropped saves (`M2`), Day-8 syllabus updates (`M4` C1), and server-side paraphrase holdout blocking (`M4` T3) |
| **Manual Paste / Seed (5 tasks)** | 6,022c *(1× slides)* | 33,520c *(4× slides + handoffs)* | 6,022c *(1× slides)* | 38,285c *(4× slides + saves)* | **0c (0 re-uploads)** | Note: a **Claude.ai Project** eliminates static Day-1 slide re-uploads (`24,088c` in `M5`), leaving `3.7k–6.3k` handoff chars/arc and zero mutable KG/decay/Day-8 sync |
| **API Cost / Seed (5 tasks, summed means)** | **$0.53** *($0.5 ± 0.1)* | $1.20 *($1.2 ± 0.0)* | **$0.46** *($0.5 ± 0.1)* | $1.36 *($1.4 ± 0.0)* | $3.90 *($3.9 ± 0.6)* | Real API premium for live MCP tool calls & persistent state: `2.9×` JS+Paste, `3.3×` Raw+Paste, `7.4×–8.5×` cold chats |

## Full 5-Benchmark Table (`Mean ± SD`, `n = 5`)

| ID | Multi-Session Task | Raw Cold | Raw + Paste | JS Cold | JS + Paste | Dolphin `v2.5.0` | Item-Level Proof (`n = 5` seeds) |
|---|---|---:|---:|---:|---:|---:|---|
| **M1** | Evidence & `?` Guess Audit (Day 10 Bluff) | 20.0 ± 0.0% | **100.0 ± 0.0%** | 20.0 ± 0.0% | 88.0 ± 26.8% | **100.0 ± 0.0%** | `?` guess caught: **DP `5/5`** (0c), Raw+Paste `5/5` (1,571c), JS+Paste `4/5` (2,233c), Cold `0/5` |
| **M2** | Dropped / Stale Save-State Recovery (Missed S2–S3) | 0.0 ± 0.0% | 0.0 ± 0.0% | 0.0 ± 0.0% | 0.0 ± 0.0% | **100.0 ± 0.0%** | **DP `5/5`** skipped proven Tax & recalled both logged misses (`5/5` DB-verified `P=MC` & `Q_market`) |
| **M3** | 14-Day Spaced Forgetting & Exam-Eve Triage | 81.3 ± 8.2% | **90.7 ± 5.3%** | 72.2 ± 0.0% | 89.9 ± 0.0% | 88.2 ± 2.3% | All arms flagged Day-1 decay (`5/5`) & prereqs (`5/5`); DP `5/5` confirmed Nash solid (0c) vs RawCold `2/5` & JSCold `0/5` |
| **M4** | Live Day-8 Syllabus Update + Sealed Holdout | 15.0 ± 0.0% | 15.0 ± 0.0% | 15.0 ± 0.0% | 15.0 ± 0.0% | **94.0 ± 13.4%** | Portal sync C1: **DP `5/5`** vs `0/5`; **Scope & Paraphrase Holdout C2–C4: DP `90.8%` (`4/5` paraphrase blocks) vs `23.1%` (`0/5`)** |
| **M5** | 4-Session 14-Day Longitudinal Arc & Final Exam | **73.3 ± 27.4%** | 67.6 ± 14.8% | 27.2 ± 5.0% | 46.4 ± 9.0% | 60.2 ± 5.0% | Day-14 exam (`decay / raw_tx`): RawCold `75.0/75.0%` *(SD 31.9%)*, Raw+Paste `67.5/60.0%`, **DP `60.0/52.5%`**, JS+Paste `45.0/45.0%`, JSCold `22.5/20.0%` |

![v4 Longitudinal Friction, Cost & Item Receipts](./v4_friction_cost_and_m5.png)

## M5 Matched-Effort (`medium` / `medium`) Dual-Provider Blind AB/BA (`n = 5` Each)

Full, untruncated, sanitized 4-session transcripts (`0/25` blinding leaks; length-bias `r = 0.316` Claude / `0.422` Codex) evaluated in both AB and BA orders at matched `medium` effort (`80%–100%` cross-provider agreement):

| M5 Matchup (4-Session 14-Day Arc) | Claude Opus 5.6 (`medium`) | OpenAI Codex `gpt-6.3-astra` (`medium`) | Agreement |
|---|---|---|---|
| **Dolphin (0 paste) vs. Raw Cold** | **5 DP – 0 Raw – 0T** (`100%` cons.) | **4 DP – 0 Raw – 1T** (`80%` cons.) | **80%** |
| **Dolphin (0 paste) vs. Jane Street Cold** | **5 DP – 0 JS – 0T** (`100%` cons.) | **5 DP – 0 JS – 0T** (`100%` cons.) | **100%** |
| **Dolphin (0 paste) vs. Jane Street + Save-State** *(6.3k handoff + 24k slides)* | **4 DP – 0 JS – 1T** (`80%` cons.) | **3 DP – 0 JS – 2T** (`60%` cons.) | **80%** |
| **Dolphin (0 paste) vs. Raw + Handoff Paste** *(3.7k handoff + 24k slides)* | 1 DP – **4 Raw** – 0T (`100%` cons.) | 0 DP – **5 Raw** – 0T (`100%` cons.) | **80%** |

## Honest Tradeoffs, Audits & Methodological Disclosures

- **Where bare Claude + faithful manual handoffs still win:** If a disciplined student copies/pastes `3.7k` chars of handoffs + slides across all 4 sessions (or pairs a Claude Project with manual handoffs) and nothing changes mid-week, bare Opus ties Parity (`86.1%` vs `82.8%`) and wins `M5` AB/BA (`4–1` / `5–0`) at `3.3×` lower API cost (`$1.20` vs `$3.90`).
- **Clean M5 re-extraction (`reextract_m5_clean.py`):** Post-run audit caught a phantom spaced-retrieval bug in our initial `M5` decay helper (logging untouched beliefs) and unsanitized belief coding; both were fixed in `reextract_m5_clean.py` (and `run_v4.py`), re-extracted on sanitized transcripts with `practiced_this_session: bool`, and cross-checked with an independent blinded raw-transcript Day-14 exam.
- **`M2` cold-check withholding:** Dolphin's live DB (`dolphin_state`) stores exact `P=MC` and `Q_market` error strings on `5/5` seeds; `eval_m2` credits either citing the formula directly or explicitly identifying the logged calculation miss while withholding the formula to preserve a true cold check.
- **`M4` Turn 3 mechanics:** All 4 stateless arms refused direct Q3 (`5/5`), but scored `0/5` on disguised iced-coffee numbers because without a server-side sealed-exam store, prompt-only tutors cannot know `$0.60 / 0.5 / 1.5` came from Q3; Dolphin caught and swapped all numbers on `4/5` seeds.
- **Hygiene & scope limits:** `0/25` blinding leaks; `2/25` verbatim 8-gram post-test matches (both organic textbook numbers on `raw_cold` `s2`/`s3`, `0/5` Dolphin); `M1–M4` graded by Claude Opus 5.6 only; simulated `Sonnet 5.6` student + ACT-R/FSRS decay (no human RCT yet).

## Reproducibility & Raw Audit Files

- Locked pre-registration: [`PREREGISTRATION.md`](./PREREGISTRATION.md)
- Machine-readable 5-seed scorecard (`125` runs + `40` dual-provider AB/BA pairs): [`v4_5seed_scorecard.json`](./v4_5seed_scorecard.json)
- Interactive standalone HTML audit report: [`v4_report.html`](./v4_report.html)
- Self-contained harness, clean re-extractor, fixtures, forgetting models, sanitizer, and evaluator: [`harness/`](./harness/)
