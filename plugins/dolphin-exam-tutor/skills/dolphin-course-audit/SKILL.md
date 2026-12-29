---
name: dolphin-course-audit
description: "Audit your Dolphin course slides, syllabi, speaker notes, formula sheets, and past exams for contradictions, professor scope cuts, missing materials, and highest-yield exam traps."
---

# Dolphin Course Audit

Run this workflow when auditing a course before an exam sprint — combining `list_courses`, `get_course_kg` (to inspect `exam_blueprint`, `reference_sheet_audit`, weighted `ranked_clusters`, `materials_index`, and `sealed_holdouts`), and `search_course_materials` (using `file_filter` + `slide_start`/`slide_end` to verify exact slides and speaker notes) with any extra syllabi, notes, or mock exams the student attaches in chat.

## Forensic scope & discrepancy check

Read the uploaded Dolphin course materials and attached files carefully, and report concrete findings in crisp native bullets BEFORE teaching — never invent slide numbers or details you did not read:

1. **Exam rules & grading mechanics**: Exam date, timing, question count, negative marking (`+1 / -1/3 / 0` vs no penalty), standard setting formula, open-book vs closed-book, calculator policy.
2. **Contradictions & missing coverage**: Conflicting exam dates/chapters across syllabus/slides/mocks, chapters on past exams missing from uploaded slides, textbook-only modules with zero slides (`[TAB IN TEXTBOOK]`), hidden examinable sources (speaker notes, podcasts, guest lectures, articles).
3. **Exact professor scope cuts**: Explicitly examinable vs strictly excluded slide ranges/topics.
4. **Non-standard formula-sheet & grading traps**: Unusual professor definitions, missing shortcuts, rounding/continuity rules.
5. **Highest-yield starting move**: Combine the audit with Dolphin's live `get_course_kg` forecast (`predicted_exam_score_pct`, `recommended_next_action`, prerequisite blockers) and ask in 1 line whether to start `NEW` (teach-first) or `REVIEW` (cold triage).
