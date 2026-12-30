---
name: dolphin-course-audit
description: "Audit course slides, syllabi, speaker notes, formula sheets, and past exams for contradictions, scope cuts, and exam traps — then create or expand your live Dolphin Knowledge Graph via register_course."
---

# Dolphin Course Audit

Run this workflow when onboarding a brand-new class in Claude, auditing an existing Dolphin course before an exam sprint, or splitting a coarse chapter into fine-grained Knowledge Points. Combine `start_study_session` and `search_course_materials` (using `file_filter` + `slide_start`/`slide_end`) with any syllabi, slides, notes, or mock exams the student attaches in chat.

## 1. Forensic scope & discrepancy check

Read every available source carefully and report concrete findings in crisp native bullets BEFORE teaching — never invent slide numbers or details you did not read:

1. **Exam rules & grading mechanics**: Exam date (`YYYY-MM-DD`), timing, question count, negative marking (`+1 / -1/3 / 0` vs no penalty), standard setting formula, open-book vs closed-book, calculator policy.
2. **Contradictions & missing coverage**: Conflicting exam dates/chapters across syllabus/slides/mocks, chapters on past exams missing from slides, textbook-only modules with zero slides (`[TAB IN TEXTBOOK]`), hidden examinable sources (speaker notes, podcasts, guest lectures, articles).
3. **Exact professor scope cuts**: Explicitly examinable vs strictly excluded slide ranges/topics.
4. **Non-standard formula-sheet & grading traps**: Unusual professor definitions, missing shortcuts, rounding/continuity rules.
5. **Personal notes audit (if attached)**: Flag factual errors or missing examinable details concisely.

## 2. Persist or refine the live Dolphin Knowledge Graph

Call `register_course` to save the audited structure directly into the learner's Dolphin account (omit `course_id` to create a brand-new course; pass `course_id` to refine/add finer-grained KPs on an existing owned course without losing mastery history):
- `topics`: sequential exam clusters with `key`, `name`, `slides`, `weight_points`, `est_minutes`, `core_rule`, `traps`, `prereqs` (prerequisite topic keys for KST propagation), and **fine-grained `kps`** (aim for 3–8 testable KPs per chapter, never 1 KP for an entire 100-slide module).
- `exam_date`, `exam_format`, `negative_marking`, `open_book`, `written_exam_only` (`true` when the exam has zero MCQs), `possible_points`, `duration_minutes`, `scope_cuts`, `alerts`, `reference_sheet_notes`.

## 3. Hand off straight to studying

Highlight any discrepancies the learner needs to confirm with their professor in 2–4 crisp lines, show Dolphin's live calibrated exam-day forecast and top-priority action, and ask in 1 line whether to start `NEW` (contrasting-case learning) or `REVIEW` (cold exam triage).
