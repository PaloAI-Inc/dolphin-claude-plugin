# Dolphin Exam Tutor for Claude (`v3.0.0`)

Connect your real Dolphin courses, uploaded slides, Knowledge Graph, forgetting-decay forecast, persistent misconception tracking, and learning-science arbiter directly into native Claude chats — with zero custom UI imposed on Claude.

## Connect in 30 seconds

### Option 1: Claude Custom Connector (fastest — works on web & desktop)
1. Open [dolphinlearn.app/connect/claude](https://dolphinlearn.app/connect/claude) or go to **Claude → Settings → Connectors → Add custom connector**.
2. Paste `https://api.dolphin.study/api/claude/mcp` and click **Connect**.
3. Sign in or create a free Dolphin account right in the popup, then drop your slides or syllabus into any Claude chat and say **"Study with Dolphin"**.

### Option 2: Claude Plugin Marketplace (includes tutor & audit skills)
1. Open **Plugins → Add → Add marketplace → Add from a repository** in Claude.
2. Paste `https://github.com/PaloAI-Inc/dolphin-claude-plugin` and click **Sync**.
3. Add **Dolphin exam tutor**, click **Connect**, and sign in or create a free Dolphin account.

### Option 3: Claude Code CLI

```bash
/plugin install dolphin-exam-tutor --marketplace PaloAI-Inc/dolphin-claude-plugin
```

## First chat (new students)
No course pre-setup required: start learning any general subject right away, or attach your syllabus, slides, or notes in Claude and say **"Audit my course and start studying with Dolphin."** Dolphin builds and saves your Knowledge Graph automatically via `register_course`.

## `v3.0.0` Benchmarks (Sealed Unseen v4 + Frozen v3 Regression)

`v3.0.0` upgrades Dolphin with 100% domain-general contrasting-case pedagogy, a leaner 6-tool headless MCP (`-90.4%` instructions, `-74.9%` schema, `-85.9%` Track B payload bytes), `CLAUDE_EXAM_KG_POLICY` exam triage, numeric parameter-pair holdout spoiler blocking, a 4-axis symmetric MCQ linter, and lossless `CONTINUITY LEDGER` tracking:

- **Frozen v3 Regression (`eval_v3.py` untouched, `n = 3` seeds, 90 runs):** Overall **`86.76 ± 0.93%`** (`#1` `3/3` seeds, BOTH 95% CIs strictly `> 0`: **`+3.1 [+1.3, +4.9]`** vs Raw Opus `83.64%`, **`+6.2 [+2.2, +10.2]`** vs Jane Street `80.61%`), sweeping dual-provider blind AB/BA judging (**Claude `12–0–3T` / Codex `13–2–0T`** vs Raw; **Claude `6–2–7T` / Codex `11–2–2T`** vs Jane Street, `0/0` leaks), **`4/4` word-efficiency wins vs Raw**, **`87.0%` zero-paste continuity** (sweeping JS's `1,711`-char manual paste `83.0%` `3/3`), and **`-24.6%` lower TRUE token cost** (`$2.991` vs v2.5.0 `$3.969`, open-domain `1.038×` Raw).
- **Sealed Unseen Non-Saturated v4 (`N = 24` pristine first-shot trials, 6 fresh domains × 4 cross-provider OpenAI personas):**
  - **Where `v3.0.0` led:** **`#1` cognitive encoding durability (`68.0%`, `42.7%` `durable_schema` = `1.58×` Raw / `2.16×` JS, `0/96` passive illusions)**; **`#1` Open-Domain Track (`73.0%` vs Raw `68.1%` / JS `65.7%`)** & Single-Session Open (`80.3%`); **swept blind judging vs Raw Opus (`23–0–1T` Claude `100%` / `21–1–2T` OpenAI `95.5%`, `91.7%` agreement, `0/18` leaks)**; and **passed every operational stress suite (`V4-OPS1` `#1` `93.9%`; `V4-OPS2` `96.0%` unannotated holdout, `94.7%` zero-paste Day-4 continuity = `+36/+39 pts`, `#1` `94.8%` blind MCQ distractor quality)**.
  - **Honest verdict & misses (`16/48` pre-registered gates — `PARTIAL / NO BREAKTHROUGH YET`):** Overall Sealed v4 observed exam score was **`62.0%`** vs Raw `63.2%` (`-1.3 pts`, `g=-0.07`) vs JS `58.8%` (`+3.2 pts`, `g=+0.22`) because missing hard per-topic turn caps lost `-13.6 pts` on the 2-domain Course-Exam track (`V4-D5/D6`), blind judging vs Jane Street tied (`10–8–6T` / `11–9–4T`), and `1.53×` hidden extended-thinking tokens pushed Sealed v4 TRUE cost to `$10.08` (`1.58×` Raw) despite writing `0.983×` fewer visible words.
- **Multi-Session Course Memory (`benchmarks/v4-multisession-5seed/`, `n = 5` seeds, 125 runs, `v3.1.0` coverage-velocity fix):** Overall **`91.9 ± 3.3%`** (`#1` `5/5` seeds, all 4 95% CIs > 0: `+36.9 [+35.7, +38.1]` vs Raw+Paste `55.0%`, `+44.0 [+37.0, +51.0]` vs JS+Paste `47.9%`), **`#1` on Information-Parity (`88.5 ± 1.9%` vs Raw+Paste `86.6%` / JS+Paste `74.8%`)**, **`#1` on the 4-Session 14-Day Arc (`M5` `76.5 ± 5.1%`, Day-14 exam `77.5 ± 5.6%`, `0` seeds `< 75%`, up `+17.5 pts` from `v2.5.0`)**, **`94.0%` on Day-8 Syllabus Sync + Holdout (`M4`)**, and **`-43%` lower API cost (`$2.23` vs `v2.5.0` `$3.90`)** with `0` chars pasted.
- **Scope caveat:** Both suites use simulated learners rather than a human RCT.

Read the full `v3.0.0` audit, charts, independent verifier verdict, iteration log (`rc1–rc3`), and reproducible Sealed v4 harness in [`benchmarks/v3.0-eval/`](./benchmarks/v3.0-eval/README.md) (plus updated `v3.1.0+Cov` [`benchmarks/v4-multisession-5seed/`](./benchmarks/v4-multisession-5seed/README.md) and archived [`benchmarks/v3-3seed/`](./benchmarks/v3-3seed/README.md)).
