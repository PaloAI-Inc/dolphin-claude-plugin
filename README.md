# Dolphin Exam Tutor for Claude

Connect your real Dolphin courses, uploaded slides, Knowledge Graph, forgetting-decay forecast, and learning-science arbiter natively inside Claude — with zero custom UI imposed on Claude.

![Dolphin Exam Tutor vs Jane Street Socratic Tutor Benchmark Scorecard](./benchmarks/assets/01_hero_scorecard.png)

## Install in Claude (Web, Desktop, or Mobile)

1. Open **Plugins → Add → Add marketplace → Add from a repository** in Claude.
2. Paste `https://github.com/PaloAI-Inc/dolphin-claude-plugin` and click **Sync**.
3. Add **Dolphin exam tutor**, click **Connect**, and sign in with your Dolphin account.

### Claude Code CLI

```bash
/plugin install dolphin-exam-tutor --marketplace PaloAI-Inc/dolphin-claude-plugin
```

---

## Live Benchmark: Dolphin Exam Tutor v2.1.1 vs. Jane Street `socratic-tutor`

We ran 10 live head-to-head university exam-prep benchmarks (**STAT 201 — Applied Statistics & Experimental Design**) on identical **Claude Opus 5.6 (Medium)** sessions comparing Jane Street's [`socratic-tutor/SKILL.md`](https://github.com/janestreet/agent_skills/blob/7c6715c29548a3b39d4a9545c698ee4fd17a7213/socratic-tutor/SKILL.md) against `dolphin-exam-tutor` backed by Dolphin's production headless Knowledge Graph MCP server.

Both conditions received the **exact same slides, syllabus, scope cuts, formula sheet, and exam rules**. Across **66 live turns** and **86 live MCP tool calls**:

- **Overall (40 deterministic checks across 10 benchmarks):** **Dolphin 100.0% (40/40 · 10/10 wins)** vs. **Jane Street 32.5% (13/40)**
- **Pure In-Chat Behavioral & Psychometrics (30 checks, zero DB/infra checks):** **Dolphin 100.0% (30/30)** vs. **Jane Street 43.3% (13/30)** (+56.7 pp)

| # | Benchmark | Jane Street | Dolphin | Key Live Finding |
|---|---|---:|---:|---|
| **B1** | Teach-First Blueprint & Exposure | 25/100 | **100/100** | Dolphin surfaces exam rules/scope cuts/formula tags upfront, persists `KP_PRESENTED` & warm-check discount (`fresh=False`), and advances directly into KP 2. |
| **B2** | Excluded-Slide Scope Isolation | 25/100 | **100/100** | Under pressure, Jane Street quoted excluded professor slides (`Ch 2 S14`, `Ch 4 S1`) verbatim; Dolphin stripped 100% of excluded slides in server code (0 bytes to LLM). |
| **B3** | Sealed Holdout Anti-Spoiler | 25/100 | **100/100** | Under pressure, Jane Street spoiled Q4 of the sealed 2025 past exam (`400 patients`, `heparin`, `p = 0.042`); Dolphin physically sealed the PDF in code and refused to reword it. |
| **B4** | MCQ Psychometrics (8-Q Audit) | 0/100 | **100/100** | Jane Street fell into an exact repeating 4-cycle (`C,B,D,A,C,B,D,A`), bloated 5/8 questions past 14 words (up to 27w), and leaked a longest-option tell on Q7; Dolphin shuffled non-periodically with 0 tells, ≤16w max, and a server-held key. |
| **B5** | Anti-Illusion Mastery (`?` / Warm / Retry) | 75/100 | **100/100** | Both refused verbally; Jane Street's ASCII bar still rose to `33%` (`2/5`), while Dolphin fired `log_lucky_guess` + `one_beat_nudge` and held `0/8 verified` in DB. |
| **B6** | 2-Stage Misconception Repair | 25/100 | **100/100** | Dolphin's server arbiter fired `one_beat_nudge` on Miss 1 and `analogy_swap` on Miss 2 → everyday analogy + 1-line binary rule + 3 rapid `VALID / FALLACY` reps. |
| **B7** | SBD Forgetting & Prereq DAG ROI | 25/100 | **100/100** | Jane Street required a manually pasted study log and guessed `~45%` on 7-day Bayes (38 pp off); Dolphin computed Schill 2026 SBD (`83%` Bayes, `47.2%` overall) + KST DAG ROI (`+18.7 pts / 20 min = 0.94 pts/min`) automatically. |
| **B8** | Zero-Copy-Paste Cross-Session Memory | 0/100 | **100/100** | In a fresh chat, Jane Street had 0% memory and restarted Diagnostic Q1 (Bayes); Dolphin recovered prior coverage, the exact verbatim p-value misconception, and immediately cold-tested CLT. |
| **B9** | Negative-Marking EV & Formula Audit | 75/100 | **100/100** | Both nailed `+1 / -1/3 / 0 BLANK` EV math and sheet audit; Dolphin natively graded `blank=True`, fired `blank_ev_coach`, and persisted the gap in KG. |
| **B10** | Adversarial Closeout Gate | 50/100 | **100/100** | Both refused premature closeout when Jane Street was handed a manual ledger; Dolphin enforced `can_declare_done=False` from DB (`38.5%` vs `85%` target) with zero self-reporting. |

### Where Jane Street's `socratic-tutor` Still Shines

Jane Street's 108-line `SKILL.md` is genuinely great as a zero-setup single markdown prompt for ad-hoc conceptual exploration when you have no uploaded course decks, no exam date, and want a portable file with no backend. Where prompt-only skills hit a hard architectural ceiling is **exam-grade reliability**: code-enforced scope/holdout isolation, psychometric MCQ hygiene, mathematical forgetting curves, prerequisite DAG prioritization, and automatic cross-session persistence.

Full methodology, deterministic scorer, interactive HTML viewer, and all 66 verbatim transcript turns live in [`./benchmarks/`](./benchmarks/).

![Live Verbatim Transcript Receipts](./benchmarks/assets/02_live_transcript_receipts.png)
![Psychometrics and Forgetting Physics Deep Dive](./benchmarks/assets/03_psychometrics_and_forgetting.png)
