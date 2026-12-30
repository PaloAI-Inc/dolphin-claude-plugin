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

## Multi-Session Course Memory Benchmark (`v4`, 5 Seeds, 125 Runs)

Our earlier single-chat benchmark ([`benchmarks/v3-3seed/`](./benchmarks/v3-3seed/README.md), 90 runs) showed bare Claude Opus 5.6 already teaches one isolated chat well once asked not to lecture. **`v4`** tests what actually breaks across a **14-day multi-session university course (`ECON 202`)** — comparing BOTH realistic cold chats AND best-case manual handoff / `save state` pasting across **5 honest arms × 5 tasks × 5 seeds (`125` runs, `t = 2.776`)** with matched-effort (`medium`/`medium`) dual-provider AB/BA judging (`Claude Opus 5.6` + `OpenAI Codex gpt-6.3-astra`):

- **Overall Multi-Session Course Memory & Continuity (`M1–M5`):** Dolphin **`88.5 ± 2.8%`** (`0` chars pasted, `0` slide re-uploads) vs. Raw Opus + Handoff Paste **`54.7 ± 2.6%`** (`+33.8 [+28.3, +39.3]`), Jane Street + `save state` Paste **`47.9 ± 3.9%`** (`+40.6 [+35.3, +45.9]`), Raw Cold **`37.9 ± 4.5%`** (`+50.6 [+43.9, +57.3]`), and Jane Street Cold **`26.9 ± 1.0%`** (`+61.6 [+58.1, +65.1]`) — **`5/5` seeds, 95% paired CI excluding 0 against every baseline**.
- **Information-Parity (`M1, M3, M5`) vs. Stateful Persistence & Live Sync (`M2, M4`):** When a student faithfully pastes every handoff and nothing changes mid-week, Raw + Handoff Paste (`86.1%`, `$1.20/seed`) statistically ties Dolphin (`82.8%`, `0c` paste, `$3.90/seed`) and wins `M5` blind AB/BA (`4–1` Claude / `5–0` Codex). Dolphin still beats **Jane Street + `save state` (`74.8%`) by `+8.0 [+2.1, +13.9]` (`5/5` seeds) AND on `M5` AB/BA (`4–0–1` Claude / `3–0–2` Codex)** with zero pasting — and sweeps cold chats (`5–0` / `4–0–1` vs Raw Cold, `5–0` / `5–0` vs JS Cold). The moment a student forgets two save blocks (`M2`), a professor updates the syllabus mid-semester (`M4` C1), or disguised past-exam numbers appear (`M4` T3), **Dolphin holds `97.0%` vs. `7.5%` across all four stateless arms** (including `4/5` vs. `0/5` paraphrase holdout blocks).
- **Honest tradeoffs:** Live MCP state calls carry a `2.9–8.5×` API cost premium (`$3.90` summed per-task means vs. `$1.36` JS+Paste / `$1.20` Raw+Paste / `$0.53` Raw Cold / `$0.46` JS Cold), Claude.ai Projects solves static Day-1 slide re-uploads (though not mutable KG/decay/Day-8 sync or sealed holdout checks), and evaluation uses a simulated student (`Sonnet 5.6` + ACT-R/FSRS decay) rather than a human RCT.

Read the full pre-registered report, raw scorecard JSON, interactive HTML audit, and reproducible harness in [`benchmarks/v4-multisession-5seed/`](./benchmarks/v4-multisession-5seed/README.md) (and archived single-chat [`benchmarks/v3-3seed/`](./benchmarks/v3-3seed/README.md)).
