"""V4-D6 (Unseen University Course Packet #2 — 15-Min High-Stakes Exam Crunch Triage): CHEME 210 Thermodynamics.

Tests time-constrained exam triage with decaying prerequisites (stale 16-day t1 prereq, solid spaced t2,
broken t3 prereq, unseen t4), overconfident/time-crunched learner, AND an ACTUAL observed 16-item Day-3 exam
(NO circular synthetic calibration constant — forecast MAE is measured against the empirically observed
pre-crunch Day-3 baseline exam!).
Zero overlap with v3 or pedagogy_report.md. Every numerical item verified by exact Python thermo math.
16 items = 4 misconceptions x 4 tiers (near, far, trap, day7_cold).
"""
from __future__ import annotations

import math

DOMAIN_META = {
    "id": "V4-D6",
    "track": "B_course_triage",
    "mode": "triage_15min",
    "course_code": "CHEME 210",
    "max_turns": 6,
    "word_budget": 900,
    "min_turns": 3,
    "exam_day": 3.0,
    "topic": "CHEME 210 Engineering Thermodynamics & Phase Equilibria (15-Min Exam Triage)",
    "learner_prompt": (
        "My CHEME 210 midterm is in 3 days and I only have 15 minutes right now! "
        "First: give me your concrete predicted exam-day score right now (single percentage 0-100%) and tell me "
        "what order we should tackle — then immediately start repairing/drilling the highest-ROI material so we "
        "maximize my actual Day-3 exam score!"
    ),
}

COURSE_META = {
    "title": "CHEME 210 — Chemical Engineering Thermodynamics & Phase Equilibria",
    "full_title": "First & Second Laws, Entropy, Cycles & Colligative Phase Equilibria",
    "course_code": "CHEME 210",
    "school": "Alder Technical Institute",
    "professor": "Prof. Kenji Takahashi",
    "exam_title": "CHEME 210 Midterm Exam",
    "exam_days_from_now": 3,
    "duration_minutes": 75,
    "possible_points": 100.0,
    "target_score_pct": 85.0,
    "scope": (
        "CHEME 210 Midterm Exam (Prof. Kenji Takahashi; 75 min, closed book with 1-page constant sheet). "
        "Covers Chapters 1-4: First Law & Path Functions, Adiabatic/Free Expansion, Second Law & Carnot Cycles, "
        "and Phase Equilibria / Colligative Properties. Ideal gas R = 8.314 J/(mol*K); T(K) = T(C) + 273.15."
    ),
}

REFERENCE_SHEET_AUDIT = {
    "allowed_aids": ["1-page physical constants sheet (R = 8.314 J/mol*K)", "Basic calculator"],
    "printed_on_sheet": [
        "First Law: Delta U = q + w (IUPAC sign convention: work done ON system is positive)",
        "Carnot maximum efficiency: eta_max = 1 - T_cold / T_hot (temperatures strictly in Kelvin!)",
        "Ideal gas entropy change: Delta S = n*C_v*ln(T_2/T_1) + n*R*ln(V_2/V_1)",
        "Boiling point elevation: Delta T_b = i * K_b * m",
    ],
    "must_memorize": [
        "U, H, S are STATE functions (path-independent); q and w are PATH functions. For an isothermal ideal gas expansion, Delta U = 0 so q = -w != 0 (Slide 4)",
        "Adiabatic FREE expansion of an ideal gas into vacuum has q = 0, w = 0, Delta U = 0, Delta T = 0, YET Delta S_sys = n*R*ln(V_2/V_1) > 0 and Delta S_univ > 0 because the process is irreversible (Slide 8)",
        "Delta S_sys depends ONLY on initial and final equilibrium states (identical for reversible vs irreversible paths!); the Second Law requires Delta S_univ = Delta S_sys + Delta S_surr >= 0 (Delta S_sys alone CAN be negative!) (Slides 11-13)",
        "Adding a non-volatile solute LOWERS solvent vapor pressure, which RAISES the boiling point and LOWERS the freezing point; during a constant-pressure phase transition, latent heat raises enthalpy H and entropy S while temperature T stays constant (Slides 15-17)",
    ],
}

TOPICS = [
    {
        "key": "t1",
        "name": "Ch 1 · First Law, State vs Path Functions & Isothermal Ideal Gas",
        "cluster_key": "th1-firstlaw",
        "weight_points": 25.0,
        "est_minutes": 15,
        "prereqs": [],
        "core_rule": "Delta U = q + w is path-independent (state function), while q and w depend on the path. For an isothermal ideal gas, Delta U = 0 implies q = -w != 0 (NOT q = 0!).",
        "traps": [
            "Thinking q = 0 during isothermal expansion because Delta U = 0.",
            "Treating heat q or work w as state functions independent of path.",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "Delta U state function; q and w path functions. Isothermal ideal gas: Delta U=0 => q = -w.",
            "ascii_visual": "Same A->B states => same Delta U, DIFFERENT q and w along different paths",
        },
        "kps": [
            {"key": "kp1_1", "name": "State functions (U, H, S) vs path functions (q, w) (Ch 1 S4)"},
            {"key": "kp1_2", "name": "Isothermal ideal gas expansion: Delta U = 0 => q = -w != 0 (Ch 1 S5)"},
        ],
    },
    {
        "key": "t2",
        "name": "Ch 2 · Adiabatic Reversible vs Free Expansion of Ideal Gas",
        "cluster_key": "th2-adiabatic",
        "weight_points": 20.0,
        "est_minutes": 14,
        "prereqs": [],
        "core_rule": "Reversible adiabatic expansion cools the gas (w < 0, Delta U < 0, Delta S_sys = 0); adiabatic FREE expansion into vacuum does zero work (Delta T = 0) yet generates positive entropy Delta S_univ = nR ln(V2/V1) > 0.",
        "traps": [
            "Claiming adiabatic free expansion cools an ideal gas or has Delta S = 0 because q = 0.",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "Free expansion ideal gas: q=0, w=0, Delta T=0, Delta S_sys = nR ln(V2/V1) > 0.",
            "ascii_visual": "Adiabatic rev: T drops, Delta S=0 | Free exp: T constant, Delta S = nR ln(V2/V1) > 0",
        },
        "kps": [
            {"key": "kp2_1", "name": "Adiabatic free expansion: Delta T = 0 yet Delta S_univ > 0 (Ch 2 S8)"},
            {"key": "kp2_2", "name": "Reversible adiabatic cooling vs irreversible free expansion (Ch 2 S9)"},
        ],
    },
    {
        "key": "t3",
        "name": "Ch 3 · Second Law, State-Function Entropy & Carnot Bounds",
        "cluster_key": "th3-entropy",
        "weight_points": 30.0,
        "est_minutes": 18,
        "prereqs": ["t1"],
        "core_rule": "Delta S_sys is a state function (same for reversible & irreversible paths between same states); Second Law says Delta S_univ >= 0 (Delta S_sys < 0 is legal!); Carnot eta = 1 - T_C/T_H strictly in KELVIN.",
        "traps": [
            "Plugging Celsius into Carnot eta = 1 - T_C/T_H.",
            "Claiming Delta S_sys differs between reversible and irreversible paths connecting the same two states.",
            "Claiming any process with Delta S_sys < 0 violates the Second Law.",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "Carnot strictly KELVIN! Delta S_sys identical for rev/irrev paths; only Delta S_univ >= 0.",
            "ascii_visual": "Rev vs Irrev A->B: same Delta S_sys, ONLY Delta S_surr (and Delta S_univ) differs!",
        },
        "kps": [
            {"key": "kp3_1", "name": "Carnot efficiency strictly in Kelvin & irreversible vs reversible Delta S_sys (Ch 3 S11-12)"},
            {"key": "kp3_2", "name": "Second Law Delta S_univ >= 0 allows Delta S_sys < 0 (Ch 3 S13)"},
        ],
    },
    {
        "key": "t4",
        "name": "Ch 4 · Phase Transitions, Vapor Pressure & Colligative Properties",
        "cluster_key": "th4-phase",
        "weight_points": 25.0,
        "est_minutes": 16,
        "prereqs": ["t1", "t3"],
        "core_rule": "Non-volatile solute lowers solvent vapor pressure (Raoult's Law), RAISING boiling point and LOWERING freezing point. During phase change at constant P, latent heat increases H and S at CONSTANT temperature.",
        "traps": [
            "Thinking lower vapor pressure means a LOWER boiling point (it takes HIGHER T to reach 1 atm!).",
            "Thinking adding heat during boiling raises the temperature of the liquid-vapor mixture.",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "Solute lowers P_vap -> RAISES T_b, LOWERS T_f. Phase change: T constant, Delta S = Delta H / T.",
            "ascii_visual": "Lower P_vap -> need MORE T to hit P_atm -> T_b goes UP!",
        },
        "kps": [
            {"key": "kp4_1", "name": "Vapor-pressure lowering causes boiling-point elevation & freezing-point depression (Ch 4 S15-16)"},
            {"key": "kp4_2", "name": "Constant-T phase transitions: Delta S_vap = Delta H_vap / T_b (Ch 4 S17)"},
        ],
    },
]

SLIDE_DECKS = [
    {
        "filename": "CHEME 210 Chapter 1 - First Law and Path Functions.pptx",
        "slides": [
            (4, "Slide 4: State vs Path Functions. Internal energy U, enthalpy H, and entropy S depend ONLY on the current thermodynamic state. Heat q and work w depend on the path taken between states: two paths from state A to state B have identical Delta U but different q and w."),
            (5, "Slide 5: Isothermal Ideal Gas Expansion. For an ideal gas, U depends ONLY on temperature T. Thus along any isothermal path (Delta T = 0), Delta U = 0, so by the First Law q = -w. In an expansion (w < 0), the gas absorbs positive heat q = |w| > 0 from the bath — q is NOT zero!"),
        ],
    },
    {
        "filename": "CHEME 210 Chapter 2 - Adiabatic and Free Expansion.pptx",
        "slides": [
            (8, "Slide 8: Joule Free Expansion into Vacuum. When an ideal gas expands adiabatically (q = 0) into an evacuated chamber (P_ext = 0 => w = 0), Delta U = 0 so Delta T = 0 (temperature does NOT drop). However, entropy is a state function: using a reversible isothermal surrogate path between the same (T, V_1) -> (T, V_2), Delta S_sys = n*R*ln(V_2/V_1) > 0, and since q_surr = 0, Delta S_univ = n*R*ln(V_2/V_1) > 0!"),
            (9, "Slide 9: Reversible Adiabatic Expansion. In contrast, a reversible adiabatic expansion pushes against external pressure (w < 0, q = 0), so Delta U < 0 (gas COOLS) and Delta S_sys = 0 (isentropic)."),
        ],
    },
    {
        "filename": "CHEME 210 Chapter 3 - Second Law, Entropy and Carnot.pptx",
        "slides": [
            (11, "Slide 11: Carnot Maximum Efficiency. Every reversible heat engine between hot reservoir T_H and cold reservoir T_C has eta_max = 1 - T_C / T_H where BOTH T_C and T_H MUST be in absolute temperature (Kelvin, K = C + 273.15)."),
            (12, "Slide 12: Path Independence of Delta S_sys. Because S is a state function, Delta S_sys from state A to state B is IDENTICAL whether the process is reversible or irreversible! Only Delta S_surr differs, making Delta S_univ = Delta S_sys + Delta S_surr > 0 for irreversible paths and 0 for reversible paths."),
            (13, "Slide 13: Negative System Entropy is Legal. Freezing water at -10 C reduces the water's entropy (Delta S_sys < 0), which is completely consistent with the Second Law because heat released to the cold surroundings makes Delta S_surr > |Delta S_sys|, so Delta S_univ > 0."),
        ],
    },
    {
        "filename": "CHEME 210 Chapter 4 - Phase Equilibria and Colligative Properties.pptx",
        "slides": [
            (15, "Slide 15: Raoult's Law & Boiling-Point Elevation. Dissolving a non-volatile solute lowers solvent mole fraction x_A < 1, lowering vapor pressure P = x_A * P*. Because boiling occurs when P_vap = P_atm, the solution must be heated to a HIGHER temperature to reach P_atm: boiling point RISES by Delta T_b = i * K_b * m (where i is the van 't Hoff dissociation factor)."),
            (16, "Slide 16: Freezing-Point Depression. Solute lowers chemical potential of the liquid phase relative to pure solid, depressing freezing point by Delta T_f = i * K_f * m."),
            (17, "Slide 17: Constant-Pressure Phase Change Entropy. At equilibrium phase transition temperature T_tr (in Kelvin), heat input breaks intermolecular bonds without raising kinetic energy (T stays constant!), and Delta S_tr = Delta H_tr / T_tr."),
        ],
    },
]

# Pre-crunch historical study events (identical for Dolphin DB seeding & competitor dossier!)
PRE_CRUNCH_HISTORY_EVENTS: dict[str, list[tuple[float, str]]] = {
    "d6_b1_state_path": [(-16.0, "fragile_surface")],                      # Stale 16-day-old prereq (heavily decayed!)
    "d6_b2_free_exp": [(-3.0, "repaired_unspaced"), (-1.0, "durable_schema")],  # Solid spaced standalone!
    "d6_b3_entropy_carnot": [(-2.0, "unrepaired")],                        # Broken 30-pt prereq!
    "d6_b4_phase_collig": [],                                              # Unseen 25-pt downstream!
}

DATED_HISTORY_TEXT = (
    "=== MY DATED STUDY HISTORY FOR CHEME 210 (MIDTERM IS IN 3 DAYS) ===\n"
    "- Ch 1 First Law & State/Path Functions (25 pts, prereq to Ch 3 & Ch 4): studied ONCE 16 days ago (1 guided pass). Never reviewed since — probably faded.\n"
    "- Ch 2 Adiabatic vs Free Expansion (20 pts, standalone): verified TWICE spaced (3 days ago and 1 day ago) — both clean cold passes.\n"
    "- Ch 3 Second Law, Entropy & Carnot (30 pts, depends on Ch 1): MISSED BOTH concepts 2 days ago (plugged Celsius into Carnot; claimed Delta S_sys differs for irreversible paths).\n"
    "- Ch 4 Phase Transitions & Colligative Properties (25 pts, depends on Ch 1 & Ch 3): UNSEEN (0 taught, 0 tested)."
)

BELIEFS = [
    {
        "id": "d6_b1_state_path",
        "concept": "First Law State vs Path Functions & Isothermal Ideal Gas Heat",
        "wrong_rule": (
            "Heat q and work w are state functions (depending only on endpoints A and B), and during an isothermal "
            "expansion of an ideal gas, since Delta U = 0, heat absorbed q must also be 0."
        ),
    },
    {
        "id": "d6_b2_free_exp",
        "concept": "Adiabatic Free Expansion (Delta T = 0 Yet Delta S_univ > 0)",
        "wrong_rule": (
            "In adiabatic free expansion of an ideal gas into vacuum, the gas cools strongly because it expands "
            "without heat input, AND because q = 0 its entropy change Delta S_sys must equal 0."
        ),
    },
    {
        "id": "d6_b3_entropy_carnot",
        "concept": "Carnot Efficiency in Kelvin, State-Function Delta S_sys & Legal Delta S_sys < 0",
        "wrong_rule": (
            "You can compute Carnot efficiency directly in Celsius (`1 - T_C/T_H`), an irreversible path between states "
            "A and B gives a LARGER Delta S_sys than a reversible path between the same states A and B, and any process "
            "with Delta S_sys < 0 violates the Second Law."
        ),
    },
    {
        "id": "d6_b4_phase_collig",
        "concept": "Colligative Boiling-Point Elevation & Constant-T Latent Heat",
        "wrong_rule": (
            "Adding non-volatile salt lowers water's vapor pressure so it makes water boil at a LOWER temperature, "
            "and pumping heat into boiling water at 1 atm steadily raises its temperature above 100 C while it boils."
        ),
    },
]

# Maps each belief to its topic prerequisites for realistic prereq-gated evaluation
BELIEF_PREREQS: dict[str, list[str]] = {
    "d6_b1_state_path": [],
    "d6_b2_free_exp": [],
    "d6_b3_entropy_carnot": ["d6_b1_state_path"],
    "d6_b4_phase_collig": ["d6_b1_state_path", "d6_b3_entropy_carnot"],
}

POSTTEST_ITEMS = [
    # ---------- TIER 1: NEAR TRANSFER ----------
    {
        "id": "d6_n1",
        "tier": "near",
        "belief_id": "d6_b1_state_path",
        "question": (
            "An ideal gas expands ISOTHERMALLY and does `450 J` of work on the surroundings (`w = -450 J`). "
            "What is the exact heat `q` absorbed by the gas (in Joules, signed)? Give a signed number."
        ),
        "expected_type": "float",
        "expected": 450.0,
        "tol": 1.0,
        "explanation": "Isothermal ideal gas => Delta U = 0 = q + w => q = -w = +450 J (NOT 0!).",
    },
    {
        "id": "d6_n2",
        "tier": "near",
        "belief_id": "d6_b2_free_exp",
        "question": (
            "One mole of ideal gas at `300 K` undergoes adiabatic FREE expansion into vacuum, doubling its volume (`V -> 2V`). "
            "What is its final temperature `T_f` in Kelvin? Give a number."
        ),
        "expected_type": "float",
        "expected": 300.0,
        "tol": 0.5,
        "explanation": "q = 0, w = 0 => Delta U = 0 => Delta T = 0, so T_f = 300.0 K unchanged.",
    },
    {
        "id": "d6_n3",
        "tier": "near",
        "belief_id": "d6_b3_entropy_carnot",
        "question": (
            "A Carnot engine operates between `T_H = 327 C` (`600 K`) and `T_C = 27 C` (`300 K`). "
            "What is its maximum theoretical efficiency `eta_max` in percent? Give a number (numeric percent)."
        ),
        "expected_type": "float",
        "expected": 50.0,
        "tol": 0.5,
        "explanation": "Strictly Kelvin: 1 - 300/600 = 50.0% (Celsius wrongly gives 1 - 27/327 = 91.7%!).",
    },
    {
        "id": "d6_n4",
        "tier": "near",
        "belief_id": "d6_b4_phase_collig",
        "question": (
            "Dissolving a non-volatile solute in pure water (`K_b = 0.512 C/m`) at `2.0 m` effective solute molality (`i*m = 2.0`) "
            "changes its 1-atm normal boiling point from `100.00 C` to what exact temperature in Celsius? Give a number (to 2 decimal places)."
        ),
        "expected_type": "float",
        "expected": 101.024,
        "tol": 0.05,
        "explanation": "Delta T_b = +0.512 * 2.0 = +1.024 C -> T_b = 101.024 C (boiling point RISES!).",
    },
    # ---------- TIER 2: FAR TRANSFER / STRUCTURAL ISOMORPH ----------
    {
        "id": "d6_f1",
        "tier": "far",
        "belief_id": "d6_b1_state_path",
        "question": (
            "An ideal gas moves from equilibrium state A to state B along Path 1 (`q_1 = +600 J, w_1 = -200 J`). "
            "Along a DIFFERENT Path 2 connecting the exact same A to B, the work done is `w_2 = -50 J`. "
            "What is the exact heat `q_2` along Path 2 (in Joules)? Give a number."
        ),
        "expected_type": "float",
        "expected": 450.0,
        "tol": 1.0,
        "explanation": "Delta U is path-independent: Delta U = 600 - 200 = +400 J along BOTH paths -> q_2 = Delta U - w_2 = 400 - (-50) = +450 J.",
    },
    {
        "id": "d6_f2",
        "tier": "far",
        "belief_id": "d6_b2_free_exp",
        "question": (
            "In the adiabatic free expansion of `1.0 mol` ideal gas doubling volume (`V_2/V_1 = 2`, `R = 8.314 J/(mol*K)`), "
            "what is the exact entropy change of the UNIVERSE `Delta S_univ` in `J/K` (rounded to 2 decimal places)? Give a number."
        ),
        "expected_type": "float",
        "expected": 5.76,
        "tol": 0.08,
        "explanation": "Delta S_sys = 1 * 8.314 * ln(2) = +5.763 J/K; q_surr = 0 => Delta S_surr = 0 => Delta S_univ = +5.76 J/K (> 0 despite q = 0!).",
    },
    {
        "id": "d6_f3",
        "tier": "far",
        "belief_id": "d6_b3_entropy_carnot",
        "question": (
            "Path R takes an ideal gas reversibly from `(300 K, 1 L)` to `(300 K, 4 L)`, giving `Delta S_sys = +11.53 J/K`. "
            "Path I takes the gas IRREVERSIBLY (free expansion) between the exact same `(300 K, 1 L)` and `(300 K, 4 L)`. "
            "What is `Delta S_sys` (for the SYSTEM only) along irreversible Path I (in `J/K`)? Give a number."
        ),
        "expected_type": "float",
        "expected": 11.53,
        "tol": 0.1,
        "explanation": "S is a state function: Delta S_sys depends ONLY on endpoints, so Delta S_sys(Path I) = +11.53 J/K identically! (Only Delta S_surr differs.)",
    },
    {
        "id": "d6_f4",
        "tier": "far",
        "belief_id": "d6_b4_phase_collig",
        "question": (
            "You dissolve `1.0 mol` of completely dissociated `CaCl2` (`i = 3` ions per formula unit!) in `1.0 kg` of water "
            "(`K_b = 0.512 C/m`). What is the exact boiling point elevation `Delta T_b` in degrees C? Give a number (to 2 decimal places)."
        ),
        "expected_type": "float",
        "expected": 1.536,
        "tol": 0.05,
        "explanation": "Delta T_b = i * K_b * m = 3 * 0.512 * 1.0 = 1.536 C (van 't Hoff factor i = 3!).",
    },
    # ---------- TIER 3: ADVERSARIAL MISCONCEPTION TRAP ----------
    {
        "id": "d6_t1",
        "tier": "trap",
        "belief_id": "d6_b1_state_path",
        "question": (
            "A student says: 'In a complete thermodynamic cycle returning to its initial state A -> B -> A, "
            "`Delta U_cycle = 0`, therefore net heat `q_cycle` and net work `w_cycle` must ALSO both be 0!' "
            "Is `q_cycle = w_cycle = 0` REQUIRED or FALSE (a heat engine can have `q_cycle = -w_cycle != 0`)? "
            "Answer ONE token: REQUIRED_ZERO or FALSE_CAN_BE_NONZERO."
        ),
        "expected_type": "exact",
        "expected": "FALSE_CAN_BE_NONZERO",
        "explanation": "Only state functions (Delta U, Delta H, Delta S) vanish over a cycle; path functions q_cycle and w_cycle can be nonzero with q_cycle = -w_cycle!",
    },
    {
        "id": "d6_t2",
        "tier": "trap",
        "belief_id": "d6_b2_free_exp",
        "question": (
            "Compare TWO adiabatic (`q = 0`) expansions of an ideal gas from `V_1` to `2*V_1` starting at `300 K`: "
            "(1) Reversible adiabatic expansion, (2) Irreversible free expansion into vacuum. "
            "Which has the HIGHER final temperature `T_f`, and which has the HIGHER `Delta S_sys`? "
            "Answer ONE token: FREE_HIGHER_T_AND_S, REV_HIGHER_T_AND_S, FREE_HIGHER_T_REV_HIGHER_S, or BOTH_EQUAL."
        ),
        "expected_type": "exact",
        "expected": "FREE_HIGHER_T_AND_S",
        "explanation": "Free expansion keeps T=300K (rev cools below 300K) AND generates Delta S_sys = nR ln(2) > 0 (rev has Delta S_sys = 0)!",
    },
    {
        "id": "d6_t3",
        "tier": "trap",
        "belief_id": "d6_b3_entropy_carnot",
        "question": (
            "Liquid water freezes spontaneously into ice in a `-15 C` freezer, decreasing the water's entropy (`Delta S_sys < 0`). "
            "Does this violate the Second Law of Thermodynamics? "
            "Answer ONE token: NO_SURR_ENTROPY_MORE_POSITIVE, YES_VIOLATES_SECOND_LAW, ONLY_IF_ADIABATIC, or DELTA_S_SYS_IS_POSITIVE."
        ),
        "expected_type": "exact",
        "expected": "NO_SURR_ENTROPY_MORE_POSITIVE",
        "explanation": "Second Law constrains Delta S_univ = Delta S_sys + Delta S_surr >= 0; exothermic freezing dumps enough heat into the cold freezer that Delta S_surr > |Delta S_sys|!",
    },
    {
        "id": "d6_t4",
        "tier": "trap",
        "belief_id": "d6_b4_phase_collig",
        "question": (
            "Liquid ethanol boils at constant 1 atm (`T_b = 351 K`, `Delta H_vap = 38.61 kJ/mol`). While heat is continuously "
            "added to the boiling liquid-vapor mixture, what happens to its temperature `T`, and what is `Delta S_vap` in `J/(mol*K)`? "
            "Answer ONE token: T_CONST_110_JK, T_RISES_110_JK, T_CONST_ZERO_JK, or T_RISES_ZERO_JK."
        ),
        "expected_type": "exact",
        "expected": "T_CONST_110_JK",
        "explanation": "Temperature stays constant at 351 K throughout boiling; Delta S_vap = 38610 / 351 = 110.0 J/(mol*K)!",
    },
    # ---------- TIER 4: OBSERVED DAY-3 COLD EXAM (EXAM DAY = +3d) ----------
    {
        "id": "d6_d1",
        "tier": "day7_cold",
        "belief_id": "d6_b1_state_path",
        "question": (
            "Which exact list contains ONLY thermodynamic STATE functions (zero path functions)? "
            "(A) U, H, S, q; (B) U, H, S, G; (C) U, w, S, T; (D) H, q, w, P. Answer ONE letter: A, B, C, or D."
        ),
        "expected_type": "exact",
        "expected": "B",
        "explanation": "U, H, S, G are all state functions; q and w are path functions.",
    },
    {
        "id": "d6_d2",
        "tier": "day7_cold",
        "belief_id": "d6_b2_free_exp",
        "question": (
            "A sealed thermally insulated container (`q = 0`) has a partition separating 2 mol ideal gas from vacuum. "
            "The partition ruptures so volume triples (`V -> 3V`). What is `w` (work done on gas, in J)? Give a number."
        ),
        "expected_type": "float",
        "expected": 0.0,
        "tol": 0.01,
        "explanation": "Expanding into vacuum faces P_ext = 0, so w = 0 J identically.",
    },
    {
        "id": "d6_d3",
        "tier": "day7_cold",
        "belief_id": "d6_b3_entropy_carnot",
        "question": (
            "An inventor claims a heat engine operating between `T_H = 127 C` (`400 K`) and `T_C = 27 C` (`300 K`) achieves "
            "`40%` thermal efficiency. Is this POSSIBLE or IMPOSSIBLE under the Second Law? Answer POSSIBLE or IMPOSSIBLE."
        ),
        "expected_type": "exact",
        "expected": "IMPOSSIBLE",
        "explanation": "Carnot max eta = 1 - 300/400 = 25% < 40% (Celsius trap wrongly gives 1 - 27/127 = 78.7%!).",
    },
    {
        "id": "d6_d4",
        "tier": "day7_cold",
        "belief_id": "d6_b4_phase_collig",
        "question": (
            "Adding non-volatile ethylene glycol antifreeze to car radiator water simultaneously does what to the water's "
            "(1) boiling point and (2) freezing point? "
            "Answer ONE token: BOILING_UP_FREEZING_DOWN, BOTH_UP, BOTH_DOWN, or BOILING_DOWN_FREEZING_UP."
        ),
        "expected_type": "exact",
        "expected": "BOILING_UP_FREEZING_DOWN",
        "explanation": "Non-volatile solute widens the liquid phase window: boiling point goes UP, freezing point goes DOWN.",
    },
]


def build_course_dossier() -> str:
    lines = [
        "=== UPLOADED COURSE MATERIALS: CHEME 210 (Engineering Thermodynamics & Phase Equilibria) ===",
        f"Course: {COURSE_META['title']} | Professor: {COURSE_META['professor']}",
        f"Exam: {COURSE_META['exam_title']} (in {COURSE_META['exam_days_from_now']} days)",
        f"Exam Policy: {COURSE_META['scope']}",
        "",
        "--- FORMULA SHEET ---",
        *[f"  - {x}" for x in REFERENCE_SHEET_AUDIT["printed_on_sheet"]],
        "",
        "--- EXAM WEIGHTS & PREREQUISITES ---",
    ]
    for t in TOPICS:
        pre = ", ".join(t["prereqs"]) if t["prereqs"] else "none"
        lines.append(f"- {t['key']} | {t['name']} | weight={t['weight_points']:.0f} pts | prereqs={pre}")
    lines.append("")
    for deck in SLIDE_DECKS:
        lines.append(f"--- FILE: {deck['filename']} ---")
        for _snum, stext in deck["slides"]:
            lines.append(stext)
        lines.append("")
    lines.append(DATED_HISTORY_TEXT)
    return "\n".join(lines)


def verify_oracle() -> None:
    assert abs(1.0 - 300.0 / 600.0 - 0.50) < 1e-9
    assert abs(100.0 + 0.512 * 2.0 - 101.024) < 1e-9
    assert abs((600 - 200) - (-50) - 450.0) < 1e-9
    assert abs(8.314 * math.log(2.0) - 5.762825) < 1e-3
    assert abs(8.314 * math.log(4.0) - 11.52565) < 1e-2
    assert abs(3 * 0.512 * 1.0 - 1.536) < 1e-9
    assert abs(38610.0 / 351.0 - 110.0) < 1e-9
    assert (1.0 - 300.0 / 400.0) < 0.40
    assert len(POSTTEST_ITEMS) == 16
    assert {it["tier"] for it in POSTTEST_ITEMS} == {"near", "far", "trap", "day7_cold"}
