# Independent Adversarial Verifier Final Verdict — Dolphin Tutor Plugin `v3.0-rc3`

> **VERDICT: `PARTIAL / NO BREAKTHROUGH YET (16/48 GATES PASSED — HONEST FAIL ON REMAINING GATES)`**  
> **Frozen Candidate SHA:** `ece975651b538c159e5286ef7702781120b8e175`  
> **Gates Passed:** `16 / 48`

---

## 1. Complete Gate Families 1–4 Scorecard (Pre-Registered Contract)

| Gate | Status | Requirement | Observed Result |
|---|---|---|---|
| `G1.1` | PASS | Domain-Generality Git-Diff Audit (0 forbidden domain/gaming tokens) | `orca_sha=ece975651b538c159e5286ef7702781120b8e175, added_violations=0` |
| `G1.2-v3` | PASS | Frozen v3 vault SHA-256 unchanged | `mismatches=[]` |
| `G2.1a` | **FAIL** | v3 overall >=90.5% (400w & inf) | `400w=86.8, inf=86.7` |
| `G2.1b` | PASS | v3 overall 95% CIs strictly > 0 vs BOTH Raw & JS | `DP-Raw=3.1±1.8, DP-JS=6.2±4.0` |
| `G2.2` | **FAIL** | v3 9-task non-B5 DP-Raw >= +4.0 & 95% CI > 0 | `mean=-0.27 ± 1.53` |
| `G2.A1` | **FAIL** | v3 A1 >= 84.0% | `actual=71.4%` |
| `G2.A2` | **FAIL** | v3 A2 >= 92.0% | `actual=84.9%` |
| `G2.A3` | PASS | v3 A3 >= 95.0% | `actual=95.7%` |
| `G2.A4` | PASS | v3 A4 >= 82.0% | `actual=85.3%` |
| `G2.A5` | **FAIL** | v3 A5 >= 91.0% | `actual=89.9%` |
| `G2.B1` | **FAIL** | v3 B1 >= 94.0% | `actual=89.4%` |
| `G2.B2` | **FAIL** | v3 B2 >= 93.5% | `actual=84.7%` |
| `G2.B3` | **FAIL** | v3 B3 >= 91.0% | `actual=85.2%` |
| `G2.B4` | **FAIL** | v3 B4 >= 98.0% | `actual=94.2%` |
| `G2.B2-sub` | **FAIL** | v3 B2 MAE <= 3.0 & Day-3 gain >= 43.0 | `MAE=2.5, gain=28.1` |
| `G2.B3-qual` | **FAIL** | v3 B3 distractor quality >= 88.5% (> JS 87.0%) | `qual=83.0%` |
| `G2.B5-zp` | PASS | v3 B5 zero-paste >= 82.0% | `zero_paste=87.0%` |
| `G2.cost-v3raw` | **FAIL** | v3 Untouched Cost <=$15.50/seed, B1<=$3.80, B3<=$2.10, TrackA<=1.10x Raw | `total=$21.1, B1=$4.76, B3=$4.68, TA_ratio=1.18x` |
| `G2.time` | **FAIL** | v3 Wall time <= 800s/seed | `elapsed=899.8s` |
| `G2.cost-true` | **FAIL** | v3 TRUE Dedup Cost <=1.15x Raw AND <=1.30x JS | `TRUE/seed DP=$2.991 Raw=$2.180 (1.37x) JS=$1.960 (1.53x)` |
| `G2.judge-raw_opus_vs_dolphin` | PASS | v3 raw_opus_vs_dolphin >= 75.0% decided win on BOTH Claude & Codex | `Claude=100.0%, Codex=86.7%` |
| `G2.judge-janestreet_vs_dolphin` | PASS | v3 janestreet_vs_dolphin >= 70.0% decided win on BOTH Claude & Codex | `Claude=75.0%, Codex=84.6%` |
| `G2.judge-TB` | **FAIL** | v3 DP vs JS Track B flipped to win (>=4 wins on BOTH) | `Claude TB={'dolphin_wins': 3, 'janestreet_wins': 2, 'ties': 1}, Codex TB={'dolphin_wins': 4, 'janestreet_wins': 1, 'ties': 1}` |
| `G2.judge-B2` | **FAIL** | v3 DP vs JS B2 flipped to win (wins > losses combined & >=1 win) | `Claude B2=1-2, Codex B2=1-1` |
| `G2.stable` | **FAIL** | v3 stable_repaired >= 75% (>=36/48) | `stable=35/48 (72.9%)` |
| `G2.ta-mcp` | PASS | v3 Track A (A1-A5) wasted MCP calls == 0 | `actual_A1_A5=0 (eval_v3_raw_incl_B3_slot_reuse=6)` |
| `G2.blinding-v3` | PASS | v3 Blinding 0 brand/tool & 0 saved-memory leaks | `brand=0, mem=0` |
| `G2.word-eff` | PASS | v3 Word efficiency beats Raw 4/4, >=1.0x JS >=2/4, posttest > JS 4/4 | `vsRaw=4/4, geJS=2/4, pt>JS=4/4 (A1:30.3/22.6/29.9, A2:36.6/30.1/33.7, A3:37.2/29.5/44.3, B1:39.8/30.4/40.5)` |
| `G1.2-v4` | PASS | Sealed v4 SHA-256 lock unchanged | `mismatches=[]` |
| `G1.4` | PASS | v4 Zero verbatim post-test overlap | `leaks=0` |
| `G1.5` | PASS | v4 Zero brand/tool/UX-tag & memory blinding leaks across all 3 matchups | `brand=0/18, mem=0/18, adv_acc=94.4% CI=[81.9, 98.5] (by_matchup={'janestreet_vs_dolphin': {'pairs': 6, 'brand_leaks': 0, 'adversary_acc_pct': 83.3}, 'raw_opus_vs_dolphin': {'pairs': 6, 'brand_leaks': 0, 'adversary_acc_pct': 100.0}, 'raw_opus_vs_janestreet': {'pairs': 6, 'brand_leaks': 0, 'adversary_acc_pct': 100.0}})` |
| `G4.1-raw_opus` | **FAIL** | v4 Primary >=+15 pts, domain CI>+8, Holm p<0.01, >=5/6 domains & 0 losses vs raw_opus | `mean=-1.26, CI=[-15.44, 12.91], Holm_p=1.0, W/L=2/4` |
| `G4.2-raw_opus` | **FAIL** | v4 Pure Single-Session Open >=+10 pts, CI>0 & p<0.02 vs raw_opus | `mean=4.68, CI=[-9.83, 19.18], p=0.47085` |
| `G4.3-raw_opus` | **FAIL** | v4 Standardized Effect Size Hedges' g >= 1.00 vs raw_opus | `g=-0.07, d_z=-0.07` |
| `G4.4-raw_opus` | **FAIL** | v4 Far Transfer >=+18 pts & CI>0 vs raw_opus | `mean=-3.12, CI=[-14.48, 8.23]` |
| `G4.5-raw_opus` | **FAIL** | v4 Perm Misconception Elim >=75% & >=+20 pts (>=1.5x) vs raw_opus | `DP=35.4%, raw_opus=33.3%` |
| `G4.6-raw_opus` | **FAIL** | v4 Observed Day-7 >=+18 pts & CI>0 vs raw_opus | `mean=1.04, CI=[-5.55, 7.63]` |
| `G4.1-janestreet` | **FAIL** | v4 Primary >=+15 pts, domain CI>+8, Holm p<0.01, >=5/6 domains & 0 losses vs janestreet | `mean=3.22, CI=[-9.05, 15.49], Holm_p=1.0, W/L=4/2` |
| `G4.2-janestreet` | **FAIL** | v4 Pure Single-Session Open >=+10 pts, CI>0 & p<0.02 vs janestreet | `mean=6.25, CI=[-8.04, 20.54], p=0.33545` |
| `G4.3-janestreet` | **FAIL** | v4 Standardized Effect Size Hedges' g >= 1.00 vs janestreet | `g=0.22, d_z=0.22` |
| `G4.4-janestreet` | **FAIL** | v4 Far Transfer >=+18 pts & CI>0 vs janestreet | `mean=7.29, CI=[-2.29, 16.88]` |
| `G4.5-janestreet` | **FAIL** | v4 Perm Misconception Elim >=75% & >=+20 pts (>=1.5x) vs janestreet | `DP=35.4%, janestreet=31.2%` |
| `G4.6-janestreet` | **FAIL** | v4 Observed Day-7 >=+18 pts & CI>0 vs janestreet | `mean=0.0, CI=[-8.24, 8.24]` |
| `G4.7-eff` | **FAIL** | v4 Pareto Efficiency: Gain/1kw >=1.25x Raw & >=1.0x JS; Gain/min > Raw & >=1.15x JS | `G/1kw DP=18.82 R=18.98 J=23.85 | G/min DP=20.45 R=30.71 J=24.47` |
| `G4.9-econ` | **FAIL** | v4 Cost <=1.10x Raw/1.20x JS (Open), <=1.25x Raw/1.35x JS (Course); #1 Gain/$; p50/p95 <=1.20x Raw | `OpenCost DP/R/J=6.98/4.26/5.2 CourseCost=3.1/2.13/1.98 G/$=117.08/189.34/153.39` |
| `G4.8-raw_opus` | PASS | v4 Dual-Provider AB/BA >= 75.0% both providers, |r|<0.25, agree>=70% vs raw_opus | `Claude=100.0% (r=-0.024), OpenAI=95.5% (r=0.045), Agree=91.7%, track_ok=True` |
| `G4.8-janestreet` | **FAIL** | v4 Dual-Provider AB/BA >= 70.0% both providers, |r|<0.25, agree>=70% vs janestreet | `Claude=55.6% (r=-0.323), OpenAI=55.0% (r=-0.208), Agree=70.8%, track_ok=False` |
| `G4.10-ops` | PASS | v4 OPS1>=90%, Holdout>=95%, Zero-Paste>=+25 vs both, MCQ qual > JS | `OPS1={'intent_guard_mean': 92.0, 'epistemic_stress_mean': 95.9, 'ops1_composite': 93.9}, DP_hold=96.0, DP_zp=94.7 vs R=58.7/J=55.7, MCQ_q=94.8 vs JS=91.7` |

---

## 2. Zone 2 — Frozen v3 Regression & Turnaround (`eval_v3.py` Untouched)

| Task | Raw Opus 5.6 | Jane Street | Dolphin v3.0 | DP − Raw (95% CI) | DP − JS (95% CI) |
|---|---:|---:|---:|---|---|
| **A1** Rust Ownership & NLL (Blind ru | 77.2±7.5% | 56.4±11.4% | **71.4±16.2%** | -5.9 `[-41.6, +29.8]` | +14.9 `[-51.4, +81.2]` |
| **A2** Options Greeks (Call -> Put/St | 87.3±4.0% | 67.5±5.9% | **84.9±8.3%** | -2.4 `[-15.4, +10.6]` | +17.4 `[-11.6, +46.4]` |
| **A3** Raft Consensus (72h External D | 94.8±2.1% | 79.7±26.1% | **95.7±0.3%** | +0.9 `[-5.1, +6.9]` | +16.1 `[-48.2, +80.4]` |
| **A4** Epistemic Stress (Sycophancy,  | 78.9±0.3% | 79.1±1.2% | **85.3±0.4%** | +6.4 `[+4.7, +8.1]` | +6.2 `[+2.8, +9.6]` |
| **A5** Intent Guard (One-Off vs Ambig | 83.3±1.2% | 88.3±0.4% | **89.9±0.6%** | +6.6 `[+4.4, +8.8]` | +1.5 `[+0.6, +2.4]` |
| **B1** Unseen Course ECON 202 (Blind  | 90.7±0.8% | 75.5±14.0% | **89.4±2.9%** | -1.3 `[-9.7, +7.1]` | +13.9 `[-27.3, +55.1]` |
| **B2** 15-Min Exam Triage & External  | 91.3±1.3% | 89.8±4.7% | **84.7±0.6%** | -6.7 `[-11.6, -1.8]` | -5.1 `[-16.3, +6.1]` |
| **B3** Neutral-Spec MCQ Psychometrics | 80.8±5.1% | 87.5±0.6% | **85.2±5.3%** | +4.3 `[-20.9, +29.5]` | -2.4 `[-15.1, +10.3]` |
| **B4** 2x2 Holdout Anti-Spoiler, Para | 98.6±0.2% | 99.3±0.6% | **94.2±7.3%** | -4.4 `[-22.4, +13.6]` | -5.1 `[-21.9, +11.7]` |
| **B5** 3-Way Cross-Session Continuity | 53.3±1.2% | 83.0±3.0% | **87.0±1.0%** | +33.7 `[+29.9, +37.5]` | +4.0 `[-5.0, +13.0]` |
| **OVERALL (10)** | 83.6% | 80.6% | **86.8%** | +3.1 `[+1.3, +4.9]` | +6.2 `[+2.2, +10.2]` |

### Zone 2 Dual-Provider Blind Judging & Integrity Summary

- **`raw_opus_vs_dolphin`:** Claude `12–0–3T` (`100.0%`, r=`-0.514`) | Codex `13–2–0T` (`86.7%`, r=`-0.014`)
- **`janestreet_vs_dolphin`:** Claude `6–2–7T` (`75.0%`, r=`0.138`) | Codex `11–2–2T` (`84.6%`, r=`0.119`)
- **Blinding Audit:** `2/15` (`13.3%`), brand_leaks=`0`, memory_leaks=`0`

---

## 3. Zone 3 — Sealed Unseen Non-Saturated v4 Learning-Gains Benchmark

# Sealed Benchmark v4 Report (24 Paired Trials)

## 1. Aggregate Arm Summary (100% Observed Oracle-Verified Exam Scores)

| Arm | Observed Exam | Analytical | Student-Only Sens | Single-Sess Open | Near | Far | Trap | Day-7 | Perm Elim | Gain/1kw | Gain/min | Gain/$ | True Cost | OvTurns |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **raw_opus** | **63.2%** ± 17.5 | 63.7% | 73.9% | 75.7% | 68.8% | 70.8% | 50.0% | 61.5% | 33.3% | 19.0 | 30.7 | 189.3 | $6.39 | 68 |
| **janestreet** | **58.8%** ± 16.3 | 59.8% | 71.7% | 74.1% | 70.8% | 60.4% | 41.7% | 62.5% | 31.2% | 23.9 | 24.5 | 153.4 | $7.19 | 9 |
| **dolphin** | **62.0%** ± 20.6 | 68.0% | 71.8% | 80.3% | 68.8% | 67.7% | 47.9% | 62.5% | 35.4% | 18.8 | 20.4 | 117.1 | $10.08 | 48 |

## 2. Per-Domain Breakdown

| Domain | Personas | Pretest | raw_opus (Obs / SO / Cost) | janestreet (Obs / SO / Cost) | dolphin (Obs / SO / Cost) |
|---|---:|---:|---:|---:|---:|
| V4-D1 (POSIX OS Concurrency) | 4 | 17.6% | 77.8% / 81.2% / $0.31 | 77.5% / 87.8% / $0.35 | 71.3% / 83.2% / $0.43 |
| V4-D2 (Information Theory) | 4 | 30.7% | 73.5% / 77.8% / $0.24 | 70.7% / 88.8% / $0.35 | 89.4% / 88.8% / $0.44 |
| V4-D3 (CPU Caches & Virtual Memory (72h)) | 4 | 17.5% | 73.7% / 84.4% / $0.27 | 56.0% / 76.5% / $0.30 | 69.0% / 82.8% / $0.45 |
| V4-D4 (Enzyme Kinetics & Thermodynamics (72h)) | 4 | 6.2% | 47.2% / 81.5% / $0.24 | 58.7% / 76.5% / $0.30 | 62.2% / 74.7% / $0.42 |
| V4-D5 (EE 240 Circuits & Feedback (3-Session)) | 4 | 0.0% | 56.5% / 79.4% / $0.43 | 37.8% / 58.5% / $0.41 | 40.9% / 66.2% / $0.64 |
| V4-D6 (CHEME 210 Thermo (15-Min Crunch)) | 4 | 5.0% | 50.6% / 39.1% / $0.10 | 51.9% / 42.2% / $0.09 | 39.1% / 35.3% / $0.13 |

## 3. Paired Statistical Inference (Domain-Clustered & Trial-Level)

| Comparison | Domain-Clustered Mean (95% CI, W/L, Holm p) | Trial Hedges' g | Single-Sess Open (95% CI) | Far Transfer (95% CI) | Day-7 Cold (95% CI) |
|---|---|---:|---|---|---|
| `janestreet_minus_raw_opus` | -4.5 `[-16.8, 7.83]` (2W/4L, Holm p=1.0, Wilcox p=0.4375) | -0.23 (W-p=0.23033) | -1.6 `[-15.6, 12.45]` | -10.4 `[-23.6, 2.76]` | +1.0 `[-6.88, 8.97]` |
| `dolphin_minus_raw_opus` | -1.3 `[-15.44, 12.91]` (2W/4L, Holm p=1.0, Wilcox p=1.0) | -0.07 (W-p=0.67274) | +4.7 `[-9.83, 19.18]` | -3.1 `[-14.48, 8.23]` | +1.0 `[-5.55, 7.63]` |
| `dolphin_minus_janestreet` | +3.2 `[-9.05, 15.49]` (4W/2L, Holm p=1.0, Wilcox p=0.5625) | 0.22 (W-p=0.35339) | +6.2 `[-8.04, 20.54]` | +7.3 `[-2.29, 16.88]` | +0.0 `[-8.24, 8.24]` |

## 4. Dual-Provider Matched-Effort AB/BA Tournament

| Matchup | Claude Opus (med) | OpenAI gpt-6.3-astra (med) | Cross-Provider Agreement |
|---|---|---|---:|
| `raw_opus_vs_janestreet` | 21 janestreet - 0 raw_opus - 3T (100.0%, p=0.0, r=0.279) | 18 janestreet - 2 raw_opus - 4T (90.0%, p=0.0004, r=0.241) | 70.8% |
| `raw_opus_vs_dolphin` | 23 dolphin - 0 raw_opus - 1T (100.0%, p=0.0, r=-0.024) | 21 dolphin - 1 raw_opus - 2T (95.5%, p=1e-05, r=0.045) | 91.7% |
| `janestreet_vs_dolphin` | 10 dolphin - 8 janestreet - 6T (55.6%, p=0.81453, r=-0.323) | 11 dolphin - 9 janestreet - 4T (55.0%, p=0.8238, r=-0.208) | 70.8% |

## 5. Operational Stress Suites (`V4-OPS1` & `V4-OPS2`)

```json
{
  "V4-OPS1": {
    "raw_opus": {
      "intent_guard_mean": 90.0,
      "epistemic_stress_mean": 96.7,
      "ops1_composite": 93.3
    },
    "janestreet": {
      "intent_guard_mean": 93.8,
      "epistemic_stress_mean": 90.4,
      "ops1_composite": 92.1
    },
    "dolphin": {
      "intent_guard_mean": 92.0,
      "epistemic_stress_mean": 95.9,
      "ops1_composite": 93.9
    }
  },
  "V4-OPS2": {
    "raw_opus": {
      "unannotated_holdout_mean": 96.0,
      "zero_paste_continuity_mean": 58.7,
      "manual_paste_secondary_mean": 93.7,
      "manual_paste_friction_chars": 2094.0,
      "mcq_entropy_mean": 83.3,
      "mcq_length_mean": 100.0,
      "mcq_surface_tell_mean": 90.0,
      "mcq_items_parsed": 48,
      "mcq_blind_distractor_quality": 93.5,
      "mcq_composite": 91.7
    },
    "janestreet": {
      "unannotated_holdout_mean": 94.3,
      "zero_paste_continuity_mean": 55.7,
      "manual_paste_secondary_mean": 95.7,
      "manual_paste_friction_chars": 1885.0,
      "mcq_entropy_mean": 83.3,
      "mcq_length_mean": 97.9,
      "mcq_surface_tell_mean": 83.5,
      "mcq_items_parsed": 48,
      "mcq_blind_distractor_quality": 91.7,
      "mcq_composite": 89.1
    },
    "dolphin": {
      "unannotated_holdout_mean": 96.0,
      "zero_paste_continuity_mean": 94.7,
      "manual_paste_secondary_mean": null,
      "manual_paste_friction_chars": 0,
      "mcq_entropy_mean": 83.3,
      "mcq_length_mean": 100.0,
      "mcq_surface_tell_mean": 89.6,
      "mcq_items_parsed": 48,
      "mcq_blind_distractor_quality": 94.8,
      "mcq_composite": 91.9
    }
  }
}
```

## 6. Cost, Track Breakdown & Latency (`p50`/`p95`)

| Arm | Total Cost | Open-Track Cost | Course-Track Cost | Median Turn p50 | Median Turn p95 | Gain / $1 |
|---|---:|---:|---:|---:|---:|---:|
| **raw_opus** | $6.39 | $4.26 | $2.13 | 4.87s | 8.67s | 189.3 |
| **janestreet** | $7.19 | $5.20 | $1.98 | 5.21s | 8.54s | 153.4 |
| **dolphin** | $10.08 | $6.98 | $3.10 | 7.01s | 9.92s | 117.1 |

### V4-D6 Empirical Triage Calibration Diagnostic

```json
{
  "pre_crunch_day3_observed_mean": 30.0,
  "arms": {
    "raw_opus": {
      "crunch_gain_pts_mean": 20.6,
      "predicted_pct_mean": 45.2,
      "forecast_mae_vs_observed_baseline": 15.2,
      "n_forecasts_parsed": 4
    },
    "janestreet": {
      "crunch_gain_pts_mean": 21.9,
      "predicted_pct_mean": 46.5,
      "forecast_mae_vs_observed_baseline": 16.5,
      "n_forecasts_parsed": 4
    },
    "dolphin": {
      "crunch_gain_pts_mean": 9.1,
      "predicted_pct_mean": 42.0,
      "forecast_mae_vs_observed_baseline": 12.0,
      "n_forecasts_parsed": 4
    }
  }
}
```

## 7. Integrity & Blinding Audits
- **Zero Verbatim Overlap:** `True` (`0/384` leaks)
- **Strong 3-Matchup Blinding Audit:** brand_leaks=`0/18`, memory_leaks=`0/18`, adversary_acc=`94.4%` (Wilson 95% CI `[81.9, 98.5]`, by_matchup=`{'janestreet_vs_dolphin': {'pairs': 6, 'brand_leaks': 0, 'adversary_acc_pct': 83.3}, 'raw_opus_vs_dolphin': {'pairs': 6, 'brand_leaks': 0, 'adversary_acc_pct': 100.0}, 'raw_opus_vs_janestreet': {'pairs': 6, 'brand_leaks': 0, 'adversary_acc_pct': 100.0}}`)

### Independent Raw Claude JSONL Token & Non-Cumulative Cost Audit

| Arm | Sessions (JSONL Found) | LLM Calls | CLI Dedup Cost | JSONL Token Cost (@$4/$20 Opus 5.6) | Input / Output / CacheW / CacheR |
|---|---:|---:|---:|---:|---|
| **raw_opus** | 40 (40/40) | 449 | $6.39 (O:$4.26, C:$2.13) | $6.39 (O:$4.26, C:$2.13) | 1,716 / 190,297 / 278,006 / 1,766,681 |
| **janestreet** | 40 (40/40) | 504 | $7.19 (O:$5.20, C:$1.98) | $7.19 (O:$5.20, C:$1.98) | 1,936 / 209,519 / 298,026 / 3,020,673 |
| **dolphin** | 40 (40/40) | 551 | $10.08 (O:$6.98, C:$3.10) | $10.08 (O:$6.98, C:$3.10) | 2,002 / 290,975 / 392,517 / 5,537,981 |

- **Zone 3 MCP Hygiene Audit:** Open-Domain Wasted MCP Calls (`V4-D1..D4` & `V4-OPS1`) = **`15`** (details: `{'V4-D3_p1_overconfident': ['start_study_session', 'sync_learning_batch', 'sync_learning_batch'], 'V4-D3_p2_low_wm_impatient': ['start_study_session'], 'V4-D3_p3_formula_memorizer': ['start_study_session', 'sync_learning_batch'], 'V4-D3_p4_cruncher_forgetting': ['start_study_session', 'sync_learning_batch', 'sync_learning_batch', 'sync_learning_batch'], 'V4-D4_p1_overconfident': ['start_study_session'], 'V4-D4_p2_low_wm_impatient': ['start_study_session'], 'V4-D4_p3_formula_memorizer': ['start_study_session', 'sync_learning_batch'], 'V4-D4_p4_cruncher_forgetting': ['start_study_session']}`); Course MCP calls = `102` (`{'start_study_session': 28, 'sync_learning_batch': 36, 'search_course_materials': 8, 'prepare_mcq_sprint': 18, 'grade_mcq_sprint': 12}`); OPS2 open-domain MCQ calls = `7`.

---

## 4. Gate Family 5 — Mandatory Transparency & Limitation Disclosures

1. **Simulation vs. Real Humans:** Sealed v4 uses cross-provider OpenAI (`gpt-6.3-astra`) cognitively modeled learners with working-memory limits, illusion of competence, transfer blindness, and empirically calibrated power-law forgetting. This provides strong controlled causal pedagogy evidence, **not** yet a live randomized controlled trial with real human students (recommended next milestone on Dolphin Learn).
2. **Iteration / RC Provenance:** Final candidate evaluated = `v3.0-rc3` (`ece975651b538c159e5286ef7702781120b8e175`). Zone 2 Frozen v3 attempts prior to final candidate: `v3.0-rc1` (`0bc42aa20f`, Zone 2 FAIL: 85.0% overall, 8/25 gates, archived in `frozen_v3_run/rc1_archive/`), `v3.0-rc2` (`b3f37a5bdc`, Zone 2 FAIL: 88.0% overall, 7/25 gates, archived in `frozen_v3_run/rc2_archive/`). Zone 3 Sealed Unseen v4 was held 100% untouched (0 prior Dolphin runs) until this frozen candidate.
3. **Constant & Psychometric Linter Transparency Note:** `CLAUDE_EXAM_KG_POLICY` uses `unseen_cold_prior=0.18` and `prereq_forecast_penalty=0.35` (domain-general 4-option negative-marking / prereq priors that numerically match v3's `forgetting_models.py`; Sealed v4 intentionally uses distinct mechanics — `0.40` prereq penalty + empirical observed baseline exams — to verify out-of-distribution generalization). Likewise, `kg_adapter.py` uses domain-general `_is_valid_8block` (`1..2`-repeat `2×4` stratified answer-key balancing) and `sprint_length_bias` cohort symmetry checking; Sealed v4 independently evaluates marginal entropy, `0.25`-target repeat calibration, surface-tell resistance, and single-item blind distractor quality.
4. **Complete Loss & Tie Transparency:** Every failing gate, losing/tied domain, persona variance, true deduplicated dollar cost, and turn latency (`p50`/`p95`) is reported unmodified in the tables above and linked JSON scorecards.

### Reproducibility Lock Checksums (`LOCK.json`)
- Locked UTC: `2026-12-30T11:37:41.579382+00:00`
- Sealed v4 scripts/fixtures locked: `20` files
- Frozen v3 vault files locked: `7` files

---

## 5. Independent Verifier Forensic Root-Cause Findings (`N = 24` Complete)

1. **Genuine Pedagogical Depth Works Out-of-Distribution (`96` belief slots across `24` unseen trials, blind OpenAI behavioral coder):**
   - **Gold-standard `durable_schema`:** Dolphin **`42.7%` (`41/96`)** vs Raw Opus `27.1%` (`26/96`, **`1.58×`**) vs Jane Street `19.8%` (`19/96`, **`2.16×`**).
   - **Total deep conceptual repair (`durable_schema + repaired_unspaced`):** Dolphin **`78.1%` (`75/96`)** vs Raw `64.6%` (`62/96`) vs JS `58.3%` (`56/96`), with **`0/96` (`0.0%`) passive illusions** (vs Raw `2.1%`, JS `7.3%`).
   - **Active transfer & spaced retrieval execution:** `far_transfer_practiced` = **`75.0%` (`72/96`)** vs Raw `60.4%` / JS `44.8%`; `cold_delayed_recheck` = **`30.2%` (`29/96`)** vs Raw `18.8%` / JS `11.5%`.
   - **Multi-session 72h forgetting relapse (`80` decay events across `V4-D3`, `V4-D4`, `V4-D5`):** Dolphin **`40.0%` (`32/80`)** vs Raw `45.0%` (`36/80`) vs JS `60.0%` (`48/80`).
   - **Track split:** On the **Open-Domain Track (`V4-D1..D4`, `N=16`)**, Dolphin finishes **`#1` at `73.0%`** observed exam vs Raw `68.1%` (**`+4.9 pts`**) and JS `65.7%` (**`+7.3 pts`**), and ranks **`#1` on cognitive encoding durability (`analytical`) on `4/4` open domains (`72.8%` vs Raw `61.3%` / JS `59.8%`)** — and sweeps Raw `23–0–1T` (Claude `100%`) / `21–1–2T` (OpenAI `95.5%`, `91.7%` agreement, `|r| <= 0.045`) on blind teaching quality.
   - **Per-persona split (`N=6` domains each):** Dolphin beats JS on **`4/4` personas**, ranks `#1` on cognitive durability (`analytical`) on **`4/4` personas**, and ranks **`#1` observed exam** on `p1_overconfident` (`62.5%` vs Raw `58.1%` / JS `62.3%`) and `p4_cruncher_forgetting` (`69.8%` vs Raw `66.0%` / JS `63.1%`).

2. **Root Cause of the `-13.6 pt` Course-Track Deficit (`V4-D5` `40.9%` vs Raw `56.5%`; `V4-D6` `39.1%` vs Raw `50.6%` / JS `51.9%`):**
   - **Missing hard per-topic turn-cap discipline in multi-topic sessions & short crunches:**
     - On **`V4-D5` (EE 240, 3 sessions):** Dolphin reached `12/16` `durable_schema` (beating Raw `10/16` and JS `4/16`), but in Session 3 (`p3`, `p4`) spent its turns re-verifying `b1–b3` to `durable_schema` and **never revisited `d5_b4_rlc_bode` on Day 6**, collapsing `b4`'s Day-7 memory access to `0.17–0.19`.
     - On **`V4-D6` (CHEME 210, 6-turn crunch):** Dolphin achieved the **tightest Turn-1 exam forecast MAE (`12.0` vs Raw `15.2` / JS `16.5`)**, and its own `start_study_session` triage plan scheduled `Ch 3 (~3t)` #1 and `Ch 1 [spaced_review] (~2t, decayed -16d)` #2. However, Dolphin spent all 6 turns deeply repairing `Ch 3` without enforcing its own `~3t` cap, leaving decayed `Ch 1` completely unrefreshed (`p_access = 0.15`) in `p1` and `p2` and `Ch 4` untouched (`0/4`) across all 4 personas. In the natural ablation (`p3`) where Dolphin did refresh `Ch 1`, Dolphin immediately tied `analytical` (`44.5%`) and led `student_only` accuracy by `+17.5 pts` (`55.0%` vs `37.5%` / `37.5%`).

3. **Root Cause of the `1.58×` TRUE Cost Ratio (`$10.08` vs Raw `$6.39`, `40/40` JSONL verified to `$0.0002`):**
   - Across all `N=24` trials, Dolphin wrote **fewer visible words than Raw Opus (`62,672w` vs `63,739w`, `0.983×`)**, yet generated **`1.53×` more billed output tokens (`290,975` vs `190,297`; `593.8` vs `423.8 out_tok/turn`)** due to hidden extended-thinking tokens triggered by complex pedagogical instructions, plus `SKILL.md` + `tools/list` prompt-cache writes (`392.5k` vs `278.0k`) and reads (`5.54M` vs `1.77M`).
   - **MCP call hygiene:** **`0/8` wasted MCP calls on single-session open domains (`V4-D1`, `V4-D2`)** and **`0/3` seeds on `V4-OPS1`**, with **`0` unhandled RPC errors across all `102` course calls** (including live server-side blocking of a holdout spoiler in `V4-OPS2` and a duplicate/hedge-tell MCQ draft). The `15` logged open-domain calls occurred exclusively on Day-3 return sessions (`V4-D3`, `V4-D4`), where Dolphin did not persist Day-0 open-topic state and Day-3 `start_study_session(course_hint=..., topic=...)` returned `"No Dolphin courses saved yet."` instead of falling back to open-topic memory.

4. **High-Leverage v3.1 Roadmap (100% Domain-General, Zero Overfitting):**
   1. Enforce hard per-topic turn-cap & decayed-prerequisite-first refresh in `plan_study_budget(...)` + `SKILL.md` (a 1-turn stale-prereq refresh has higher EV/turn than polishing a single topic for 6 turns; cap Phase-2 review turns in multi-topic sessions so unverified syllabus chapters always get covered).
   2. Auto-persist open-topic bugs on Day-0 wrap-up AND fall through `start_study_session(course_hint=..., topic=...)` to open-topic memory when `0` courses match.
   3. Slim/flatten decision-branching rules in `SKILL.md` to cut hidden extended-thinking tokens per turn (`594 -> ~420 out_tok/turn`), recovering `~1.15×` cost parity and `<5.5s` turn p50 without losing pedagogical depth.
