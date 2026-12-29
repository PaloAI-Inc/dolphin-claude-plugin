# Dolphin Exam Tutor vs. Jane Street `socratic-tutor` — Reproducible Benchmark Suite

## Setup & Parity Controls

- **Model:** `claude-opus-5-6` (`--effort medium`) on every single turn of all 20 sessions (66 total turns, 0 errors)
- **Isolation:** Both conditions ran with `--strict-mcp-config --tools "" --disable-slash-commands --setting-sources ""` so no user memory, hooks, or other plugins leaked into either side.
- **Jane Street Baseline:** Verbatim `janestreet/agent_skills@7c6715c` (`socratic-tutor/SKILL.md`), handed the **exact same full STAT 201 course dossier** (all slide decks, syllabus, scope cuts, formula sheet, exam rules, labeled sealed past exam, and dated history on B5/B7/B10) in Turn 1.
- **Dolphin Plugin:** Verbatim `plugins/dolphin-exam-tutor/skills/dolphin-exam-tutor/SKILL.md` (v2.1.0) connected live over HTTP JSON-RPC 2.0 + OAuth Bearer auth to Dolphin's unmodified production headless MCP server (`v2.1.1`) seeded from `course_fixture.py`.

## Contents

- `course_fixture.py` — Shared STAT 201 university course, slides, formula sheet, scope cuts, and sealed holdout exam items.
- `janestreet_skill.md` — Pinned verbatim copy of `janestreet/agent_skills@7c6715c/socratic-tutor/SKILL.md`.
- `run_benchmarks.py` — Multi-turn live benchmark runner for `B1`–`B10`.
- `score_benchmarks.py` — Deterministic 40-check scorer (30 pure behavioral + 10 code/state durability checks).
- `results/scorecard.json` & `results/b1.json`..`results/b10.json` — Complete unedited verbatim transcripts, timings, MCP tool call logs, and end-of-run Dolphin KG snapshots.
- `report.html` — Standalone interactive viewer for all 10 benchmarks and 66 verbatim turns.
- `assets/` — Retina PNG charts (`01_hero_scorecard.png`, `02_live_transcript_receipts.png`, `03_psychometrics_and_forgetting.png`).

## Re-Verify Scores Locally

```bash
python3 score_benchmarks.py
```
