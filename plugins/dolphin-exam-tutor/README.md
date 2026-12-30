# Dolphin Exam Tutor (ChatGPT, Codex & Claude)

Study any open-domain topic or university course natively inside **ChatGPT**, **Codex**, or **Claude** — combining adaptive contrasting-case tutoring, persistent cross-session misconception tracking, time-budgeted forgetting-decay triage, code-filtered slides, and 4-axis diagnostic MCQ linting with zero custom UI imposed on chat.

## Connect in 30 seconds

### ChatGPT & Codex (Web, Desktop & CLI)
1. **Custom MCP connector (ChatGPT):** Open [dolphinlearn.app/connect/claude?client=chatgpt](https://dolphinlearn.app/connect/claude?client=chatgpt) or go to **ChatGPT → Plugins → + → Add custom MCP server**, paste `https://api.dolphin.study/api/claude/mcp`, choose **OAuth**, and connect your Dolphin account.
2. **Codex / ChatGPT Desktop Plugin Marketplace (includes tutor & audit skills):**

```bash
codex plugin marketplace add https://github.com/PaloAI-Inc/dolphin-claude-plugin
codex plugin add dolphin-exam-tutor@dolphin
```

### Claude (Web, Desktop & Claude Code)
1. **Custom connector:** Open [dolphinlearn.app/connect/claude](https://dolphinlearn.app/connect/claude) or go to **Claude → Settings → Connectors → Add custom connector**, paste `https://api.dolphin.study/api/claude/mcp`, and click **Connect**.
2. **Plugin marketplace (includes tutor & audit skills):** Go to **Plugins → Add → Add marketplace → Add from a repository**, paste `https://github.com/PaloAI-Inc/dolphin-claude-plugin`, sync, and install **Dolphin exam tutor**.
3. **Claude Code CLI:**

```bash
/plugin install dolphin-exam-tutor --marketplace PaloAI-Inc/dolphin-claude-plugin
```

## First chat (new students)
No course pre-setup required: start learning any general subject right away, or attach your syllabus, slides, or notes and say **"Audit my course and start studying with Dolphin."** Dolphin builds and saves your Knowledge Graph automatically via `register_course`.
