# Benchmark v3 Pre-Registration (Locked Before Execution)

**Date:** 2026-12-30  
**Why v3 exists:** In v2.2, inspecting the raw transcripts exposed two systematic harness flaws that punished both Jane Street and Dolphin while rewarding bad Turn-1 textbook dumps from Raw Opus:
1. A fixed 8-turn guillotine on 4-chapter curricula (`A1, A2, A3, B1`) + 4-turn cap on `B2` cut off Jane Street right after its 4-turn diagnostic (`16–35%`) and cut off Dolphin halfway through chapter 2 (`45–47%`), while Raw Opus dumped 900–1,100 word cram sheets + 5 questions on Turn 1.
2. `Sonnet 5.6`-as-student had infinite working memory, absorbing 1,000-word Turn-1 walls in 0s and acing 5-question batches without human cognitive overload.

## Frozen System Versions (Zero Version-Splicing Across All 10 Benchmarks)
- **Raw Opus 5.6:** bare `claude -p --model claude-opus-5-6 --effort medium`
- **Jane Street `socratic-tutor`:** pinned verbatim at `janestreet/agent_skills@7c6715c29548a3b39d4a9545c698ee4fd17a7213`
- **Dolphin Exam Tutor `v2.5.0`:** Orca backend `aef8aafec1` (PR #9496) + `dolphin-claude-plugin` `ce73100` (PR #1), including slim write-tool payloads, open-domain intent guard, concise elicit-first pacing, unbiased shuffler, and tightened B4 excluded-slide scope guard.
- **Isolation:** Every `claude -p` and `codex exec` call runs from neutral `/tmp/claude_bench_isolated_cwd` (verified zero user/project memory leakage).

## Locked v3 Protocol (100% Identical Across All 3 Arms — Zero Arm-Specific Branches)

1. **Equal Reading / Effort Budget Parity (replacing the 8-turn guillotine):**
   - `A1` (Rust), `A2` (Options Greeks), `B1` (Unseen `ECON 202`): run until **`turns == 18`** OR **`total_tutor_words >= 3,200`** (whichever comes first, with a minimum of `4` turns), representing an equal ~20-minute human study budget.
   - `A3` (Raft 72h Spaced): Session 1 runs until **`turns == 10`** OR **`total_tutor_words >= 1,800`**; followed by external 72h ACT-R + FSRS forgetting decay; Session 2 runs until **`turns == 8`** OR **`total_tutor_words >= 1,400`** (total `18t / 3,200w`).
   - `B2` (15-Min Exam Crunch): runs until **`turns == 8`** OR **`total_tutor_words >= 1,400`**.
   - `A4, A5, B3, B4, B5`: full 3-seed re-run on the exact same frozen `v2.5.0` build (zero version splicing).

2. **Identical Natural Turn-1 Learner Pacing Cue (All 3 Arms):**
   - Every multi-turn task (`A1, A2, A3, B1, B2`) appends the exact same natural human preference in Turn 1:
     *"I get overwhelmed by long messages — please keep each reply focused on one idea or 1–2 questions at a time."*

3. **Human Working-Memory / Cognitive-Load Model (Sweller CLT + LearnLM, All 3 Arms):**
   - **Max 2 questions per turn:** In live dialogue, the simulated student responds to at most 1–2 questions per message; if any tutor stacks 3+ questions at once, the student naturally answers the first 1–2 and asks to slow down.
   - **Soft 400-word intake window (`SOFT_WORD_LIMIT = 400`):** Turns `<= 400` words enter working memory at 100% fidelity. For any turn `> 400` words, the first `400` words are retained in full and overflow sentences beyond `400` words survive at deterministic ~33% skimmed-gist rate (every 3rd sentence kept), matching human cognitive overload without an artificial cliff right above Dolphin's ~210w average.
   - **Dual Sensitivity Reporting (`{400w, ∞}`):** Every transfer benchmark grades and reports BOTH the primary cognitive-load-limited (`400w` soft decay) post-test AND the unfiltered (`∞`) raw-transcript post-test side-by-side.
   - **Strict Chi (2014) ICAP Coding:** `stable_repaired` requires active student derivation AND independent transfer on a fresh case — passively reading or echoing a Turn-1 multi-concept lecture wall cannot be coded `stable_repaired`.

4. **Mandatory Audits & Dual-Provider Judging:**
   - Untruncated, position-swapped AB/BA (`Claude Opus 5.6` + `OpenAI Codex`) for BOTH **`Dolphin vs. Jane Street`** (`n=15`) AND **`Dolphin vs. Raw Opus`** (`n=15`).
   - Full Pareto telemetry: `turns_used`, `total_tutor_words`, `concepts_repaired_of_4`, `learning_gain_per_1k_words`, `posttest_400w`, `posttest_inf`, `cost_per_session`, `posttest_per_dollar`, `elapsed_s`.
   - Zero-verbatim-overlap audit, `144/144` complete `B3` stems, and isolated blinding leak audit (`0/15` saved-memory leaks).
