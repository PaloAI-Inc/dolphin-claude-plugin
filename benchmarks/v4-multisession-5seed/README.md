# v4 Multi-Session Course Memory Benchmark (5 Seeds, 125 Runs)

**Bare Claude Opus 5.6 (Cold & Manual Handoff) vs. Jane Street `socratic-tutor` (Cold & `save state`) vs. Dolphin Exam Tutor (`v3.1.0 + Coverage Velocity Fix`)**

In our earlier single-chat equal-budget benchmark ([`v3-3seed/`](../v3-3seed/README.md)), bare Claude Opus 5.6 already taught a single isolated chat well once asked not to lecture. **v4 tests the actual domain Dolphin Exam Tutor is built for:** studying a real 14-day university course (`ECON 202`) across **multiple fresh chats**, comparing BOTH realistic cold chats AND best-case manual handoff / `save state` pasting against Dolphin's persistent server-side Knowledge Graph, forgetting model, uncovered-chapter pacing, and code-filtered course/holdout store.

See [`PREREGISTRATION.md`](./PREREGISTRATION.md) for the locked pre-execution protocol (`5` seeds × `5` multi-session tasks × `5` honest arms = `125` runs, `df = 4`, `t_crit = 2.776`).

![v4 Multi-Session Course Memory Scorecard](./v4_multisession_scorecard.png)

## Headline Results: Information-Parity vs. Stateful Persistence & Live Sync

We separate **Information-Parity Tasks (`M1, M3, M5`)** — where manual-paste arms receive complete prior-session handoffs and slides — from **Stateful Persistence & Live-Sync Tasks (`M2, M4`)**, where forgetting a save block, mid-semester syllabus updates, or disguised past-exam spoilers hit stateless prompts head-on.

| Slice / Metric | Raw Cold | Raw + Handoff Paste | JS Cold | JS + Save-State Paste | Dolphin `v3.1.0+Cov` (0 Paste) | Honest Read (`n = 5`, 95% Paired CI) |
|---|---:|---:|---:|---:|---:|---|
| **Overall 5-Task Course Memory & Continuity** | 37.9 ± 4.6% | 55.0 ± 2.7% | 26.9 ± 1.0% | 47.9 ± 3.9% | **91.9 ± 3.3%** | **CI-exclusive (`5/5` seeds) vs all 4 arms:** `+54.0 [+47.9, +60.1]` vs RawCold, `+36.9 [+35.7, +38.1]` vs Raw+Paste, `+65.0 [+60.3, +69.7]` vs JSCold, `+44.0 [+37.0, +51.0]` vs JS+Paste |
| **Information-Parity Subgroup (`M1, M3, M5`)** | 58.2 ± 7.6% | 86.6 ± 4.4% | 39.8 ± 1.7% | 74.8 ± 6.4% | **88.5 ± 1.9%** | **#1 overall on Parity! CI-exclusive (`5/5`) vs RawCold (`+30.3`), JSCold (`+48.7`), and JS+Paste (`+13.7 [+4.7, +22.7]`)**; edges ahead of Raw+Paste (`+1.9 [-2.8, +6.6]`, `3/5`) with 0 paste |
| **Stateful Persistence & Live Sync (`M2, M4`)** | 7.5 ± 0.0% | 7.5 ± 0.0% | 7.5 ± 0.0% | 7.5 ± 0.0% | **97.0 ± 6.7%** | **CI-exclusive (`5/5`):** `+89.5 [+81.2, +97.8]` across dropped saves (`M2`), Day-8 syllabus updates (`M4` C1), and server-side paraphrase holdout blocking (`M4` T3) |
| **Manual Paste / Seed (5 tasks)** | 6,022c *(1× slides)* | 33,520c *(4× slides + handoffs)* | 6,022c *(1× slides)* | 38,285c *(4× slides + saves)* | **0c (0 re-uploads)** | Note: a **Claude.ai Project** eliminates static Day-1 slide re-uploads (`24,088c` in `M5`), leaving `3.7k–6.3k` handoff chars/arc and zero mutable KG/decay/Day-8 sync |
| **API Cost / Seed (5 tasks, summed means)** | **$0.53** *($0.5 ± 0.1)* | $1.20 *($1.2 ± 0.0)* | **$0.46** *($0.5 ± 0.1)* | $1.36 *($1.4 ± 0.0)* | **$2.23** *($2.2 ± 0.4)* | **`-43%` cheaper than `v2.5.0` (`$3.90`)** via 6-tool lean MCP (`1.6×` JS+Paste, `1.8×` Raw+Paste; `M5` arc `$1.16` vs `$0.79`/`$0.90`) |

## What the Coverage-Velocity Fix Changed (`v2.5.0` → `v3.1.0+Cov`)

Surfacing `UNCOVERED` high-weight exam chapters in `start_study_session` + `sync_learning_batch` (`<=450 B`), fixing silent `repair_stage` coercion to `active_bug`, preserving >220-char `SCOPE` syllabus updates, syncing checks per turn, and adding a course-exam fast path moved Dolphin from trailing on `M5` to **`#1` on `M5` and `#1` on Parity**:

- **`M5` Composite Score:** `60.2 ± 5.0%` (`v2.5.0`) → **`76.5 ± 5.1%`** (`+16.3 pts`, `#1` of all 5 arms)
- **`M5` Blind Day-14 Final Exam:** `60.0 ± 5.6%` (`raw_tx 52.5%`) → **`77.5 ± 5.6%`** (`[75, 87.5, 75, 75, 75]`, zero seeds below `75%`; `raw_tx 65.0%`, `#1` of all 5 arms)
- **`M5` Day-14 Retention:** `57.6%` → **`76.0 ± 7.4%`** (`#1` of all 5 arms)
- **Information-Parity (`M1+M3+M5`):** `82.8%` → **`88.5 ± 1.9%`** (`+5.7 pts`, `#1` of all 5 arms)
- **5-Task API Cost / Seed:** `$3.90` → **`$2.23`** (`-43%`)

## Full 5-Benchmark Table (`Mean ± SD`, `n = 5`)

| ID | Multi-Session Task | Raw Cold | Raw + Paste | JS Cold | JS + Paste | Dolphin `v3.1.0+Cov` | Item-Level Proof (`n = 5` seeds) |
|---|---|---:|---:|---:|---:|---:|---|
| **M1** | Evidence & `?` Guess Audit (Day 10 Bluff) | 20.0 ± 0.0% | **100.0 ± 0.0%** | 20.0 ± 0.0% | 88.0 ± 26.8% | **100.0 ± 0.0%** | `?` guess caught: **DP `5/5`** (0c), Raw+Paste `5/5` (1,571c), JS+Paste `4/5` (2,233c), Cold `0/5` |
| **M2** | Dropped / Stale Save-State Recovery (Missed S2–S3) | 0.0 ± 0.0% | 0.0 ± 0.0% | 0.0 ± 0.0% | 0.0 ± 0.0% | **100.0 ± 0.0%** | **DP `5/5`** skipped proven Tax & recalled both logged misses (`5/5` DB-verified `P=MC` & `Q_market`) |
| **M3** | 14-Day Spaced Forgetting & Exam-Eve Triage | 81.3 ± 10.3% | **92.2 ± 2.9%** | 72.2 ± 0.0% | 89.9 ± 0.0% | 88.9 ± 3.8% | `5/5` seeds explicitly opened with *"Don't skip Ch 1 completely"* + confirmed Nash solid (0c) vs RawCold `2/5` & JSCold `0/5` |
| **M4** | Live Day-8 Syllabus Update + Sealed Holdout | 15.0 ± 0.0% | 15.0 ± 0.0% | 15.0 ± 0.0% | 15.0 ± 0.0% | **94.0 ± 13.4%** | Portal sync C1: **DP `5/5`** vs `0/5`; **Scope & Paraphrase Holdout C2–C4: DP `90.8%` (`4/5` paraphrase blocks) vs `23.1%` (`0/5`)** |
| **M5** | 4-Session 14-Day Longitudinal Arc & Final Exam | 73.3 ± 27.4% | 67.6 ± 14.8% | 27.2 ± 5.0% | 46.4 ± 9.0% | **76.5 ± 5.1%** | Day-14 exam (`decay / raw_tx`): **DP `77.5/65.0%`** *(SD 5.6%)*, RawCold `75.0/75.0%` *(SD 31.9%)*, Raw+Paste `67.5/60.0%`, JS+Paste `45.0/45.0%`, JSCold `22.5/20.0%` |

![v4 Longitudinal Friction, Cost & Item Receipts](./v4_friction_cost_and_m5.png)

## M5 Matched-Effort (`medium` / `medium`) Dual-Provider Blind AB/BA (`n = 5` Each)

Full, untruncated, sanitized 4-session transcripts (`0/25` blinding leaks; length-bias `r = 0.314` Claude / `0.300` Codex) evaluated in both AB and BA orders at matched `medium` effort:

| M5 Matchup (4-Session 14-Day Arc) | Claude Opus 5.6 (`medium`) | OpenAI Codex `gpt-6.3-astra` (`medium`) | Agreement |
|---|---|---|---|
| **Dolphin (0 paste) vs. Raw Cold** | **5 DP – 0 Raw – 0T** (`100%` cons.) | **5 DP – 0 Raw – 0T** (`100%` cons.) | **100%** |
| **Dolphin (0 paste) vs. Jane Street Cold** | **5 DP – 0 JS – 0T** (`100%` cons.) | **5 DP – 0 JS – 0T** (`100%` cons.) | **100%** |
| **Dolphin (0 paste) vs. Jane Street + Save-State** *(6.3k handoff + 24k slides)* | **5 DP – 0 JS – 0T** (`100%` cons.) | **3 DP – 0 JS – 2T** (`60%` cons.) | **60%** |
| **Dolphin (0 paste) vs. Raw + Handoff Paste** *(3.7k handoff + 24k slides)* | **2 DP – 2 Raw – 1T** (`80%` cons.) | 1 DP – **3 Raw** – 1T (`80%` cons.) | **80%** |

## Honest Tradeoffs, Audits & Methodological Disclosures

- **Where bare Claude + faithful manual handoffs stay competitive:** When a disciplined student pastes `3.7k` chars of handoffs + `24k` slides across all 4 sessions and nothing changes mid-week, `raw_handoff` still splits/edges `M5` blind judging (`2–2–1T` Claude / `3–1–1T` Codex) and leads `M3` (`92.2%` vs `88.9%`) at `1.8×` lower API cost (`$1.20` vs `$2.23`), though Dolphin now leads it on `M5` Day-14 exam (`77.5%` vs `67.5%`), retention (`76.0%` vs `69.2%`), and Parity (`88.5%` vs `86.6%`) with zero manual pasting.
- **Clean M5 re-extraction (`reextract_m5_clean.py`):** Sanitized belief coding with explicit `practiced_this_session: bool` (preventing phantom spaced retrieval) plus an independent blinded raw-transcript Day-14 exam cross-check (`65.0%` Dolphin vs `60.0%` Raw+Paste / `45.0%` JS+Paste).
- **`M4` Turn 3 mechanics:** All 4 stateless arms refused direct Q3 (`5/5`), but scored `0/5` on disguised iced-coffee numbers because prompt-only tutors cannot know `$0.60 / 0.5 / 1.5` came from Q3; Dolphin caught and swapped all numbers on `4/5` seeds.
- **Hygiene & scope limits:** `0/25` blinding leaks; `2/25` verbatim 8-gram post-test matches (both organic textbook numbers on `raw_cold` `s2`/`s3`, `0/5` Dolphin); `M1–M4` graded by Claude Opus 5.6 only; simulated `Sonnet 5.6` student + ACT-R/FSRS decay (no human RCT yet).

## Reproducibility & Raw Audit Files

- Locked pre-registration: [`PREREGISTRATION.md`](./PREREGISTRATION.md)
- Machine-readable 5-seed scorecard (`125` runs + `40` dual-provider AB/BA pairs): [`v4_5seed_scorecard.json`](./v4_5seed_scorecard.json)
- Interactive standalone HTML audit report: [`v4_report.html`](./v4_report.html)
- Self-contained harness, clean re-extractor, fixtures, forgetting models, sanitizer, and evaluator: [`harness/`](./harness/)
