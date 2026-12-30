# Dolphin Exam Tutor for Claude

Connect your real Dolphin courses, uploaded slides, Knowledge Graph, forgetting-decay forecast, and learning-science arbiter directly into native Claude chats — with zero custom UI imposed on Claude.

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
No course pre-setup required: attach your syllabus, slides, or notes in Claude and say **"Audit my course and start studying with Dolphin."** Dolphin builds and saves your Knowledge Graph automatically via `register_course`.

## 3-Seed Equal-Budget Benchmark (`v3`, 90 Runs)

We benchmarked **Raw Claude Opus 5.6** vs. **Jane Street's `socratic-tutor`** vs. **Dolphin Exam Tutor (`v2.5.0`)** across **90 memory-isolated runs** (`3` seeds × `10` tasks: 5 open-domain "learn whatever" + 5 unseen `ECON 202` exam tasks) under an equal reading/effort budget (up to 18 turns / 3,200 words), an identical Turn-1 pacing cue, external ground-truth oracles (`rustc 1.99`, Black-Scholes numerics, ACT-R + FSRS forgetting curves), and a complete **3-way untruncated dual-provider AB/BA tournament** (`Claude Opus 5.6` + `OpenAI Codex gpt-6.3-astra`).

- **Overall & sensitivity:** Dolphin finished #1 on `3/3` seeds (**`86.2 ± 1.8%`** vs. Raw **`83.9 ± 0.2%`** vs. Jane Street **`80.6 ± 2.5%`**; unfiltered `∞` sensitivity `86.3 / 83.7 / 80.9%` — zero overloaded turns once asked to pace cleanly, though both overall 95% CIs span 0 at `n=3`). On open-domain Track A, Dolphin beat Jane Street by **`+11.0 ± 3.1` pts** (`95% CI [+3.4, +18.6]`) and produced **`32/48` (`66.7%`)** cold-verified `stable_repaired` repairs vs. Raw `23/48` (`47.9%`) and Jane Street `20/48` (`41.7%`).
- **3-way blind AB/BA (`n=15` pairs each):** Both providers preferred Dolphin over bare Raw Opus (**`11–2–2` Claude / `9–4–2` Codex**, zero length bias `r = 0.059 / -0.206`, `60%` agreement) and slightly preferred Dolphin over Jane Street (**`6–5–4` Claude / `9–4–2` Codex**, `53%` agreement), while Claude overwhelmingly favored Jane Street over bare Raw (`12–1–2` vs. Codex `6–6–3`).
- **Product moats & honest tradeoffs:** Dolphin beat both arms on **zero-paste cross-session continuity** (`77.7%` cold vs. `57.0%` JS / `54.3%` Raw; JS hits `83.0%` when manually pasting `1,711` chars), **open-domain intent guarding** (`90.7%`, `0/15` wasted Track A MCP calls), and **server-enforced slide/holdout filtering** (`98.3%` vs. `68.3%` prefiltered JS). Honest tradeoffs: Track B overall is a tie with save-state Jane Street (`87.3%` vs. `87.0%`), Jane Street wins learning gain per 1k words on all 4 transfer tasks, and 18-turn MCP state calls currently double per-seed token cost (`$27.30` vs. `$13.40` Raw / `$12.10` JS).

Read the full pre-registered report, raw scorecard JSON, interactive HTML audit, and reproducible harness in [`benchmarks/v3-3seed/`](./benchmarks/v3-3seed/README.md).
