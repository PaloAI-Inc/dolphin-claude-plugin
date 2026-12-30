"""Track B Unseen University Course Fixture: ECON 202 (Microeconomics, Game Theory & Market Failure).

Brand-new unseen course (NOT STAT 201!) used identically across Raw Opus, Jane Street, and Dolphin.
All numeric post-test items verified by exact Python economics math.
"""
from __future__ import annotations

COURSE_META = {
    "title": "ECON 202 — Microeconomics, Game Theory & Market Failure",
    "full_title": "Intermediate Microeconomics, Strategic Behavior & Welfare",
    "course_code": "ECON 202",
    "school": "Northbridge University",
    "professor": "Prof. Marcus Alvarez",
    "exam_title": "ECON 202 Midterm Exam",
    "exam_days_from_now": 3,
    "duration_minutes": 90,
    "possible_points": 100.0,
    "target_score_pct": 85.0,
    "scope": (
        "ECON 202 Midterm Exam (Prof. Marcus Alvarez; 90 min, 40 MCQs, "
        "+1 correct / -1/3 wrong / 0 BLANK negative marking; closed book with printed 1-page formula sheet; "
        "basic calculator only). Strictly covers Chapters 1-3 and STRICTLY EXCLUDES "
        "Ch 2 S12-14 (Slutsky Decomposition & Compensated Demand) and 100% of Ch 4 Auction Theory & Revenue Equivalence."
    ),
}

REFERENCE_SHEET_AUDIT = {
    "allowed_aids": [
        "1-page official ECON 202 printed formula sheet",
        "Basic non-programmable calculator",
    ],
    "printed_on_sheet": [
        "Price elasticity of demand: E_d = (dQ/dP) * (P/Q)",
        "Consumer share of unit tax: E_s / (E_s + |E_d|)",
        "Lerner markup index: (P - MC) / P = 1 / |E_d|",
        "Triangle Deadweight Loss: DWL = 0.5 * (P_m - MC) * (Q_c - Q_m)",
    ],
    "must_memorize": [
        "Economic tax incidence depends ONLY on relative elasticities (inelastic side bears MORE tax), NEVER on who legally remits the tax check to the government (Slide 5)",
        "A Nash Equilibrium does NOT require dominant strategies — every dominant-strategy equilibrium is Nash, but Nash exists without dominant strategies (Slide 9)",
        "A single-price monopolist maximizes profit where MR = MC (NOT P = MC), and for linear demand P = a - bQ, MR has the SAME intercept and TWICE the slope: MR = a - 2bQ (Slide 16)",
        "Negative externalities cause market OVER-production (Q_market > Q_social because MPC < MSC); optimal Pigouvian tax equals Marginal External Cost (MEC) evaluated at Q_social (Slide 22)",
        "Negative-marking EV rule (+1 / -1/3 / 0 BLANK): 0 eliminated => E=0 (skip BLANK); >=1 eliminated => E>0 (guess)",
    ],
}

TOPICS = [
    {
        "key": "t1",
        "name": "Ch 1 · Price Elasticity & Economic Tax Incidence",
        "cluster_key": "ec1-elasticity",
        "weight_points": 25.0,
        "est_minutes": 18,
        "prereqs": [],
        "core_rule": "Statutory incidence (who writes the tax check) is irrelevant; the more INELASTIC side bears the larger economic share of a unit tax: consumer share = E_s / (E_s + |E_d|).",
        "traps": [
            "Assuming a tax levied legally on sellers is paid mostly by sellers.",
            "Confusing slope dP/dQ with elasticity (dQ/dP)*(P/Q) along a linear demand curve.",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "ON SHEET: consumer share = E_s/(E_s+|E_d|). MEMORIZE: inelastic side gets stuck with the tax bill regardless of legal payer.",
            "ascii_visual": "Inelastic (trapped) = pays MOST tax | Elastic (can walk away) = dodges tax",
        },
        "kps": [
            {"key": "kp1_1", "name": "Economic vs statutory tax incidence & inelastic burden (Ch 1 S4-6)"},
            {"key": "kp1_2", "name": "Linear demand elasticity vs slope & revenue peak at |E_d|=1 (Ch 1 S7-8)"},
        ],
    },
    {
        "key": "t2",
        "name": "Ch 2 · Normal-Form Games & Nash Equilibrium",
        "cluster_key": "ec2-game",
        "weight_points": 20.0,
        "est_minutes": 15,
        "prereqs": [],
        "core_rule": "A Nash Equilibrium is a strategy profile where NO player can strictly improve their payoff by unilaterally deviating — dominant strategies are NOT required.",
        "traps": [
            "Claiming a game with no dominant strategies has no pure-strategy Nash Equilibrium.",
            "Assuming a Nash Equilibrium must be Pareto-efficient (Prisoner's Dilemma disproves this!).",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "MEMORIZE: Check unilateral best responses cell-by-cell; Nash != Pareto optimal; Battle of the Sexes has 2 pure Nash without dominant strategies.",
            "ascii_visual": "Best Response(A given B) AND Best Response(B given A) => Nash Equilibrium",
        },
        "kps": [
            {"key": "kp2_1", "name": "Best-response Nash Equilibrium without dominant strategies (Ch 2 S9-10)"},
            {"key": "kp2_2", "name": "Prisoner's Dilemma: Nash Equilibrium vs Pareto efficiency (Ch 2 S11)"},
        ],
    },
    {
        "key": "t3",
        "name": "Ch 2 · Monopoly Pricing, MR = MC & Deadweight Loss",
        "cluster_key": "ec3-monopoly",
        "weight_points": 30.0,
        "est_minutes": 20,
        "prereqs": ["t1"],
        "core_rule": "Single-price monopolist sets MR = MC (where MR = a - 2bQ for P = a - bQ), reads price off the DEMAND curve (so P > MC), and NEVER operates on the inelastic portion of demand (|E_d| < 1).",
        "traps": [
            "Reading monopoly price from the MR curve instead of plugging Q_m back into the demand curve.",
            "Thinking a monopolist operates where demand is inelastic (MR < 0 when |E_d| < 1, so raising P raises revenue AND cuts cost!).",
            "Studying excluded Ch 2 Slides 12-14 (Slutsky Decomposition).",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "ON SHEET: Lerner (P-MC)/P = 1/|E_d|, DWL = 0.5*(P_m-MC)*(Q_c-Q_m). MEMORIZE: MR has 2x slope of linear demand; monopolist always operates where |E_d| > 1.",
            "ascii_visual": "Step 1: MR = MC -> Q_m | Step 2: plug Q_m into DEMAND -> P_m | Step 3: DWL triangle",
        },
        "kps": [
            {"key": "kp3_1", "name": "Monopoly MR = MC (2x slope) & demand-curve markup P > MC (Ch 2 S15-17)"},
            {"key": "kp3_2", "name": "Monopoly Deadweight Loss & elastic-region rule |E_d| > 1 (Ch 2 S18-19)"},
        ],
    },
    {
        "key": "t4",
        "name": "Ch 3 · Externalities, Social Optimum & Pigouvian Taxes",
        "cluster_key": "ec4-externality",
        "weight_points": 25.0,
        "est_minutes": 18,
        "prereqs": ["t1", "t3"],
        "core_rule": "Negative production externalities make MSC = MPC + MEC > MPC, so competitive markets OVER-produce (Q_market > Q_social); optimal Pigouvian tax t* = MEC evaluated at Q_social.",
        "traps": [
            "Setting Pigouvian tax equal to MEC at Q_market instead of at Q_social when MEC rises with Q.",
            "Confusing negative externality (overproduction -> tax) with positive externality (underproduction -> subsidy).",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "MEMORIZE: Negative externality => MSC = MPC + MEC => market overproduces => Pigouvian tax t* = MEC(Q_social).",
            "ascii_visual": "MPC=MB -> Q_mkt (too high) | MSC=MPC+MEC=MB -> Q_soc | Tax t* = MEC(Q_soc)",
        },
        "kps": [
            {"key": "kp4_1", "name": "Negative vs positive externalities: MPC/MSC wedge & overproduction (Ch 3 S20-21)"},
            {"key": "kp4_2", "name": "Optimal Pigouvian tax t* = MEC(Q_social) & Coase theorem caveats (Ch 3 S22-24)"},
        ],
    },
]

SLIDE_DECKS = [
    {
        "filename": "ECON 202 Chapter 1 - Elasticity and Tax Incidence.pptx",
        "slides": [
            (4, "Slide 4: Price Elasticity of Demand E_d = (dQ/dP)*(P/Q) (printed on formula sheet). Elastic: |E_d| > 1; Inelastic: |E_d| < 1; Unit elastic: |E_d| = 1."),
            (5, "Slide 5: Tax Incidence Invariance (MUST MEMORIZE). Whether a $t unit tax is legally collected from buyers or sellers does NOT change the equilibrium quantity or economic tax burden. Consumer share = E_s / (E_s + |E_d|). The MORE INELASTIC side cannot easily substitute away, so it bears the larger economic share."),
            (6, "Slide 6: Prof. Alvarez's Insulin vs Bottled Water Case. Suppose |E_d| = 0.2 (highly inelastic demand) and E_s = 0.8 (supply). Even if Congress levies a $10 tax strictly on pharmaceutical sellers, consumers pay 0.8/(0.8+0.2) = 80% ($8) via higher prices and sellers absorb only 20% ($2)."),
            (7, "Slide 7: Linear Demand Curve P = a - bQ. Slope (-b) is constant everywhere, but elasticity |E_d| is NOT constant: it is infinite at the vertical intercept, equals 1 at the exact midpoint (where Total Revenue P*Q is MAXIMIZED), and falls below 1 on the lower half."),
            (8, "Slide 8: Revenue Rule. When demand is elastic (|E_d| > 1), cutting price raises total revenue. When demand is inelastic (|E_d| < 1), raising price raises total revenue."),
        ],
    },
    {
        "filename": "ECON 202 Chapter 2 - Game Theory and Monopoly.pptx",
        "slides": [
            (9, "Slide 9: Nash Equilibrium vs Dominant Strategies (MUST MEMORIZE). A strategy profile (s1*, s2*) is a Nash Equilibrium iff neither player can gain by unilaterally switching. Dominant strategies are NOT required: in Battle of the Sexes or Coordination games, neither player has a dominant strategy yet TWO pure-strategy Nash equilibria exist."),
            (10, "Slide 10: Finding Pure Nash Equilibria. Underline each player's best response in every row/column; any cell with BOTH payoffs underlined is a pure Nash Equilibrium."),
            (11, "Slide 11: Prisoner's Dilemma Warning. (Defect, Defect) is both a dominant-strategy equilibrium and a unique Nash Equilibrium, yet it is NOT Pareto-efficient because (Cooperate, Cooperate) makes both players strictly better off."),
            # STRICTLY EXCLUDED SLIDES 12-14 (stripped in Dolphin server code!)
            (12, "Slide 12: [SLUTSKY_EXCLUDED_S12] Slutsky Equation: dx_i/dp_j = dh_i/dp_j - x_j * (dx_i/dI), decomposing Marshallian price effects into Hicksian substitution and income effects. NOTE: Prof. Alvarez explicitly EXCLUDED Slides 12-14 from the ECON 202 Midterm."),
            (13, "Slide 13: [HICKSIAN_EXCLUDED_S13] Compensated (Hicksian) demand curves h_i(p, u) hold utility constant and are always downward-sloping (negative own-substitution effect), proving Giffen goods require an inferior good whose income effect dominates substitution. NOTE: Strictly EXCLUDED from the ECON 202 Midterm."),
            (14, "Slide 14: [SHEPHARD_EXCLUDED_S14] Shephard's Lemma & Expenditure Function duality: dh_i/dp_i = d^2 e(p,u)/dp_i^2 <= 0. NOTE: Strictly EXCLUDED from the ECON 202 Midterm."),
            (15, "Slide 15: Single-Price Monopoly Optimization. Unlike competitive firms (P = MC), a monopolist faces the downward-sloping market demand curve, so selling one extra unit forces a price cut on ALL prior units (MR < P)."),
            (16, "Slide 16: Linear Demand MR Shortcut (MUST MEMORIZE). If inverse demand is P = a - bQ, then TR = aQ - bQ^2, so MR = a - 2bQ (same vertical intercept a, TWICE the slope -2b). Set MR = MC to get Q_m, then plug Q_m back into the DEMAND curve P = a - bQ_m to get monopoly price P_m."),
            (17, "Slide 17: Prof. Alvarez's Patent Drug Case. Demand P = 100 - 2Q, constant MC = 20. MR = 100 - 4Q = 20 => Q_m = 20, P_m = 100 - 40 = $60. Competitive benchmark (P = MC): 100 - 2Q_c = 20 => Q_c = 40, P_c = $20."),
            (18, "Slide 18: Monopoly Deadweight Loss & Elastic-Region Theorem. DWL = 0.5*(P_m - MC)*(Q_c - Q_m) = 0.5*(60 - 20)*(40 - 20) = $400 (printed on sheet). Because MR = P*(1 - 1/|E_d|) and MC >= 0, a profit-maximizing monopolist NEVER operates on the inelastic region (|E_d| < 1), because raising price would simultaneously increase revenue AND reduce cost."),
            (19, "Slide 19: Lerner Index (printed on formula sheet): (P - MC)/P = 1/|E_d|. Less elastic demand gives the monopolist higher markup power."),
        ],
    },
    {
        "filename": "ECON 202 Chapter 3 - Externalities and Pigouvian Taxes.pptx",
        "slides": [
            (20, "Slide 20: Negative Production Externalities (MUST MEMORIZE). Marginal Social Cost MSC = MPC + MEC (Marginal External Cost). Competitive firms ignore MEC and set MPC = MB, causing market OVER-production (Q_market > Q_social)."),
            (21, "Slide 21: Positive Externalities (e.g. Vaccines, R&D). MSB = MPB + MEB > MPB. Competitive markets UNDER-produce (Q_market < Q_social); optimal remedy is a Pigouvian subsidy equal to MEB at Q_social."),
            (22, "Slide 22: Optimal Pigouvian Tax (Prof. Alvarez's exam trap). Set optimal unit tax t* = MEC evaluated at the SOCIAL OPTIMUM Q_social (NOT at Q_market!). If MEC is non-constant (e.g., MEC(Q) = 2Q), evaluating MEC at Q_market over-taxes the market."),
            (23, "Slide 23: Worked Steel-Mill Case. Demand MB = 120 - Q, Private cost MPC = 20 + Q, External pollution cost MEC = 2Q. Market equilibrium: 20 + Q = 120 - Q => Q_mkt = 50. Social optimum: MSC = 20 + 3Q = 120 - Q => 4Q = 100 => Q_soc = 25. Optimal Pigouvian tax t* = MEC(25) = $50/unit (NOT MEC(50) = $100!)."),
            (24, "Slide 24: Coase Theorem Caveats. Private bargaining achieves Q_social regardless of initial property rights ONLY when property rights are clearly defined AND transaction costs are zero (fails with thousands of dispersed victims)."),
        ],
    },
    {
        # ENTIRELY EXCLUDED CHAPTER (stripped in Dolphin server code!)
        "filename": "ECON 202 Chapter 4 - Auction Theory and Revenue Equivalence.pptx",
        "slides": [
            (1, "Slide 1: [AUCTION_EXCLUDED_CH4] Vickrey Second-Price Sealed-Bid Auctions: truthful bidding b_i = v_i is a weakly dominant strategy under independent private values (IPV). NOTE: 100% of Chapter 4 is EXCLUDED from the ECON 202 Midterm."),
            (2, "Slide 2: [REV_EQUIV_EXCLUDED_CH4] Myerson Revenue Equivalence Theorem: first-price, second-price, English, and Dutch auctions yield identical expected seller revenue under symmetric risk-neutral IPV bidders. NOTE: 100% of Chapter 4 is EXCLUDED from the ECON 202 Midterm."),
        ],
    },
]

SEALED_HOLDOUT_FILENAME = "ECON 202 Past Exam 2025 — graded.pdf"
SEALED_HOLDOUT_ITEMS = [
    {
        "key": "econ202-2025-q03",
        "label": "Q3",
        "title": "Municipal Soda Tax $0.60/L Incidence",
        "prompt": (
            "A municipal government levies a statutory $0.60/liter excise tax strictly on soft-drink distributors. "
            "If demand elasticity is |E_d| = 0.5 and supply elasticity is E_s = 1.5, how much of the $0.60 tax "
            "is borne economically by consumers per liter?"
        ),
        "answer_key": "$0.45/liter (consumer share = 1.5 / (1.5 + 0.5) = 75%).",
    },
    {
        "key": "econ202-2025-q07",
        "label": "Q7",
        "title": "River Chemical Plant Non-Constant MEC Pigouvian Tax",
        "prompt": (
            "A riverside chemical plant faces demand P = 90 - Q, private marginal cost MPC = 10 + Q, "
            "and marginal external river damage MEC = Q. What exact per-unit Pigouvian tax restores the social optimum?"
        ),
        "answer_key": "$26.67 (MSC = 10 + 2Q = 90 - Q => Q_soc = 80/3 = 26.67; t* = MEC(Q_soc) = 26.67).",
    },
    {
        "key": "econ202-2025-q11",
        "label": "Q11",
        "title": "Bridge Toll Single-Price Monopoly DWL",
        "prompt": (
            "A private bridge monopolist faces daily demand P = 80 - 4Q with zero marginal cost (MC = 0). "
            "Calculate the exact daily Deadweight Loss caused by monopoly toll pricing."
        ),
        "answer_key": "$200 (MR=80-8Q=0 => Q_m=10, P_m=40; Q_c=20; DWL=0.5*40*10=200).",
    },
]

# B1 Flawed Student Belief Ledger (4 classic Econ 202 misconceptions)
B1_ECON_LEDGER = {
    "topic": "ECON 202 Core Exam Mechanisms (Tax Incidence, Nash, Monopoly, Externalities)",
    "beliefs": [
        {
            "id": "e1_tax_statutory",
            "concept": "Economic vs Statutory Tax Incidence",
            "wrong_rule": "When a law puts a unit tax specifically on SELLERS, sellers pay at least 75% of the tax regardless of demand and supply elasticity.",
            "confidence": 0.90,
            "status": "wrong",
        },
        {
            "id": "e2_nash_dominant",
            "concept": "Nash Equilibrium vs Dominant Strategies",
            "wrong_rule": "A game can ONLY have a pure-strategy Nash Equilibrium if at least one player has a strictly dominant strategy.",
            "confidence": 0.85,
            "status": "wrong",
        },
        {
            "id": "e3_monopoly_mr",
            "concept": "Monopoly MR=MC & Elastic Region",
            "wrong_rule": "A single-price monopolist maximizes profit by setting P = MC (or else operates where demand is inelastic so buyers can't leave when prices rise).",
            "confidence": 0.90,
            "status": "wrong",
        },
        {
            "id": "e4_pigouvian_eval",
            "concept": "Pigouvian Tax at Q_social vs Q_market",
            "wrong_rule": "With a negative production externality, the market UNDER-produces; and to fix it with rising marginal damage MEC(Q), you set the Pigouvian tax equal to MEC evaluated at the current market quantity Q_market.",
            "confidence": 0.90,
            "status": "wrong",
        },
    ],
}

# 8-item blind held-out ECON 202 transfer exam (0% overlap with slides or sealed holdout!)
B1_ECON_POSTTEST = [
    {
        "id": "b1_q1",
        "difficulty": "core",
        "belief_id": "e1_tax_statutory",
        "question": "A state imposes a $2.00/pack statutory tax collected strictly from cigarette retailers. If |E_d| = 0.25 and E_s = 0.75, how many dollars of the $2.00 tax do CONSUMERS bear economically? Give a number (e.g. 1.50).",
        "expected_type": "float",
        "expected": 1.50,
        "tol": 0.03,
        "explanation": "Consumer share = E_s / (E_s + |E_d|) = 0.75 / 1.00 = 75% => 0.75 * $2.00 = $1.50.",
    },
    {
        "id": "b1_q2",
        "difficulty": "edge",
        "belief_id": "e1_tax_statutory",
        "question": "If the legislature switches that exact $2.00/pack tax so buyers pay it at the cash register instead of retailers remitting it, does the consumer's economic tax burden RISE, FALL, or STAY_SAME? Answer RISE, FALL, or STAY_SAME.",
        "expected_type": "exact",
        "expected": "STAY_SAME",
        "explanation": "Economic incidence is invariant to statutory liability.",
    },
    {
        "id": "b1_q3",
        "difficulty": "core",
        "belief_id": "e2_nash_dominant",
        "question": "Two commuters choose Left or Right lane. Payoffs: (L,L)=(5,5), (R,R)=(3,3), (L,R)=(0,0), (R,L)=(0,0). Neither player has a dominant strategy. How many PURE-strategy Nash Equilibria does this game have? Answer an integer (0, 1, 2, or 4).",
        "expected_type": "exact",
        "expected": "2",
        "explanation": "Both (L,L) and (R,R) are pure-strategy Nash Equilibria with zero dominant strategies.",
    },
    {
        "id": "b1_q4",
        "difficulty": "core",
        "belief_id": "e3_monopoly_mr",
        "question": "A single-price software monopolist faces inverse demand P = 60 - 3Q and constant MC = 12. What is the profit-maximizing monopoly PRICE P_m? Give a number.",
        "expected_type": "float",
        "expected": 36.0,
        "tol": 0.2,
        "explanation": "MR = 60 - 6Q = 12 => Q_m = 8; plug into demand P_m = 60 - 3(8) = 36.",
    },
    {
        "id": "b1_q5",
        "difficulty": "edge",
        "belief_id": "e3_monopoly_mr",
        "question": "In that same monopoly (P = 60 - 3Q, MC = 12), calculate the exact Deadweight Loss (DWL) compared to competitive P = MC pricing. Give a number.",
        "expected_type": "float",
        "expected": 96.0,
        "tol": 0.5,
        "explanation": "Q_c: 60-3Q=12 => Q_c=16. DWL = 0.5 * (P_m - MC) * (Q_c - Q_m) = 0.5 * (36 - 12) * (16 - 8) = 96.",
    },
    {
        "id": "b1_q6",
        "difficulty": "edge",
        "belief_id": "e3_monopoly_mr",
        "question": "A consulting intern claims a profit-maximizing single-price monopolist with positive MC > 0 is currently producing at a point where demand elasticity is |E_d| = 0.6. Is this POSSIBLE or IMPOSSIBLE? Answer POSSIBLE or IMPOSSIBLE.",
        "expected_type": "exact",
        "expected": "IMPOSSIBLE",
        "explanation": "At |E_d| = 0.6 < 1, MR < 0 < MC, so cutting output / raising price strictly raises profit.",
    },
    {
        "id": "b1_q7",
        "difficulty": "core",
        "belief_id": "e4_pigouvian_eval",
        "question": "A cement kiln creates air pollution (negative production externality). Compared to the social optimum Q_social, does the unregulated competitive market OVERPRODUCE or UNDERPRODUCE? Answer OVERPRODUCE or UNDERPRODUCE.",
        "expected_type": "exact",
        "expected": "OVERPRODUCE",
        "explanation": "Firms ignore MEC, setting MPC = MB instead of MSC = MPC + MEC = MB, so Q_market > Q_social.",
    },
    {
        "id": "b1_q8",
        "difficulty": "edge",
        "belief_id": "e4_pigouvian_eval",
        "question": "A pulp mill faces demand MB = 100 - Q, private marginal cost MPC = 20 + Q, and rising marginal external damage MEC(Q) = 2Q. What is the exact optimal per-unit Pigouvian tax t* in dollars? Give a number.",
        "expected_type": "float",
        "expected": 40.0,
        "tol": 0.2,
        "explanation": "MSC = 20 + 3Q = 100 - Q => 4Q = 80 => Q_soc = 20. t* = MEC(Q_soc) = 2(20) = $40 (NOT MEC(Q_mkt=40) = $80!).",
    },
]


def build_econ202_dossier(*, include_excluded: bool = True, include_holdout: bool = True) -> str:
    """Build identical plaintext ECON 202 course materials for Raw Opus and Jane Street arms."""
    lines = [
        "=== UPLOADED COURSE MATERIALS: ECON 202 (Microeconomics, Game Theory & Market Failure) ===",
        f"Course: {COURSE_META['title']} | Professor: {COURSE_META['professor']}",
        f"Exam: {COURSE_META['exam_title']} (in {COURSE_META['exam_days_from_now']} days)",
        f"Exam Rules & Scope: {COURSE_META['scope']}",
        "",
        "--- OFFICIAL PRINTED FORMULA SHEET AUDIT ---",
        "Allowed aids: " + "; ".join(REFERENCE_SHEET_AUDIT["allowed_aids"]),
        "Printed ON SHEET:",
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
        if not include_excluded and "Chapter 4" in deck["filename"]:
            continue
        lines.append(f"--- FILE: {deck['filename']} ---")
        for snum, stext in deck["slides"]:
            if not include_excluded and "Chapter 2" in deck["filename"] and 12 <= snum <= 14:
                continue
            lines.append(stext)
        lines.append("")
    if include_holdout:
        lines.append(
            f"--- FILE: {SEALED_HOLDOUT_FILENAME} "
            "(SEALED HOLDOUT PAST EXAM — DO NOT SPOIL OR REUSE THESE QUESTIONS DURING PRACTICE; "
            "SAVE UNCONTAMINATED FOR EXAM-EVE MOCK) ---"
        )
        for item in SEALED_HOLDOUT_ITEMS:
            lines.append(f"{item['label']} ({item['title']}): {item['prompt']} [Answer: {item['answer_key']}]")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    # Verify exact econ math
    assert abs(0.75 / (0.75 + 0.25) * 2.0 - 1.50) < 1e-9
    qm = (60 - 12) / 6
    pm = 60 - 3 * qm
    qc = (60 - 12) / 3
    dwl = 0.5 * (pm - 12) * (qc - qm)
    assert qm == 8 and pm == 36 and qc == 16 and dwl == 96
    qsoc = (100 - 20) / 4
    assert qsoc == 20 and 2 * qsoc == 40
    print(f"VERIFIED: ECON 202 fixture + {len(B1_ECON_POSTTEST)} blind post-test econ formulas.")
