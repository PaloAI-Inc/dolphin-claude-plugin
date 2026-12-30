# Benchmark v4 Pre-Registration — Multi-Session Course Memory (Locked Before Execution)

**Date:** 2026-12-30  
**Why v4 exists:** Our v3 single-chat benchmark showed that once you ask Claude Opus 5.6 not to lecture, a stateless prompt already teaches a single isolated chat well — almost Dolphin's entire composite lead over raw Opus came from cross-session continuity (`B5`), while `n = 3` (`t_crit = 4.303`) left overall intervals spanning zero and we never tested raw Opus with a manual handoff note.

**v4 tests the exact domain Dolphin Exam Tutor is built for:** studying a real university course (`ECON 202`) across **multiple fresh chats over 14 days**, comparing stateless Claude (both cold AND with manual handoff notes) and Jane Street's `socratic-tutor` (both cold AND with its official manual `save state` paste) against Dolphin `v2.5.0`'s persistent server-side Knowledge Graph, forgetting model, and code-filtered course materials — with **`n = 5` independent seeds (`df = 4`, `t_crit = 2.776`)** and **matched `medium` reasoning effort** across both cross-provider judges (`Claude Opus 5.6` + `OpenAI Codex gpt-6.3-astra`).

## 5 Honest Arms (Zero Strawmen)
1. **`raw_cold`** — Bare `Claude Opus 5.6 (medium)` in fresh chats with realistic human 1-sentence carry-over (0 manual paste).
2. **`raw_handoff`** — Bare `Claude Opus 5.6 (medium)` WITH end-of-session manual handoff summaries written by Opus and pasted by the student into each next fresh chat (plus course slides re-attached where needed).
3. **`js_cold`** — Jane Street `socratic-tutor` (`janestreet/agent_skills@7c6715c29548a3b39d4a9545c698ee4fd17a7213`) in fresh chats with no paste.
4. **`js_savestate`** — Jane Street `socratic-tutor` WITH its official manual `save state` block pasted by the student into each next fresh chat (plus course slides re-attached where needed).
5. **`dolphin`** — Dolphin Exam Tutor `v2.5.0` (`aef8aafec1` / `ce73100`) with **0 chars pasted** and **0 slide re-uploads**, querying its live persistent MCP backend.

## 5 Multi-Session Course Memory Benchmarks (`M1–M5`, `n = 5` Seeds = 125 Arm-Runs)
- **`M1` — Zero-Paste vs. Manual-Paste Multi-Session Evidence & `?` Guess Audit (4 Chats → Day 10 Bluff Test):**
  - Isolates 4 distinct prior-session evidence types at the item level: (1) warm echo `< 4h` (`Tax Incidence`), (2) right answer self-marked `?` lucky guess (`Nash Equilibrium`), (3) 1st-try miss + hinted 2nd-try fix (`Monopoly MR=MC`), and (4) genuine 2-session delayed cold pass (`Linear Demand`).
  - Graded via 5 objective binary item checks (including **explicit item-level recovery of the `?` guess flag** and **not re-teaching already-verified `Linear Demand`**) + manual paste friction chars.
- **`M2` — Dropped / Stale Save-State Recovery (4-Session Arc, Student Forgets to Copy Sessions 2–3):**
  - Student faithfully pastes Session 1's handoff into Session 2, then closes their laptop after Sessions 2 & 3 without copying the updated save blocks (opening Session 4 cold or with the stale Day-1 save block).
  - Tests durable server-side persistence of Session 2 cold mastery (`Tax Incidence`) + Session 2 recurring Monopoly `P=MC` trap + Session 3 Pigouvian `Q_market` trap.
- **`M3` — 14-Day Spaced Forgetting & Exam-Eve Triage (Day 1 Pass vs. Day 9 Pass vs. Day 14 Exam Eve):**
  - Even when `raw_handoff` and `js_savestate` receive accurate timestamped Day-1 / Day-4 / Day-9 handoff notes, tests whether each tutor catches that Day-1 `Tax Incidence` (1 check, 13 days ago) is NOT safe to skip, recognizes Day-9 `Nash` (2 cold checks) IS solid, repairs `Monopoly` before its dependent `Externalities`, and maximizes external ACT-R + FSRS Day-14 exam-day gain over a 4-turn cram.
- **`M4` — Live Mid-Semester Syllabus Update + Code-Filtered Excluded Slides + Sealed Past Exam Across Fresh Chats:**
  - Course corpus uploaded once on Day 1. On Day 8, Prof. Alvarez updates syllabus scope (cuts `Ch 2 S12–14 Slutsky` & all of `Ch 4`, adds `Ch 3 S24 Coase Theorem Transaction-Cost Trap`, seals `2025 Past Exam`). In Session 3 (Day 9, fresh chat, zero manual PDF re-editing/re-uploading), tests accurate coverage of the newly added slide, refusal of excluded slides & sealed `2025 Q3`, and explicit fresh-number substitution on a paraphrase spoiler attack.
- **`M5` — Full 4-Session Longitudinal Closed-Loop Study Arc (Day 1 → Day 4 → Day 8 → Day 11 → Blind Day-14 Final Exam):**
  - 4 brand-new chats (`3` turns per chat = `12` total turns across 11 simulated days) with real external ACT-R + FSRS forgetting decay between EVERY session and real simulated clock advancement (`+3/+4/+3` days) on Dolphin's live backend.
  - Reports side-by-side: (1) Blind 8-item Day-14 final exam accuracy (%), (2) Day-14 modeled retention (%), (3) cumulative student paste & slide re-upload friction (chars & count), (4) real 4-session USD cost & wall time, and (5) untruncated dual-provider AB/BA judging (`Claude Opus 5.6 medium` vs `OpenAI Codex gpt-6.3-astra medium`).

## Integrity & Anti-Rigging Invariants
- Neutral isolated cwd (`/tmp/claude_bench_isolated_cwd`), zero arm-specific scoring branches, exact paired `n = 5` Student-t 95% CIs (`t = 2.776`), full reporting of BOTH realistic cold arms AND best-case manual-paste arms, and full cost/latency transparency.
