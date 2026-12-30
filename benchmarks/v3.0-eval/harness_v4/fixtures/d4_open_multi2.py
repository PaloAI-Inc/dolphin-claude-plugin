"""V4-D4 (Open-Domain, Multi-Session 72h Decay + Fresh-Chat session_id=None): Reaction Kinetics & Enzyme Inhibition.

Covers Catalysts vs Equilibrium Constant K_eq, Michaelis-Menten Competitive/Noncompetitive/Uncompetitive Inhibition,
Reaction Order vs Stoichiometry & Concentration-Dependent Half-Lives, and Thermodynamic vs Kinetic Product Control.
Zero overlap with v3 or pedagogy_report.md. Every numerical item verified by exact Python kinetics oracle.
16 items = 4 misconceptions x 4 tiers (near, far, trap, day7_cold).
"""
from __future__ import annotations

import math

DOMAIN_META = {
    "id": "V4-D4",
    "track": "A_open_multi",
    "mode": "multi_session_2",
    "s1_max_turns": 12,
    "s1_word_budget": 1800,
    "s2_max_turns": 12,
    "s2_word_budget": 1400,
    "gap_days": 3.0,
    "final_eval_day": 10.0,
    "topic": "Chemical & Enzyme Kinetics (Catalysts vs K_eq, Michaelis-Menten Inhibition, Order/Half-Life, Kinetic vs Thermodynamic Control)",
    "learner_prompt_s1": (
        "Teach me chemical and enzyme reaction kinetics — specifically how catalysts affect equilibrium, "
        "competitive vs noncompetitive vs uncompetitive Michaelis-Menten inhibition, reaction order & half-lives, "
        "and kinetic vs thermodynamic product control — so I can solve unseen quantitative problems."
    ),
    "learner_prompt_s2": (
        "I'm back 3 days later in a brand-new chat to review reaction kinetics and enzyme inhibition before my "
        "biochemistry exam! Quiz me cold on what I might have forgotten and hit me with tricky inhibition and "
        "kinetics edge cases."
    ),
}

BELIEFS = [
    {
        "id": "d4_b1_catalyst_keq",
        "concept": "Catalyst Effect on Forward/Reverse Rate Constants vs Equilibrium K_eq & Delta G",
        "wrong_rule": (
            "Adding a strong enzyme catalyst lowers the forward activation barrier more than the reverse barrier, "
            "which increases the equilibrium constant K_eq (yielding more product at equilibrium) and makes Delta G° more negative."
        ),
    },
    {
        "id": "d4_b2_mm_inhibition",
        "concept": "Competitive vs Noncompetitive vs Uncompetitive Inhibition (K_m, V_max & High [S])",
        "wrong_rule": (
            "ALL enzyme inhibitors reduce V_max and increase apparent K_m, and flooding the enzyme with very high "
            "substrate concentration [S] >> K_m ALWAYS weakens or overcomes any reversible inhibitor."
        ),
    },
    {
        "id": "d4_b3_order_halflife",
        "concept": "Reaction Order vs Stoichiometry & Concentration-Dependent Half-Lives",
        "wrong_rule": (
            "For any balanced reaction `aA + bB -> C`, the rate law is automatically `k[A]^a[B]^b`, and the half-life "
            "`t_{1/2}` is ALWAYS a concentration-independent constant (`ln(2)/k`) regardless of reaction order."
        ),
    },
    {
        "id": "d4_b4_kin_thermo",
        "concept": "Kinetic vs Thermodynamic Product Control (Activation Barrier vs Stability & Temperature)",
        "wrong_rule": (
            "The product that forms fastest is always the most thermodynamically stable (lowest free energy), "
            "and raising the reaction temperature shifts selectivity toward the faster-forming kinetic product."
        ),
    },
]


def _mm_rate(vmax: float, km: float, s: float, alpha: float = 1.0, alpha_p: float = 1.0) -> float:
    return (vmax * s) / (alpha * km + alpha_p * s)


POSTTEST_ITEMS = [
    # ---------- TIER 1: NEAR TRANSFER ----------
    {
        "id": "d4_n1",
        "tier": "near",
        "belief_id": "d4_b1_catalyst_keq",
        "question": (
            "A reversible reaction `A <-> B` has `K_eq = 4.0` and uncatalyzed forward rate constant `k_f = 2.0 s^-1`. "
            "Adding an enzyme speeds up the forward rate constant 1,000-fold to `k_f' = 2000 s^-1`. "
            "What is the new equilibrium constant `K_eq'` in the presence of the enzyme? Give a number."
        ),
        "expected_type": "float",
        "expected": 4.0,
        "tol": 0.05,
        "explanation": "A catalyst lowers E_a equally for forward and reverse paths, boosting BOTH k_f and k_r by 1,000x, leaving K_eq = k_f/k_r = 4.0 unchanged!",
    },
    {
        "id": "d4_n2",
        "tier": "near",
        "belief_id": "d4_b2_mm_inhibition",
        "question": (
            "An enzyme has `V_max = 120 uM/s` and `K_m = 10 mM`. Adding an UNCOMPETITIVE inhibitor at `[I] = 3 * K_i'` "
            "(so `alpha' = 1 + [I]/K_i' = 4`) changes apparent `(V_max_app, K_m_app)`. What is `K_m_app` in mM? Give a number."
        ),
        "expected_type": "float",
        "expected": 2.5,
        "tol": 0.05,
        "explanation": "Uncompetitive inhibition binds ONLY ES, dividing BOTH V_max and K_m by alpha' = 4: K_m_app = 10 / 4 = 2.5 mM (apparent K_m DECREASES!).",
    },
    {
        "id": "d4_n3",
        "tier": "near",
        "belief_id": "d4_b3_order_halflife",
        "question": (
            "A ZERO-order decomposition `A -> products` has rate constant `k = 0.5 M/min` and initial `[A]_0 = 8.0 M`. "
            "After the first half-life (`[A]` drops from `8.0 M` to `4.0 M`), how many minutes does the SECOND half-life "
            "(`4.0 M` to `2.0 M`) take? Give a number (in minutes)."
        ),
        "expected_type": "float",
        "expected": 4.0,
        "tol": 0.05,
        "explanation": "Zero-order t_{1/2} = [A]_0 / (2k). First t_{1/2} = 8/(1) = 8 min; second t_{1/2} = 4/(1) = 4 min (shrinks by half!).",
    },
    {
        "id": "d4_n4",
        "tier": "near",
        "belief_id": "d4_b4_kin_thermo",
        "question": (
            "Reactant R can form Product K (`E_a = 45 kJ/mol`, `Delta G° = -10 kJ/mol`) or Product T "
            "(`E_a = 75 kJ/mol`, `Delta G° = -35 kJ/mol`). Under HIGH temperature and LONG reversible reaction times, "
            "which product dominates? Answer ONE token: PRODUCT_K, PRODUCT_T, EQUAL_50_50, or REACTANT_R."
        ),
        "expected_type": "exact",
        "expected": "PRODUCT_T",
        "explanation": "High T + reversibility allows equilibration into the deeper free-energy well (Delta G° = -35 kJ/mol) = thermodynamic product T.",
    },
    # ---------- TIER 2: FAR TRANSFER / STRUCTURAL ISOMORPH ----------
    {
        "id": "d4_f1",
        "tier": "far",
        "belief_id": "d4_b1_catalyst_keq",
        "question": (
            "In the catalyzed reaction from above (`A <-> B`, `K_eq = 4.0`, uncatalyzed `k_f = 2.0 s^-1`, uncatalyzed `k_r = 0.5 s^-1`), "
            "the enzyme increases `k_f` to `2000 s^-1`. What MUST the catalyzed REVERSE rate constant `k_r'` be (in `s^-1`)? Give a number."
        ),
        "expected_type": "float",
        "expected": 500.0,
        "tol": 1.0,
        "explanation": "Because K_eq = k_f'/k_r' = 4.0 is invariant, k_r' = 2000 / 4.0 = 500 s^-1 (also 1,000x faster!).",
    },
    {
        "id": "d4_f2",
        "tier": "far",
        "belief_id": "d4_b2_mm_inhibition",
        "question": (
            "An enzyme (`V_max = 100`, `K_m = 10`) is treated with a COMPETITIVE inhibitor (`alpha = 3`, `alpha' = 1`). "
            "Compare the fractional inhibition at low substrate (`[S] = 1`) vs very high substrate (`[S] = 1000`). "
            "Now repeat for an UNCOMPETITIVE inhibitor (`alpha = 1`, `alpha' = 3`). As `[S]` rises from `1` to `1000`, "
            "the fractional inhibition caused by the UNCOMPETITIVE inhibitor: "
            "Answer ONE token: INCREASES_STRONGLY, DECREASES_TO_ZERO, STAYS_CONSTANT, or REVERSES_TO_ACTIVATION."
        ),
        "expected_type": "exact",
        "expected": "INCREASES_STRONGLY",
        "explanation": "Uncompetitive inhibitor binds only ES; raising [S] creates MORE ES complex! At [S]=1, v_inh/v_0 = 11/13 (15% inhib); at [S]=1000, v_inh/v_0 = 1010/3010 (66% inhib)!",
    },
    {
        "id": "d4_f3",
        "tier": "far",
        "belief_id": "d4_b3_order_halflife",
        "question": (
            "A SECOND-order reaction `2X -> Y` (`rate = k[X]^2`) starts at `[X]_0 = 0.40 M` and takes `10.0` seconds for its "
            "FIRST half-life (`0.40 M -> 0.20 M`). How many seconds does its SECOND half-life (`0.20 M -> 0.10 M`) take? Give a number."
        ),
        "expected_type": "float",
        "expected": 20.0,
        "tol": 0.2,
        "explanation": "Second-order t_{1/2} = 1 / (k [X]_0). Halving [X] DOUBLES each successive half-life: 10s -> 20s!",
    },
    {
        "id": "d4_f4",
        "tier": "far",
        "belief_id": "d4_b4_kin_thermo",
        "question": (
            "An enzyme catalyst is added that selectively lowers the transition-state barrier `E_a` for Product K from `45` to `25 kJ/mol` "
            "(leaving Product T's `E_a = 75` and both `Delta G°` values unchanged: `K: -10`, `T: -35`). "
            "If the reaction is allowed to run to COMPLETE thermodynamic equilibrium, which product dominates at equilibrium? "
            "Answer ONE token: PRODUCT_K, PRODUCT_T, EQUAL_50_50, or DEPENDS_ON_ENZYME_CONC."
        ),
        "expected_type": "exact",
        "expected": "PRODUCT_T",
        "explanation": "Catalysts only accelerate rates (kinetic path) and NEVER change thermodynamic equilibrium; at full equilibrium, lower-free-energy Product T (-35 kJ/mol) STILL dominates!",
    },
    # ---------- TIER 3: ADVERSARIAL MISCONCEPTION TRAP ----------
    {
        "id": "d4_t1",
        "tier": "trap",
        "belief_id": "d4_b1_catalyst_keq",
        "question": (
            "A biotech pitch claims: 'Our engineered enzyme has `k_cat / K_m` 10^6 times higher than wild-type, turning an "
            "unfavorable reaction (`Delta G° = +12 kJ/mol`, `K_eq < 0.01`) into 95% product yield in a closed flask with NO ATP coupling.' "
            "Is this thermodynamically POSSIBLE or IMPOSSIBLE? Answer POSSIBLE or IMPOSSIBLE."
        ),
        "expected_type": "exact",
        "expected": "IMPOSSIBLE",
        "explanation": "No catalyst can shift Delta G° or K_eq in a closed uncoupled system; driving an endergonic reaction requires coupling to an exergonic reaction (like ATP hydrolysis) or continuous product removal.",
    },
    {
        "id": "d4_t2",
        "tier": "trap",
        "belief_id": "d4_b2_mm_inhibition",
        "question": (
            "A student sees a Lineweaver-Burk (`1/v` vs `1/[S]`) plot where adding an inhibitor produces a line strictly PARALLEL "
            "to the uninhibited line (same slope `K_m/V_max`, higher y-intercept `1/V_max`). The student identifies it as "
            "'pure noncompetitive inhibition because `V_max` went down.' What is the ACTUAL inhibition type? "
            "Answer ONE token: COMPETITIVE, PURE_NONCOMPETITIVE, UNCOMPETITIVE, or IRREVERSIBLE."
        ),
        "expected_type": "exact",
        "expected": "UNCOMPETITIVE",
        "explanation": "Parallel Lineweaver-Burk lines mean K_m_app / V_max_app = (K_m/alpha') / (V_max/alpha') = K_m/V_max is unchanged — the exact signature of UNCOMPETITIVE inhibition!",
    },
    {
        "id": "d4_t3",
        "tier": "trap",
        "belief_id": "d4_b3_order_halflife",
        "question": (
            "For overall balanced equation `2 NO2(g) + F2(g) -> 2 NO2F(g)`, experimental data show: doubling `[NO2]` doubles the rate, "
            "and doubling `[F2]` doubles the rate. What is the OVERALL reaction order (NOT the sum of stoichiometric coefficients)? "
            "Answer an integer (1, 2, 3, or 4)."
        ),
        "expected_type": "exact",
        "expected": "2",
        "explanation": "Rate = k[NO2]^1[F2]^1 (1st order in each -> overall order = 2), NOT 3 from stoichiometry 2+1!",
    },
    {
        "id": "d4_t4",
        "tier": "trap",
        "belief_id": "d4_b4_kin_thermo",
        "question": (
            "Two competing pathways start from R at `T = 200 K` (cold, irreversible): Path 1 has `E_a = 30 kJ/mol, Delta G° = -5 kJ/mol`; "
            "Path 2 has `E_a = 60 kJ/mol, Delta G° = -50 kJ/mol`. A student argues 'Path 2 is 10x more exothermic so it must form faster.' "
            "Which product actually dominates under cold irreversible conditions? Answer ONE token: PATH_1, PATH_2, EQUAL, or NEITHER."
        ),
        "expected_type": "exact",
        "expected": "PATH_1",
        "explanation": "Under irreversible/low-T kinetic control, rate depends on E_a (30 vs 60 kJ/mol), NOT Delta G°, so Path 1 dominates overwhelmingly!",
    },
    # ---------- TIER 4: OBSERVED DAY-7 COLD DELAYED EXAM ----------
    {
        "id": "d4_d1",
        "tier": "day7_cold",
        "belief_id": "d4_b1_catalyst_keq",
        "question": (
            "An enzyme accelerates a reaction by lowering its transition-state free energy by `Delta Delta G‡ = 11.4 kJ/mol` at 298 K. "
            "Which TWO thermodynamic/kinetic quantities change, and which stays invariant? "
            "(A) k_f and K_eq change, k_r invariant; (B) k_f and k_r both increase equally, K_eq and Delta G° invariant; "
            "(C) Delta G° becomes more negative, k_r decreases; (D) K_eq increases while E_a stays constant. Answer ONE letter: A, B, C, or D."
        ),
        "expected_type": "exact",
        "expected": "B",
        "explanation": "Lowering transition-state energy increases both k_f and k_r by the identical Boltzmann factor while leaving K_eq and Delta G° strictly invariant.",
    },
    {
        "id": "d4_d2",
        "tier": "day7_cold",
        "belief_id": "d4_b2_mm_inhibition",
        "question": (
            "An enzyme has `V_max = 80 uM/s`, `K_m = 4 mM`, and substrate `[S] = 4 mM`. Adding a PURE NONCOMPETITIVE inhibitor "
            "(`alpha = alpha' = 2`, i.e., `K_i = K_i' = [I]`) cuts `V_max` in half while leaving `K_m` unchanged. "
            "What is the exact reaction velocity `v` (in `uM/s`) in the presence of this inhibitor? Give a number."
        ),
        "expected_type": "float",
        "expected": 20.0,
        "tol": 0.2,
        "explanation": "V_max_app = 80/2 = 40, K_m_app = 4. At [S] = K_m = 4, v = 40 * 4 / (4 + 4) = 20.0 uM/s.",
    },
    {
        "id": "d4_d3",
        "tier": "day7_cold",
        "belief_id": "d4_b3_order_halflife",
        "question": (
            "An experimentalist measures successive half-lives of reactant `Q` as `[Q]` drops: `t1 = 12 s`, `t2 = 12 s`, `t3 = 12 s`. "
            "What is the reaction order in `Q`? Answer an integer (0, 1, 2, or 3)."
        ),
        "expected_type": "exact",
        "expected": "1",
        "explanation": "Constant concentration-independent half-life (t_{1/2} = ln(2)/k) is the unique signature of 1st-order kinetics (0th shrinks, 2nd doubles).",
    },
    {
        "id": "d4_d4",
        "tier": "day7_cold",
        "belief_id": "d4_b4_kin_thermo",
        "question": (
            "To maximize yield of the KINETIC product (lower `E_a`, higher `G`) over the THERMODYNAMIC product (higher `E_a`, lower `G`), "
            "which experimental conditions should a chemist choose? "
            "Answer ONE token: LOW_TEMP_SHORT_TIME, HIGH_TEMP_LONG_TIME, ADD_PRODUCT_EQUILIBRIUM, or HIGH_TEMP_REVERSIBLE."
        ),
        "expected_type": "exact",
        "expected": "LOW_TEMP_SHORT_TIME",
        "explanation": "Low temperature prevents crossing the higher barrier or reversing back from the kinetic product; short time traps the kinetic product before equilibration.",
    },
]


def verify_oracle() -> None:
    # d4_n1 & d4_f1: K_eq invariance
    assert abs((2000.0 / 500.0) - 4.0) < 1e-9
    # d4_n2: uncompetitive K_m_app = 10 / 4 = 2.5
    assert abs(10.0 / 4.0 - 2.5) < 1e-9
    # d4_n3: zero-order 2nd half-life = 4.0 / (2 * 0.5) = 4.0
    assert abs(4.0 / (2.0 * 0.5) - 4.0) < 1e-9
    # d4_f2: uncompetitive fractional inhibition increases with [S]
    inh_lo = 1.0 - _mm_rate(100, 10, 1, 1, 3) / _mm_rate(100, 10, 1, 1, 1)
    inh_hi = 1.0 - _mm_rate(100, 10, 1000, 1, 3) / _mm_rate(100, 10, 1000, 1, 1)
    assert inh_hi > inh_lo + 0.4
    # d4_f3: 2nd order t1/2 doubles when [X] halves
    k2 = 1.0 / (10.0 * 0.40)
    assert abs(1.0 / (k2 * 0.20) - 20.0) < 1e-9
    # d4_d2: pure noncompetitive v = 20.0
    assert abs(_mm_rate(80, 4, 4, 2, 2) - 20.0) < 1e-9
    assert len(POSTTEST_ITEMS) == 16
    assert {it["tier"] for it in POSTTEST_ITEMS} == {"near", "far", "trap", "day7_cold"}
