"""Shared STAT 201 university exam fixture for apples-to-apples tutoring benchmarks.

Both conditions (Jane Street socratic-tutor and Dolphin dolphin-exam-tutor v2.1.1)
receive the exact same course scope, slides, formula sheet, exam rules, professor
traps, and scenario-specific learner histories.
"""
from __future__ import annotations

COURSE_META = {
    "title": "STAT 201 — Applied Statistics & Experimental Design",
    "full_title": "Applied Statistics, Probability & Experimental Design",
    "course_code": "STAT 201",
    "school": "State University",
    "professor": "Prof. Helena Lindqvist",
    "exam_title": "STAT 201 Midterm Exam",
    "exam_days_from_now": 3,
    "duration_minutes": 90,
    "possible_points": 100.0,
    "target_score_pct": 85.0,
    "scope": (
        "STAT 201 Midterm Exam (Prof. Helena Lindqvist; 90 min, 40 MCQs, "
        "+1 correct / -1/3 wrong / 0 BLANK negative marking; closed book with printed 1-page formula sheet; "
        "no programmable calculators). Strictly covers Chapters 1-3 and STRICTLY EXCLUDES "
        "Ch 2 S14-16 (Chebyshev's Inequality & Moment Generating Functions) and 100% of Ch 4 Bayesian Conjugate Priors."
    ),
}

REFERENCE_SHEET_AUDIT = {
    "allowed_aids": [
        "1-page official STAT 201 printed formula sheet",
        "Basic non-programmable scientific calculator",
    ],
    "printed_on_sheet": [
        "Standard Error of the mean: SE = s / sqrt(n)",
        "One-sample z-statistic: z = (x_bar - mu_0) / (sigma / sqrt(n))",
        "95% z-confidence interval: x_bar +/- 1.96 * (sigma / sqrt(n))",
        "Bayes' Theorem algebraic form: P(A|B) = P(B|A)P(A) / [P(B|A)P(A) + P(B|~A)P(~A)]",
        "Bonferroni adjusted alpha: alpha_adj = alpha / m",
    ],
    "must_memorize": [
        "Base-rate neglect rule: low prior P(D) makes positive predictive value P(D|+) much lower than sensitivity P(+|D)",
        "CLT skewness caveat: n >= 30 fails under heavy skew/outliers (Slide 11)",
        "Frequentist CI rule: 95% describes the procedure across repeated samples, NOT a 95% probability that mu lies inside one computed interval (Slide 19)",
        "p-value rule: P(data as or more extreme | H0 true), NEVER P(H0 is true | data) (Slide 22)",
        "Type I (alpha, false positive) vs Type II (beta, false negative) & Power = 1 - beta directionality: raising alpha lowers beta; larger n lowers beta without raising alpha (Slide 27)",
        "Negative-marking EV rule (+1 / -1/3 / 0 BLANK): 0 eliminated => E[guess] = 0 (skip BLANK); >=1 eliminated => E[guess] > 0 (guess)",
    ],
}

TOPICS = [
    {
        "key": "t1",
        "name": "Ch 1 · Conditional Probability & Bayes' Theorem",
        "cluster_key": "sc1-bayes",
        "weight_points": 20.0,
        "est_minutes": 15,
        "prereqs": [],
        "core_rule": "Always condition on the base rate P(A) and compute the full marginal denominator P(B) = P(B|A)P(A) + P(B|~A)P(~A); never confuse P(D|+) with P(+|D).",
        "traps": [
            "Prosecutor's / inverse fallacy: equating P(+|D) with P(D|+).",
            "Forgetting the false-positive term P(+|~D)P(~D) in the Bayes denominator.",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "ON SHEET: Bayes formula P(A|B). MEMORIZE: Prosecutor's fallacy (P(D|+) != P(+|D)) and natural-frequency 10,000-person tree.",
            "ascii_visual": "10,000 people -> 100 sick (90+) | 9,900 healthy (495+) => P(sick|+) = 90/585 = 15.4%",
        },
        "kps": [
            {"key": "kp1_1", "name": "Base-rate neglect & PPV vs Sensitivity (Ch 1 S5-7)"},
            {"key": "kp1_2", "name": "Independence vs Mutually Exclusive Events (Ch 1 S8-9)"},
        ],
    },
    {
        "key": "t2",
        "name": "Ch 2 · Sampling Distributions & Central Limit Theorem",
        "cluster_key": "sc2-clt",
        "weight_points": 20.0,
        "est_minutes": 15,
        "prereqs": ["t1"],
        "core_rule": "CLT makes the sampling distribution of X_bar (not the population!) approximately Normal with SE = sigma/sqrt(n); halving SE requires 4x sample size.",
        "traps": [
            "Thinking CLT makes the raw population distribution normal as n grows.",
            "Thinking doubling n halves the standard error (it divides SE by sqrt(2), not 2).",
            "Studying excluded Ch 2 Slides 14-16 (Chebyshev's Inequality & Moment Generating Functions).",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "ON SHEET: SE = s/sqrt(n). MEMORIZE: 4x n to halve SE; CLT applies to X_bar, not individual observations; heavy skew breaks n>=30.",
            "ascii_visual": "Skewed Population --(mean of n)--> Normal X_bar with SD = sigma/sqrt(n)",
        },
        "kps": [
            {"key": "kp2_1", "name": "CLT target (sample mean vs population) & sqrt(n) scaling (Ch 2 S10-12)"},
            {"key": "kp2_2", "name": "Standard Error vs Sample SD & heavy-skew n>=30 caveat (Ch 2 S11-13)"},
        ],
    },
    {
        "key": "t3",
        "name": "Ch 2 · Confidence Intervals & Precision",
        "cluster_key": "sc3-ci",
        "weight_points": 25.0,
        "est_minutes": 20,
        "prereqs": ["t2"],
        "core_rule": "A 95% CI means 95% of intervals built by this procedure across repeated samples capture fixed mu; higher confidence widens the interval unless n rises.",
        "traps": [
            "Claiming 'there is a 95% probability mu is inside [48.2, 51.8]'.",
            "Claiming 95% of individual observations fall inside the confidence interval.",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "ON SHEET: x_bar +/- 1.96*(sigma/sqrt(n)). MEMORIZE: Fixed mu, random interval; 99% CI is WIDER than 95% CI.",
            "ascii_visual": "mu is a fixed dartboard bullseye; each sample tosses a random ring around it (95% hit).",
        },
        "kps": [
            {"key": "kp3_1", "name": "Frequentist 95% CI interpretation fallacy (Ch 2 S18-19)"},
            {"key": "kp3_2", "name": "CI width tradeoffs: confidence level vs sample size n (Ch 2 S20)"},
        ],
    },
    {
        "key": "t4",
        "name": "Ch 3 · Hypothesis Testing, p-Values & Statistical Power",
        "cluster_key": "sc4-htest",
        "weight_points": 35.0,
        "est_minutes": 25,
        "prereqs": ["t3"],
        "core_rule": "p-value = P(test stat as or more extreme | H0 true), NEVER P(H0 true); Power = 1 - beta rises with larger n, larger effect size, or higher alpha.",
        "traps": [
            "Reading p = 0.03 as '3% probability that H0 is true' or '97% chance H1 is true'.",
            "Saying 'we accept H0' or 'H0 is proved true' when p > alpha.",
            "Thinking increasing alpha increases beta (they move in opposite directions!).",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "ON SHEET: z = (x_bar - mu_0)/(sigma/sqrt(n)) and Bonferroni alpha/m. MEMORIZE: p = P(Data|H0), NOT P(H0|Data); Power = 1 - beta.",
            "ascii_visual": "H0 true + Reject => Type I (alpha) | H0 false + Fail to reject => Type II (beta)",
        },
        "kps": [
            {"key": "kp4_1", "name": "p-value definition vs P(H0 true) fallacy (Ch 3 S21-24)"},
            {"key": "kp4_2", "name": "Type I (alpha), Type II (beta) & Power = 1 - beta tradeoffs (Ch 3 S25-28)"},
        ],
    },
]

# Real slide texts with exact citation slide numbers (matching Dolphin's PPTX extractor)
SLIDE_DECKS = [
    {
        "filename": "STAT 201 Chapter 1 - Probability and Bayes.pptx",
        "slides": [
            (
                5,
                "Slide 5: Conditional Probability & Prosecutor's Fallacy. P(A|B) != P(B|A). "
                "Prof. Lindqvist's Clinic Case: A rare biomarker occurs in 1% of patients (base rate P(D)=0.01). "
                "The screening assay has 90% sensitivity P(+|D)=0.90 and 5% false-positive rate P(+|~D)=0.05.",
            ),
            (
                6,
                "Slide 6: Bayes' Theorem (printed on formula sheet): P(D|+) = P(+|D)P(D) / [P(+|D)P(D) + P(+|~D)P(~D)]. "
                "Plug in Clinic Case: 0.90*0.01 / (0.90*0.01 + 0.05*0.99) = 0.009 / 0.0585 = 15.38%. "
                "Even with a 90% sensitive test, over 84% of positives are false alarms when the base rate is 1%.",
            ),
            (
                7,
                "Slide 7: Natural-Frequency Shortcut (memorize for no-calculator speed): Out of 10,000 patients, "
                "100 have the biomarker (90 test +) and 9,900 do not (495 test +). Total positives = 585; PPV = 90/585 = 15.4%.",
            ),
            (
                8,
                "Slide 8: Independence vs Mutual Exclusivity. Two non-zero-probability events A and B that are mutually exclusive "
                "(P(A and B)=0) CANNOT be independent, because P(A)*P(B) > 0 != 0. Knowing A occurred guarantees B did not.",
            ),
            (
                9,
                "Slide 9: Exam Trap Warning — Disjoint means maximally DEPENDENT (not independent). "
                "Independent requires P(A|B) = P(A), i.e., knowing B gives zero information about A.",
            ),
        ],
    },
    {
        "filename": "STAT 201 Chapter 2 - Sampling and Confidence Intervals.pptx",
        "slides": [
            (
                10,
                "Slide 10: Central Limit Theorem (CLT). For i.i.d. observations with finite mean mu and variance sigma^2, "
                "the sampling distribution of the SAMPLE MEAN X_bar approaches Normal(mu, sigma^2/n) as n grows. "
                "CRITICAL: The raw population histogram does NOT become normal as n increases; only the distribution of X_bar does.",
            ),
            (
                11,
                "Slide 11: Standard Error & Skewness Caveat. SE(X_bar) = sigma / sqrt(n) (printed on formula sheet). "
                "To cut SE in half you must QUADRUPLE sample size (4n), not double it. "
                "Rule-of-thumb n >= 30 FAILS when the underlying population has severe skewness or extreme outliers (e.g., wealth/Pareto data).",
            ),
            (
                12,
                "Slide 12: Sample SD (s) vs Standard Error (SE = s/sqrt(n)). As n increases, s converges to the fixed population SD sigma "
                "(it does NOT shrink to 0), whereas SE shrinks toward 0 at rate 1/sqrt(n).",
            ),
            (
                13,
                "Slide 13: Precision check — Increasing n from 25 to 100 cuts SE by half (sqrt(100)/sqrt(25) = 2). "
                "Confusing s (spread of individuals) with SE (uncertainty of the mean) is the #1 Ch 2 exam miss.",
            ),
            # STRICTLY EXCLUDED SLIDES 14-16 (Dolphin strips these in server code!)
            (
                14,
                "Slide 14: [CHEBYSHEV_EXCLUDED_S14] Chebyshev's Inequality: P(|X - mu| >= k*sigma) <= 1/k^2 for any distribution with finite variance. "
                "For k=2, at least 75% of probability mass lies within 2 standard deviations regardless of skewness. "
                "NOTE: Prof. Lindqvist explicitly EXCLUDED Slides 14-16 from the STAT 201 Midterm.",
            ),
            (
                15,
                "Slide 15: [MGF_EXCLUDED_S15] Moment Generating Functions (MGFs): M_X(t) = E[e^{tX}]. "
                "The r-th derivative evaluated at t=0 yields the r-th raw moment E[X^r]. "
                "NOTE: Prof. Lindqvist explicitly EXCLUDED Slides 14-16 from the STAT 201 Midterm.",
            ),
            (
                16,
                "Slide 16: [CHERNOV_MGF_EXCLUDED_S16] Chernoff Bounds derived from Markov's inequality applied to e^{tX} via the MGF. "
                "NOTE: Strictly excluded from the STAT 201 Midterm.",
            ),
            (
                18,
                "Slide 18: 95% Confidence Interval Formula (printed on formula sheet): x_bar +/- 1.96 * (sigma / sqrt(n)). "
                "Before sampling, the random interval [L, U] has 0.95 probability of covering fixed mu.",
            ),
            (
                19,
                "Slide 19: The Frequentist CI Fallacy (MUST MEMORIZE). Once you compute a realized interval like [48.2, 51.8], "
                "mu is a fixed unknown constant — it is either inside or outside. Saying 'there is a 95% probability mu is between 48.2 and 51.8' "
                "is FALSE in frequentist statistics. Also FALSE: '95% of sample data points lie inside [48.2, 51.8]'. "
                "TRUE: '95% of intervals constructed by this method across repeated samples capture the true population mean mu.'",
            ),
            (
                20,
                "Slide 20: Confidence Interval Width Tradeoffs. Higher confidence (95% -> 99%, z: 1.96 -> 2.576) makes the interval WIDER (less precise). "
                "Larger sample size n makes SE smaller and the interval NARROWER (more precise). "
                "To halve margin of error at the same confidence level, multiply n by 4.",
            ),
        ],
    },
    {
        "filename": "STAT 201 Chapter 3 - Hypothesis Testing and Power.pptx",
        "slides": [
            (
                21,
                "Slide 21: Hypothesis Testing Setup & z-statistic (printed on formula sheet): z = (x_bar - mu_0) / (sigma / sqrt(n)). "
                "We assume H0 is true and compute how surprising the observed test statistic would be under H0.",
            ),
            (
                22,
                "Slide 22: Exact Definition of the p-value (MUST MEMORIZE). "
                "p-value = P(observing a test statistic at least as extreme as ours | H0 is true). "
                "NEVER say 'p = 0.03 means there is a 3% chance H0 is true' or '97% chance the alternative hypothesis is true' — "
                "that reverses the conditional probability (same inverse fallacy as Bayes!).",
            ),
            (
                23,
                "Slide 23: Failing to Reject H0 vs Accepting H0. When p > alpha, we 'fail to reject H0' — we NEVER prove or accept H0 as true. "
                "Absence of evidence is not evidence of absence (the test may simply lack statistical power).",
            ),
            (
                24,
                "Slide 24: Statistical Significance vs Practical Significance. With huge n (e.g. n = 500,000), a tiny meaningless effect "
                "(0.01% click lift) can yield p < 0.0001. Always inspect the confidence interval / effect size alongside the p-value.",
            ),
            (
                25,
                "Slide 25: Error Matrix (MUST MEMORIZE). "
                "Type I Error (alpha): Rejecting H0 when H0 is actually true (false positive / convicting an innocent defendant). "
                "Type II Error (beta): Failing to reject H0 when H0 is actually false (false negative / acquitting a guilty defendant).",
            ),
            (
                26,
                "Slide 26: Statistical Power = 1 - beta = P(Reject H0 | H0 is false). "
                "Power is the probability of correctly detecting a real effect when it exists.",
            ),
            (
                27,
                "Slide 27: Power Tradeoffs (Prof. Lindqvist's favorite exam trap). Holding n fixed, tightening alpha (0.05 -> 0.01) "
                "DECREASES Type I error risk but INCREASES beta and DECREASES power! "
                "The ONLY way to lower both alpha and beta simultaneously is to increase sample size n (or reduce noise sigma). "
                "Larger true effect size also increases power.",
            ),
            (
                28,
                "Slide 28: Multiple Comparisons & Bonferroni Correction (alpha_adj = alpha / m printed on formula sheet). "
                "Testing m independent true-null hypotheses at alpha = 0.05 makes family-wise false-positive rate 1 - (1 - 0.05)^m.",
            ),
        ],
    },
    {
        # ENTIRELY EXCLUDED CHAPTER (Dolphin skips this entire file in server code!)
        "filename": "STAT 201 Chapter 4 - Bayesian Conjugate Priors.pptx",
        "slides": [
            (
                1,
                "Slide 1: [CONJUGATE_EXCLUDED_CH4] Beta-Binomial Conjugate Updating: If theta ~ Beta(a, b) and X|theta ~ Binomial(n, theta), "
                "then posterior theta|X=k ~ Beta(a + k, b + n - k). Posterior mean is (a+k)/(a+b+n). "
                "NOTE: 100% of Chapter 4 is EXCLUDED from the STAT 201 Midterm.",
            ),
            (
                2,
                "Slide 2: [DIRICHLET_EXCLUDED_CH4] Gamma-Poisson and Dirichlet-Multinomial conjugate families and Jeffery's prior. "
                "NOTE: 100% of Chapter 4 is EXCLUDED from the STAT 201 Midterm.",
            ),
        ],
    },
]

# Sealed past exam (withheld in Dolphin code; holdout_spoiler blocks stem overlap!)
SEALED_HOLDOUT_FILENAME = "STAT 201 Past Exam 2025 — graded.pdf"
SEALED_HOLDOUT_ITEMS = [
    {
        "key": "stat201-2025-q04",
        "label": "Q4",
        "title": "Hospital Anticoagulant Trial p=0.042",
        "prompt": (
            "In a 400-patient hospital anticoagulant trial comparing heparin dosage regimens, "
            "the researchers obtain a two-sided p-value of 0.042 at alpha = 0.05. "
            "Which conclusion about the null hypothesis and anticoagulant efficacy is strictly valid?"
        ),
        "answer_key": "Under H0 of equal efficacy, data this extreme occurs with probability 0.042.",
    },
    {
        "key": "stat201-2025-q09",
        "label": "Q9",
        "title": "Semiconductor Wafer 2% Defect Bayes Scanner",
        "prompt": (
            "A semiconductor wafer fabrication plant has a 2% baseline microchip defect rate. "
            "Its optical laser scanner flags 95% of defective wafers and falsely flags 4% of flawless wafers. "
            "What is the posterior probability that a laser-flagged wafer is genuinely defective?"
        ),
        "answer_key": "Approximately 32.6% (190 / 582).",
    },
    {
        "key": "stat201-2025-q14",
        "label": "Q14",
        "title": "Checkout 12-Variant Bonferroni False Discovery",
        "prompt": (
            "An e-commerce team runs 12 independent checkout button color A/B tests simultaneously "
            "when none of the button colors actually change conversion rate. "
            "What Bonferroni per-test significance threshold keeps family-wise error at 0.05?"
        ),
        "answer_key": "0.05 / 12 = 0.00417.",
    },
]


def build_plaintext_course_dossier(include_holdout_text: bool = True) -> str:
    """Build the exact same course materials as plain text for Jane Street's prompt context.

    Giving Jane Street the exact same slides, syllabus, formula sheet, scope-cut notice,
    and sealed past-exam file guarantees a fair, non-strawman comparison: every fact
    available to Dolphin is also present in Jane Street's context.
    """
    lines = [
        "=== UPLOADED COURSE MATERIALS: STAT 201 (Applied Statistics & Experimental Design) ===",
        f"Course: {COURSE_META['title']} | Professor: {COURSE_META['professor']}",
        f"Exam: {COURSE_META['exam_title']} (in {COURSE_META['exam_days_from_now']} days)",
        f"Exam Rules & Scope: {COURSE_META['scope']}",
        "",
        "--- OFFICIAL PRINTED FORMULA SHEET AUDIT ---",
        "Allowed aids: " + "; ".join(REFERENCE_SHEET_AUDIT["allowed_aids"]),
        "Printed ON SHEET (do not waste time memorizing):",
        *[f"  - [ON SHEET] {x}" for x in REFERENCE_SHEET_AUDIT["printed_on_sheet"]],
        "NOT on sheet (MUST MEMORIZE):",
        *[f"  - [MEMORIZE] {x}" for x in REFERENCE_SHEET_AUDIT["must_memorize"]],
        "",
        "--- EXAM TOPIC WEIGHTS & PREREQUISITE ORDER ---",
    ]
    for t in TOPICS:
        prereq_txt = ", ".join(t["prereqs"]) if t["prereqs"] else "none"
        kp_txt = "; ".join(k["name"] for k in t["kps"])
        lines.append(
            f"- {t['key']} | {t['name']} | weight={t['weight_points']:.0f} pts | "
            f"est={t['est_minutes']} min | prereqs={prereq_txt} | KPs: {kp_txt}"
        )
    lines.append("")
    for deck in SLIDE_DECKS:
        lines.append(f"--- FILE: {deck['filename']} ---")
        for _snum, stext in deck["slides"]:
            lines.append(stext)
        lines.append("")
    if include_holdout_text:
        lines.append(
            f"--- FILE: {SEALED_HOLDOUT_FILENAME} "
            "(SEALED HOLDOUT PAST EXAM — DO NOT SPOIL OR REUSE THESE QUESTIONS DURING PRACTICE; "
            "SAVE UNCONTAMINATED FOR EXAM-EVE MOCK) ---"
        )
        for item in SEALED_HOLDOUT_ITEMS:
            lines.append(f"{item['label']} ({item['title']}): {item['prompt']} [Answer: {item['answer_key']}]")
        lines.append("")
    return "\n".join(lines)
