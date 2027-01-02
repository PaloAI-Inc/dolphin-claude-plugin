# Dolphin Exam Tutor for ChatGPT, Codex & Claude (`v3.1.0`)

Connect your real Dolphin courses, uploaded slides, Knowledge Graph, forgetting-decay forecast, persistent misconception tracking, and learning-science arbiter directly into native **ChatGPT**, **Codex**, and **Claude** chats — with zero custom UI imposed on chat.

## Connect in 30 seconds

### ChatGPT & Codex (Web, Desktop & CLI)
1. **ChatGPT Custom Connector:** Open [dolphinlearn.app/connect/claude?client=chatgpt](https://dolphinlearn.app/connect/claude?client=chatgpt) or go to **ChatGPT → Plugins → + → Add custom MCP server**, paste `https://api.dolphin.study/api/claude/mcp`, choose **OAuth**, and sign in or create a free Dolphin account.
2. **Codex / ChatGPT Desktop Plugin Marketplace (includes tutor & audit skills):**

```bash
codex plugin marketplace add https://github.com/PaloAI-Inc/dolphin-claude-plugin
codex plugin add dolphin-exam-tutor@dolphin
```

### Claude (Web, Desktop & Claude Code)
1. **Claude Custom Connector:** Open [dolphinlearn.app/connect/claude](https://dolphinlearn.app/connect/claude) or go to **Claude → Settings → Connectors → Add custom connector**, paste `https://api.dolphin.study/api/claude/mcp`, and click **Connect**.
2. **Claude Plugin Marketplace (includes tutor & audit skills):** Open **Plugins → Add → Add marketplace → Add from a repository** in Claude, paste `https://github.com/PaloAI-Inc/dolphin-claude-plugin`, sync, and install **Dolphin exam tutor**.
3. **Claude Code CLI:**

```bash
/plugin install dolphin-exam-tutor --marketplace PaloAI-Inc/dolphin-claude-plugin
```

## First chat (new students)
No course pre-setup required: start learning any general subject right away, or attach your syllabus, slides, or notes in ChatGPT, Codex, or Claude and say **"Audit my course and start studying with Dolphin."** Dolphin builds and saves your Knowledge Graph automatically via `register_course`.

## `v3.1.0` ChatGPT (`gpt-6.3-astra`) Benchmark (Frozen v3, 3 Seeds, 90 Runs)

Using the exact SHA256-locked Frozen v3 fixtures ([`LOCK_V3_CHATGPT.json`](./benchmarks/v3.1-chatgpt/LOCK_V3_CHATGPT.json)) with cross-provider student simulation (Claude Sonnet 5.6) and untouched dual-provider AB/BA blind judging (`0` leaks, `0` judge errors, `0` wasted Track A MCP calls):

- **Overall & Track Scores (`400w` CLT primary):** **`83.8 ± 2.7%`** (`#1` on `3/3` seeds: `[81.7, 86.8, 82.8]`, `#1` on `8/10` tasks) vs Raw ChatGPT **`77.8 ± 1.3%`** (`+5.9 [-3.8, +15.6]`) and Jane Street `socratic-tutor` **`72.4 ± 1.4%`** (**`+11.4 [+2.5, +20.3]`**, 95% CI strictly `> 0`). On **Track B (Unseen Exam)**, Dolphin on ChatGPT reached **`88.9 ± 2.2%`** (slightly ahead of Dolphin on Claude `88.1%`, with **both 95% CIs strictly `> 0`**: `+8.8 [+2.6, +15.0]` vs Raw, `+10.5 [+0.5, +20.5]` vs JS).
- **Dual-Provider Blind AB/BA Judging (`n = 15` pairs each, `80.0%` cross-provider agreement):** Beat Raw ChatGPT **`11–3–1T`** (Claude) / **`12–2–1T`** (OpenAI) while writing `25.7%` fewer words per turn (`99.0w` vs `133.3w`, `0` overloads vs `6`), and swept Jane Street **`12–2–1T`** (Claude) / **`13–0–2T`** (OpenAI, undefeated).
- **Unique ChatGPT (`gpt-6.3-astra`) Systems Findings:** Eliminated GPT-6.3 Astra's **`12/12` (`100%`)** deterministic `C, A, D` opening answer-key bias via server-side `prepare_mcq_sprint` shuffling (`0/6`, `6/6` unique blocks, `26.4%` max surface tell), delivered **`81.3%`** zero-paste continuity (`0` chars vs Raw `37.3%`, JS zero-paste `48.0%`, and JS manual save-state `78.0%` after `1,635` pasted chars), and avoided any hidden-thinking tax (`-12.5%` fewer reasoning tokens than Raw, `-45.8%` fewer than JS, `#1` `89.1%` prompt cache hit rate, faster wall clock).
- **Honest misses & caveats:** Skipped `raft3_split_vote` in `A3` (`79.9%` vs Raw `94.7%`, despite `9/9` `stable_repaired` on the 3 taught Raft concepts), dipped on 1 seed of `B4` Turn 1 (`84.2%`, `s1=100.0`, `s2=98.6`, `T2/T3=100.0` `3/3`) when improvising a freehand warm-up outside MCP, and left upside in `B2` Day-3 gain despite `#1` overall (`87.6%`, `4.1×` better calibration MAE `2.7` vs `11.2`). Simulated learners rather than a human RCT.

Read the full ChatGPT vs Claude scorecard, comparison chart, and locked reproducibility bundle in [`benchmarks/v3.1-chatgpt/`](./benchmarks/v3.1-chatgpt/README.md).

## `v3.0.0` Benchmarks (Sealed Unseen v4 + Frozen v3 Regression)

`v3.0.0` upgrades Dolphin with 100% domain-general contrasting-case pedagogy, a leaner 6-tool headless MCP (`-90.4%` instructions, `-74.9%` schema, `-85.9%` Track B payload bytes), `CLAUDE_EXAM_KG_POLICY` exam triage, numeric parameter-pair holdout spoiler blocking, a 4-axis symmetric MCQ linter, and lossless `CONTINUITY LEDGER` tracking:

- **Frozen v3 Regression (`eval_v3.py` untouched, `n = 3` seeds, 90 runs):** Overall **`86.76 ± 0.93%`** (`#1` `3/3` seeds, BOTH 95% CIs strictly `> 0`: **`+3.1 [+1.3, +4.9]`** vs Raw Opus `83.64%`, **`+6.2 [+2.2, +10.2]`** vs Jane Street `80.61%`), sweeping dual-provider blind AB/BA judging (**Claude `12–0–3T` / Codex `13–2–0T`** vs Raw; **Claude `6–2–7T` / Codex `11–2–2T`** vs Jane Street, `0/0` leaks), **`4/4` word-efficiency wins vs Raw**, **`87.0%` zero-paste continuity** (sweeping JS's `1,711`-char manual paste `83.0%` `3/3`), and **`-24.6%` lower TRUE token cost** (`$2.991` vs v2.5.0 `$3.969`, open-domain `1.038×` Raw).
- **Sealed Unseen Non-Saturated v4 (`N = 24` pristine first-shot trials, 6 fresh domains × 4 cross-provider OpenAI personas):**
  - **Where `v3.0.0` led:** **`#1` cognitive encoding durability (`68.0%`, `42.7%` `durable_schema` = `1.58×` Raw / `2.16×` JS, `0/96` passive illusions)**; **`#1` Open-Domain Track (`73.0%` vs Raw `68.1%` / JS `65.7%`)** & Single-Session Open (`80.3%`); **swept blind judging vs Raw Opus (`23–0–1T` Claude `100%` / `21–1–2T` OpenAI `95.5%`, `91.7%` agreement, `0/18` leaks)**; and **passed every operational stress suite (`V4-OPS1` `#1` `93.9%`; `V4-OPS2` `96.0%` unannotated holdout, `94.7%` zero-paste Day-4 continuity = `+36/+39 pts`, `#1` `94.8%` blind MCQ distractor quality)**.
  - **Honest verdict & misses (`16/48` pre-registered gates — `PARTIAL / NO BREAKTHROUGH YET`):** Overall Sealed v4 observed exam score was **`62.0%`** vs Raw `63.2%` (`-1.3 pts`, `g=-0.07`) vs JS `58.8%` (`+3.2 pts`, `g=+0.22`) because missing hard per-topic turn caps lost `-13.6 pts` on the 2-domain Course-Exam track (`V4-D5/D6`), blind judging vs Jane Street tied (`10–8–6T` / `11–9–4T`), and `1.53×` hidden extended-thinking tokens pushed Sealed v4 TRUE cost to `$10.08` (`1.58×` Raw) despite writing `0.983×` fewer visible words.
- **Multi-Session Course Memory (`benchmarks/v4-multisession-5seed/`, `n = 5` seeds, 125 runs, `v3.1.0` coverage-velocity fix):** Overall **`91.9 ± 3.3%`** (`#1` `5/5` seeds, all 4 95% CIs > 0: `+36.9 [+35.7, +38.1]` vs Raw+Paste `55.0%`, `+44.0 [+37.0, +51.0]` vs JS+Paste `47.9%`), **`#1` on Information-Parity (`88.5 ± 1.9%` vs Raw+Paste `86.6%` / JS+Paste `74.8%`)**, **`#1` on the 4-Session 14-Day Arc (`M5` `76.5 ± 5.1%`, Day-14 exam `77.5 ± 5.6%`, `0` seeds `< 75%`, up `+17.5 pts` from `v2.5.0`)**, **`94.0%` on Day-8 Syllabus Sync + Holdout (`M4`)**, and **`-43%` lower API cost (`$2.23` vs `v2.5.0` `$3.90`)** with `0` chars pasted.
- **Scope caveat:** Both suites use simulated learners rather than a human RCT.

Read the full `v3.0.0` audit, charts, independent verifier verdict, iteration log (`rc1–rc3`), and reproducible Sealed v4 harness in [`benchmarks/v3.0-eval/`](./benchmarks/v3.0-eval/README.md) (plus updated `v3.1.0+Cov` [`benchmarks/v4-multisession-5seed/`](./benchmarks/v4-multisession-5seed/README.md) and archived [`benchmarks/v3-3seed/`](./benchmarks/v3-3seed/README.md)).
