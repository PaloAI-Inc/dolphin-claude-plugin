# Dolphin Exam Tutor for Claude

Study any open-domain topic or university course natively inside Claude — combining adaptive contrasting-case tutoring, persistent cross-session misconception tracking, time-budgeted forgetting-decay triage, code-filtered slides, and 4-axis diagnostic MCQ linting with zero custom UI imposed on Claude.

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
