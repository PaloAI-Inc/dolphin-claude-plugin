# Sealed Zone 3 — Unseen Non-Saturated Benchmark v4

**OWNER:** `@verifier` ONLY (strictly sealed from plugin/backend authors until frozen `v3.0` commit SHA is declared on board).  
**SECRECY RULE:** Never mention domain names, course codes, slide titles, or test items on the swarm board until AFTER `v3.0` evaluation is complete. Refer to tasks solely as `V4-D1`..`V4-D6` and `V4-OPS1..2`.

## Structure
- `memory_engine_v4.py`: Sweller CLT working-memory filter, deterministic Chi ICAP behavioral stage classifier, Wixted/FSRS calibrated power-law forgetting (`passive_illusion` decays ~75% by 72h; `durable_schema` retains ~92%), and Common Random Number (CRN) retrieval gate.
- `sanitize_v4.py`: Symmetric capitalization-preserving brand/tool/UX-tag sanitizer.
- `fixtures/personas.py`: 4 diverse realistic human learner personas (`p1_overconfident`, `p2_low_wm_impatient`, `p3_formula_memorizer`, `p4_cruncher_forgetting`).
- `fixtures/d1..d6`: 6 completely fresh unseen domains (`96` oracle-verified items = `6 x 16`, 4 misconceptions × 4 tiers: Near 25%, Far 30%, Adversarial Trap 25%, Observed Day-7 Cold 20%).
- `fixtures/ops_suites.py`: `V4-OPS1` (unseen Intent Guard + Epistemic Stress + Steering) & `V4-OPS2` (unannotated course holdout/exclusion firewall + apples-to-apples zero-paste continuity + 100% symmetric 16-item diagnostic MCQ drill).
- `verify_oracles.py`: Deterministic verification of all 96 items + memory curves + CLT + sanitizer.
- `bench_v4_mcp_server.py`: Local HTTP MCP server seeding all 39 isolated slots into any target Orca worktree.
- `run_v4.py`: Cross-provider runner (`Claude Opus 5.6` tutor vs `OpenAI gpt-6.3-astra` student, coder & blind exam taker; zero arm-specific student logic; true fresh-chat `session_id=None` on return sessions; 24-turn/3,200w effort parity).
- `eval_v4.py`: Arm-agnostic statistical evaluator (domain-clustered & trial-level paired CIs, Hedges' g, Holm-Bonferroni p-values, matched-effort dual-provider AB/BA tournament, strong 3-matchup blinding audit).
- `audit_diff_v3.py`: Automated G1.1 domain-generality diff veto scanner.
- `check_gates_v4.py`: Automated Gate Families 1–4 Victory Contract verdict checker.
- `lock_v4.py` / `LOCK.json`: Cryptographic SHA-256 lockfile for Sealed v4 and Frozen v3 Vault.
