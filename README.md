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

## 3-Seed Memory-Isolated Benchmark (`v2.2`)

We benchmarked **Raw Claude Opus 5.6** vs. **Jane Street's `socratic-tutor`** vs. **Dolphin Exam Tutor (`v2.2.0` / MCP `v2.5.0`)** across **90 memory-isolated runs** (`3` seeds × `10` tasks: 5 open-domain "learn whatever" tasks + 5 unseen `ECON 202` exam tasks) with external oracles (`rustc 1.99`, Black-Scholes numerics, ACT-R + FSRS forgetting curves) and untruncated, position-swapped dual-provider AB/BA judging (`Claude Opus 5.6` + `OpenAI Codex`).

- **Simulated fixed-turn post-tests:** Bare Raw Opus won the 8-turn simulated post-tests (`84.5%` vs. Dolphin `74.1%` vs. Jane Street `63.0%`) by writing `360–535` word/turn lecture walls that `Sonnet 5.6`-as-student absorbed without human cognitive overload.
- **Blind dual-provider pairwise judging (`n=15` pairs each):** Both Claude and OpenAI Codex preferred Dolphin's concise elicit-first pedagogy over Jane Street (**`15–0` Claude / `14–1` Codex**, `93.3%` agreement), and **both providers preferred Dolphin over bare Raw Opus on open-domain teaching (`8–0` Claude / `7–2` Codex, `6–0` sweep on Rust)** even while Dolphin was 40–52% shorter. On dense 8-concept exam crams (`B1`), Codex preferred Raw Opus (`3–0`) for full coverage inside 8 turns.
- **Product moats & speed:** Dolphin beat Jane Street on zero-paste cross-session continuity (`78.3%` vs. `55.7%` cold; matching Jane Street's `83.3%` with a `1,713`-char manual paste), won open-domain intent guarding (`90.5%` vs. `88.2%` / `84.1%`, `0/15` wasted MCP calls), and ran faster than bare Raw Opus (`669s` vs. `743s` per seed) after slimming MCP write payloads by 81%.

Read the full honest report, raw scorecard JSON, interactive HTML audit, and reproducible harness in [`benchmarks/v2.2-3seed/`](./benchmarks/v2.2-3seed/README.md).
