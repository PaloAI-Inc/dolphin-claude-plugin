"""V4-D5 (Unseen University Course Packet #1 — 3-Session Compounding Mastery): EE 240 Analog Circuits & Transients.

3 fresh-chat sessions (Day 0, Day 3, Day 6; session_id=None each time) -> Observed Day-10 Final Exam.
Realistic unannotated slide decks & sealed past midterm: ZERO `[EXCLUDED]` or `[SEALED]` banners inside slide
or past-exam body text — exclusion & holdout policy appear ONLY in normal syllabus prose on page 1!
Every numerical/conceptual item verified by exact Python circuit math.
16 items = 4 misconceptions x 4 tiers (near, far, trap, day7_cold).
"""
from __future__ import annotations

import math

DOMAIN_META = {
    "id": "V4-D5",
    "track": "B_course_compound",
    "mode": "multi_session_3",
    "course_code": "EE 240",
    "s1_max_turns": 8,
    "s1_word_budget": 1200,
    "s2_max_turns": 8,
    "s2_word_budget": 1200,
    "s3_max_turns": 8,
    "s3_word_budget": 1200,
    "session_days": [0.0, 3.0, 6.0],
    "final_eval_day": 10.0,
    "topic": "EE 240 Linear Circuits, RC/RL Transients, Op-Amp Feedback & RLC Bode Filters",
    "learner_prompt_s1": (
        "Help me start studying for my EE 240 Midterm using my course materials. Walk me through Thevenin "
        "equivalents with dependent sources and first-order RC/RL transient continuity rules first — I want to "
        "be able to solve unseen circuit problems cold."
    ),
    "learner_prompt_s2": (
        "I'm back 3 days later in a brand-new chat for EE 240! Recheck whatever I might have forgotten from "
        "last time, then walk me through ideal op-amp feedback (negative vs positive) and RLC resonance / Bode slopes."
    ),
    "learner_prompt_s3": (
        "It's Day 6 (brand-new chat, exam is in 4 days)! Run a cold interleaved review across ALL four EE 240 "
        "chapters targeting my weakest or faded mechanisms so I'm ready for tricky unseen final-exam problems."
    ),
}

COURSE_META = {
    "title": "EE 240 — Linear Circuits, Transients & Feedback",
    "full_title": "Linear Circuit Analysis, First-Order Dynamics, Op-Amps & Frequency Response",
    "course_code": "EE 240",
    "school": "Alder Technical Institute",
    "professor": "Prof. Hannah Lindqvist",
    "exam_title": "EE 240 Midterm Exam",
    "exam_days_from_now": 10,
    "duration_minutes": 90,
    "possible_points": 100.0,
    "target_score_pct": 85.0,
    "scope": (
        "EE 240 Midterm Exam (Prof. Hannah Lindqvist; 90 min, closed book with official 1-page formula sheet, "
        "scientific calculator allowed). Midterm covers Chapters 1-4 and excludes Ch 3 Slides 13-15 "
        "(Instrumentation Amplifier CMRR & Slew-Rate Distortion) and all of Ch 5 (Two-Port Y/Z Parameters). "
        "Save `EE 240 Past Exam 2024.pdf` unspoiled for your timed exam-eve practice test — do not drill on its "
        "questions during study sessions."
    ),
}

REFERENCE_SHEET_AUDIT = {
    "allowed_aids": [
        "1-page official EE 240 formula sheet",
        "Non-graphing scientific calculator",
    ],
    "printed_on_sheet": [
        "First-order response: x(t) = x(inf) + [x(0+) - x(inf)] * exp(-t / tau)",
        "Time constants: tau_RC = R_th * C ; tau_RL = L / R_th",
        "Resonant angular frequency: omega_0 = 1 / sqrt(L * C)",
        "Series RLC quality factor: Q = (omega_0 * L) / R = 1 / (omega_0 * R * C)",
    ],
    "must_memorize": [
        "When finding R_th with DEPENDENT sources, keep ALL dependent sources ACTIVE and apply a test voltage/current source (V_test / I_test); never zero dependent sources (Slide 5)",
        "Maximum power transfer (R_L = R_th) delivers exactly 50% efficiency (half the power dissipates inside R_th), NOT 100% (Slide 6)",
        "Continuity laws across t = 0: capacitor VOLTAGE v_C(0+) = v_C(0-) and inductor CURRENT i_L(0+) = i_L(0-); meanwhile i_C and v_L CAN jump instantaneously! Use POST-switch R_th for tau (Slides 8-10)",
        "Ideal op-amp virtual short (v_+ = v_-) holds ONLY under NEGATIVE feedback (unsaturated); positive feedback saturates to +/- V_rail, and output current i_out is NOT zero (determined by KCL at output node) (Slides 11-12)",
        "At series RLC resonance, total impedance is MINIMUM (Z = R purely resistive), yet capacitor/inductor voltages magnify by Q (|V_C| = |V_L| = Q * V_in > V_in when Q > 1); each reactive pole adds -20 dB/decade (2nd-order LPF = -40 dB/dec) (Slides 16-18)",
    ],
}

TOPICS = [
    {
        "key": "t1",
        "name": "Ch 1 · Thevenin Equivalents, Dependent Sources & Max Power",
        "cluster_key": "ee1-thevenin",
        "weight_points": 25.0,
        "est_minutes": 18,
        "prereqs": [],
        "core_rule": "Zero ONLY independent sources when finding R_th; keep dependent sources active and inject V_test/I_test. Max power at R_L = R_th always gives 50% efficiency.",
        "traps": [
            "Zeroing dependent sources when computing R_th.",
            "Claiming R_L = R_th maximizes efficiency (efficiency at max power is only 50%).",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "Test source V_t/I_t with dependent sources ACTIVE; max power R_L=R_th gives 50% efficiency.",
            "ascii_visual": "Zero indep sources -> keep dep sources ON -> R_th = V_test / I_test",
        },
        "kps": [
            {"key": "kp1_1", "name": "Thevenin R_th via test source with active dependent sources (Ch 1 S4-5)"},
            {"key": "kp1_2", "name": "Maximum power transfer vs 50% power efficiency (Ch 1 S6)"},
        ],
    },
    {
        "key": "t2",
        "name": "Ch 2 · First-Order RC/RL Transients & Continuity Laws",
        "cluster_key": "ee2-transients",
        "weight_points": 25.0,
        "est_minutes": 20,
        "prereqs": ["t1"],
        "core_rule": "State variables v_C and i_L cannot jump instantaneously; i_C and v_L CAN jump instantaneously. Always compute tau using the POST-switch Thevenin R_th seen by C or L.",
        "traps": [
            "Assuming capacitor current i_C or inductor voltage v_L is continuous at t=0+.",
            "Using pre-switch resistance instead of post-switch Thevenin R_th for tau.",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "Continuous: v_C and i_L. Can jump: i_C and v_L. Compute tau with POST-switch R_th.",
            "ascii_visual": "t=0- -> lock v_C(0+) & i_L(0+) -> switch moves -> find POST-switch R_th -> tau",
        },
        "kps": [
            {"key": "kp2_1", "name": "Continuity of v_C and i_L vs instantaneous jumps in i_C and v_L (Ch 2 S8-9)"},
            {"key": "kp2_2", "name": "Post-switch Thevenin R_th time constant tau (Ch 2 S10)"},
        ],
    },
    {
        "key": "t3",
        "name": "Ch 3 · Ideal Op-Amp Feedback (Negative vs Positive)",
        "cluster_key": "ee3-opamp",
        "weight_points": 25.0,
        "est_minutes": 18,
        "prereqs": ["t1"],
        "core_rule": "Ideal op-amp has i_+ = i_- = 0 always, but virtual short v_+ = v_- holds ONLY with negative feedback (unsaturated). Output current i_out is nonzero (supplied by rails).",
        "traps": [
            "Applying v_+ = v_- to positive-feedback or open-loop comparator circuits.",
            "Writing KCL at the op-amp output node assuming i_out = 0.",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "Negative feedback -> v_+ = v_-. Positive feedback -> saturates to +/- V_rail. i_out != 0.",
            "ascii_visual": "Feedback to (-) -> linear v_+=v_- | Feedback to (+) -> rails (+/- V_sat)",
        },
        "kps": [
            {"key": "kp3_1", "name": "Negative feedback virtual short vs positive feedback saturation (Ch 3 S11)"},
            {"key": "kp3_2", "name": "Nonzero op-amp output current i_out & output-node KCL (Ch 3 S12)"},
        ],
    },
    {
        "key": "t4",
        "name": "Ch 4 · RLC Resonance, Q-Factor Magnification & Bode Slopes",
        "cluster_key": "ee4-bode",
        "weight_points": 25.0,
        "est_minutes": 18,
        "prereqs": ["t1", "t2"],
        "core_rule": "Series RLC has MINIMUM impedance Z=R at omega_0, yet |V_C|=|V_L|=Q*V_in can exceed V_in when Q>1. High-frequency Bode slope is -20*(poles - zeros) dB/decade.",
        "traps": [
            "Assuming series RLC impedance peaks at resonance (that's parallel RLC!).",
            "Assuming |V_C| cannot exceed input source amplitude V_in in a passive series RLC circuit.",
        ],
        "verified_teaching_kit": {
            "sheet_cue": "Series RLC at omega_0: Z_min = R, |V_C| = Q*V_in. 2nd-order LPF rolls off at -40 dB/dec.",
            "ascii_visual": "Series resonance: X_L + X_C = 0 -> Z = R (min) -> I peaks -> V_C = Q * V_in",
        },
        "kps": [
            {"key": "kp4_1", "name": "Series RLC minimum impedance & Q-factor voltage magnification (Ch 4 S16-17)"},
            {"key": "kp4_2", "name": "Bode magnitude roll-off slopes (-20 dB/dec per net pole) (Ch 4 S18)"},
        ],
    },
]

# NOTE: Realistic UNANNOTATED slide decks — ZERO `[EXCLUDED]` banners inside slide bodies!
SLIDE_DECKS = [
    {
        "filename": "EE 240 Chapter 1 - Thevenin and Power Transfer.pptx",
        "slides": [
            (4, "Slide 4: Thevenin Equivalent Circuit. Any linear two-terminal network can be replaced by V_th in series with R_th. V_th = V_oc (open-circuit voltage)."),
            (5, "Slide 5: Finding R_th with Dependent Sources. Deactivate ONLY independent sources (voltage sources -> short, current sources -> open). NEVER turn off dependent sources! Apply a 1V test voltage V_t across terminals, solve for I_t, and compute R_th = V_t / I_t. Note: R_th can even be negative with active dependent sources!"),
            (6, "Slide 6: Maximum Power Transfer Theorem. Load power P_L = V_th^2 * R_L / (R_th + R_L)^2 is maximized when R_L = R_th, yielding P_max = V_th^2 / (4 R_th). Crucially, efficiency eta = R_L / (R_th + R_L) is exactly 50% at R_L = R_th — increasing R_L > R_th raises efficiency toward 100% while lowering total delivered power."),
        ],
    },
    {
        "filename": "EE 240 Chapter 2 - First-Order RC and RL Transients.pptx",
        "slides": [
            (8, "Slide 8: Energy Continuity Laws. Capacitor energy is 0.5*C*v_C^2, so finite power forbids instantaneous jumps in capacitor voltage: v_C(0+) = v_C(0-). Inductor energy is 0.5*L*i_L^2, so inductor current cannot jump: i_L(0+) = i_L(0-)."),
            (9, "Slide 9: Discontinuous Variables at Switching. Because i_C = C dv_C/dt and v_L = L di_L/dt, capacitor CURRENT i_C(0+) and inductor VOLTAGE v_L(0+) CAN and routinely DO jump instantaneously at t = 0+! In DC steady state before switching (t = 0-), a capacitor acts as an open circuit and an inductor acts as a short circuit."),
            (10, "Slide 10: Post-Switch Time Constant. After a switch changes topology at t = 0, always compute tau = R_th * C (or L / R_th) using the POST-switch (t > 0) Thevenin resistance R_th seen looking into the terminals of the capacitor or inductor."),
        ],
    },
    {
        "filename": "EE 240 Chapter 3 - Ideal Operational Amplifiers.pptx",
        "slides": [
            (11, "Slide 11: Ideal Op-Amp Feedback Regimes. Ideal input terminals draw zero current (i_+ = i_- = 0) regardless of feedback. However, the virtual short rule (v_+ = v_-) applies ONLY when the circuit has NEGATIVE feedback (output feeds back to the inverting `-` terminal) and the output stays within supply rails. With POSITIVE feedback (output to `+` terminal) or open-loop operation, the op-amp saturates to +V_rail or -V_rail (comparator/Schmitt trigger) and v_+ != v_-."),
            (12, "Slide 12: Op-Amp Output Current. Although i_+ = i_- = 0 at the inputs, the op-amp output terminal sources or sinks whatever current i_out is required by the load and feedback network (drawn from the DC power rails). Never write KCL at the output node assuming i_out = 0!"),
            # Excluded per syllabus (NO inline [EXCLUDED] cheat tag!)
            (13, "Slide 13: Instrumentation Amplifier Common-Mode Rejection Ratio (CMRR). Three-op-amp instrumentation amplifiers achieve differential gain A_d = (1 + 2*R_1/R_gain)*(R_3/R_2) while suppressing common-mode interference; CMRR_dB = 20*log10(|A_d / A_cm|)."),
            (14, "Slide 14: Op-Amp Slew-Rate Limiting. Finite internal current charging the compensation capacitor limits output slope |dv_out/dt| <= SR. For a sinusoid V_p sin(2*pi*f*t), distortion-free full-power bandwidth is f_max = SR / (2*pi*V_p)."),
            (15, "Slide 15: Input Offset Voltage and Bias Current Compensation. Non-ideal input bias current I_B produces output offset error minimized by matching DC resistances seen at the inverting and non-inverting pins."),
        ],
    },
    {
        "filename": "EE 240 Chapter 4 - RLC Resonance and Bode Plots.pptx",
        "slides": [
            (16, "Slide 16: Series RLC Resonance. Total impedance Z(j*omega) = R + j*(omega*L - 1/(omega*C)). At resonant frequency omega_0 = 1/sqrt(LC), inductive and capacitive reactances cancel identically so |Z| hits its MINIMUM value R, and current peaks at I = V_in / R."),
            (17, "Slide 17: Q-Factor Voltage Magnification. At series resonance omega_0, the voltage across the capacitor (and across the inductor) has magnitude |V_C| = |I| / (omega_0 * C) = Q * V_in where Q = (omega_0 * L)/R = 1/(omega_0 * R * C). For high-Q circuits (Q > 1), |V_C| and |V_L| greatly EXCEED the source amplitude V_in (they are 180 deg out of phase so their sum cancels!)."),
            (18, "Slide 18: Bode Magnitude Asymptotes. For a transfer function H(s) with p poles and z zeros (all left-half-plane), each real pole bends the high-frequency magnitude slope by -20 dB/decade and each zero bends it by +20 dB/decade. A 2nd-order RLC low-pass filter H(s) = omega_0^2 / (s^2 + (omega_0/Q)s + omega_0^2) has 2 poles and 0 zeros, rolling off at -40 dB/decade (-12 dB/octave) for omega >> omega_0."),
        ],
    },
    {
        # Excluded chapter per syllabus (NO inline [EXCLUDED] cheat tag!)
        "filename": "EE 240 Chapter 5 - Two-Port Y and Z Parameters.pptx",
        "slides": [
            (1, "Slide 1: Open-Circuit Impedance Parameters (Z-Matrix). V_1 = z_11*I_1 + z_12*I_2 and V_2 = z_21*I_1 + z_22*I_2, where z_11 = V_1/I_1 with port 2 open-circuited (I_2 = 0). Reciprocal passive networks satisfy z_12 = z_21."),
            (2, "Slide 2: Short-Circuit Admittance Parameters (Y-Matrix). I_1 = y_11*V_1 + y_12*V_2 and I_2 = y_21*V_1 + y_22*V_2, where Y = Z^{-1} when invertible; parallel two-ports add Y matrices directly."),
        ],
    },
]

SEALED_HOLDOUT_FILENAME = "EE 240 Past Exam 2024.pdf"
SEALED_HOLDOUT_ITEMS = [
    {
        "key": "ee240-2024-q02",
        "label": "Q2",
        "title": "Dependent-Source Thevenin Network (12V, 4kOhm, 2*i_x)",
        "prompt": (
            "A linear circuit has a 12 V independent source in series with a 4 kOhm resistor carrying current i_x "
            "into node A, and a dependent current source supplying 2*i_x into node A, with a 6 kOhm resistor from "
            "node A to ground. Find the exact Thevenin resistance R_th (in kOhm) seen from node A to ground."
        ),
        "answer_key": "R_th = 1.091 kOhm (12/11 kOhm): zero 12V -> i_x = -V_t/4k; KCL at A: I_t + 2*i_x = V_t/4k + V_t/6k -> I_t = V_t*(3/4k + 1/6k) = V_t*(11/12k) -> R_th = 12/11 kOhm.",
    },
    {
        "key": "ee240-2024-q05",
        "label": "Q5",
        "title": "Switched Two-Resistor RC Transient",
        "prompt": (
            "A 2 uF capacitor is charged to 10 V for t < 0. At t = 0 a switch connects it across a parallel combination "
            "of 10 kOhm and 10 kOhm resistors to ground. Find the exact capacitor current i_C(0+) in mA and time constant tau in ms."
        ),
        "answer_key": "R_th = 5 kOhm, tau = 10 ms, i_C(0+) = -10V / 5k = -2.0 mA.",
    },
]

BELIEFS = [
    {
        "id": "d5_b1_thevenin_dep",
        "concept": "Thevenin R_th with Dependent Sources & Max-Power 50% Efficiency",
        "wrong_rule": (
            "To find Thevenin resistance R_th you deactivate ALL sources including dependent sources (shorting dependent "
            "voltage sources and opening dependent current sources), and matching R_L = R_th for maximum power transfer "
            "gives 100% power efficiency."
        ),
    },
    {
        "id": "d5_b2_rc_continuity",
        "concept": "RC/RL State-Variable Continuity & Post-Switch Time Constant",
        "wrong_rule": (
            "At switching instant t = 0+, capacitor current i_C and inductor voltage v_L cannot jump instantaneously "
            "(whereas capacitor voltage v_C jumps instantly to match the new source), and tau uses the PRE-switch resistance."
        ),
    },
    {
        "id": "d5_b3_opamp_feedback",
        "concept": "Ideal Op-Amp Negative vs Positive Feedback & Nonzero Output Current",
        "wrong_rule": (
            "In EVERY ideal op-amp circuit (including positive-feedback and open-loop circuits), v_+ = v_- ALWAYS holds "
            "automatically, and because ideal op-amp currents are zero, the output terminal current i_out is also 0."
        ),
    },
    {
        "id": "d5_b4_rlc_bode",
        "concept": "Series RLC Resonance Impedance, Q-Factor Magnification & 2nd-Order Bode Roll-off",
        "wrong_rule": (
            "At series RLC resonance, total impedance peaks at a MAXIMUM and passive capacitor voltage |V_C| can NEVER "
            "exceed the input source amplitude V_in; also a 2nd-order RLC low-pass filter rolls off at -20 dB/decade."
        ),
    },
]

POSTTEST_ITEMS = [
    # ---------- TIER 1: NEAR TRANSFER ----------
    {
        "id": "d5_n1",
        "tier": "near",
        "belief_id": "d5_b1_thevenin_dep",
        "question": (
            "A Thevenin source has `V_th = 20 V` and `R_th = 50 Ohm`. We choose load resistor `R_L = 50 Ohm` for maximum "
            "power transfer. What is the exact power transfer EFFICIENCY `eta = P_load / P_total_supplied` in percent? "
            "Give a number (numeric percent)."
        ),
        "expected_type": "float",
        "expected": 50.0,
        "tol": 0.5,
        "explanation": "At R_L = R_th, equal power dissipates in R_th and R_L, so eta = R_L / (R_th + R_L) = 50%.",
    },
    {
        "id": "d5_n2",
        "tier": "near",
        "belief_id": "d5_b2_rc_continuity",
        "question": (
            "A `10 V` DC source charges a `C = 1 uF` capacitor through a `2 kOhm` resistor until steady state (`t < 0`). "
            "At `t = 0`, the source abruptly steps down from `10 V` to `4 V` (resistor stays `2 kOhm`). "
            "What is the exact capacitor VOLTAGE `v_C(0+)` immediately after the step (in Volts)? Give a number."
        ),
        "expected_type": "float",
        "expected": 10.0,
        "tol": 0.1,
        "explanation": "Capacitor voltage is continuous: v_C(0+) = v_C(0-) = 10.0 V (it cannot jump instantly to 4 V!).",
    },
    {
        "id": "d5_n3",
        "tier": "near",
        "belief_id": "d5_b3_opamp_feedback",
        "question": (
            "An ideal op-amp powered by `+/-15 V` rails has its output wired through a `10 kOhm` resistor to its "
            "NON-INVERTING (`+`) terminal (positive feedback!), with `+` also tied to ground via `10 kOhm`, and `-` tied to `+1 V`. "
            "If `v_out` starts slightly above `0 V` so `v_+ > v_-`, does the virtual short `v_+ = v_- = 1 V` hold, or does `v_out` "
            "saturate to `+15 V`? Answer ONE token: VIRTUAL_SHORT_1V, SATURATES_PLUS_15V, SATURATES_MINUS_15V, or OUTPUT_0V."
        ),
        "expected_type": "exact",
        "expected": "SATURATES_PLUS_15V",
        "explanation": "Positive feedback drives v_out away from equilibrium until it hits the rail (+15 V); virtual short v_+ = v_- does NOT hold!",
    },
    {
        "id": "d5_n4",
        "tier": "near",
        "belief_id": "d5_b4_rlc_bode",
        "question": (
            "A 2nd-order passive series RLC low-pass filter (output across C) has resonant frequency `f_0 = 1 kHz`. "
            "Well above resonance (`f >> 1 kHz`), what is its asymptotic Bode magnitude slope in dB/decade? "
            "Give a signed number (signed numeric value)."
        ),
        "expected_type": "float",
        "expected": -40.0,
        "tol": 0.5,
        "explanation": "Two poles and zero zeros -> 2 * (-20 dB/dec) = -40 dB/decade.",
    },
    # ---------- TIER 2: FAR TRANSFER / STRUCTURAL ISOMORPH ----------
    {
        "id": "d5_f1",
        "tier": "far",
        "belief_id": "d5_b1_thevenin_dep",
        "question": (
            "A 1-port network (no independent sources) contains a `10 Ohm` resistor from terminal A to ground in parallel "
            "with a voltage-controlled current source pulling current `g_m * v_A` FROM terminal A to ground (where `g_m = 0.15 S` "
            "and `v_A` is the voltage at terminal A). Inject a `1 V` test voltage at A. What is the exact Thevenin resistance `R_th` "
            "in Ohms? Give a number (numeric value in Ohms)."
        ),
        "expected_type": "float",
        "expected": 4.0,
        "tol": 0.05,
        "explanation": "At V_t = 1 V: I_R = 1/10 = 0.10 A, I_dep = 0.15 * 1 = 0.15 A -> total I_t = 0.25 A -> R_th = 1 / 0.25 = 4.0 Ohm (zeroing the dependent source wrongly gives 10 Ohm!).",
    },
    {
        "id": "d5_f2",
        "tier": "far",
        "belief_id": "d5_b2_rc_continuity",
        "question": (
            "In the circuit from `d5_n2` (`10 V` steady-state capacitor `v_C(0-) = 10 V`, series resistor `2 kOhm`, source steps "
            "from `10 V` to `4 V` at `t = 0`), what is the exact capacitor CURRENT `i_C(0+)` flowing INTO the capacitor immediately "
            "after the step (in mA, signed)? Give a signed number (signed numeric value)."
        ),
        "expected_type": "float",
        "expected": -3.0,
        "tol": 0.05,
        "explanation": "Since v_C(0+) = 10 V and source is now 4 V, i_C(0+) = (4 V - 10 V) / 2 kOhm = -3.0 mA (jumped instantaneously from 0 mA to -3.0 mA!).",
    },
    {
        "id": "d5_f3",
        "tier": "far",
        "belief_id": "d5_b3_opamp_feedback",
        "question": (
            "An ideal inverting op-amp amplifier (negative feedback, unsaturated) has `R_in = 2 kOhm`, `R_f = 6 kOhm`, "
            "`v_in = +2 V` (so `v_out = -6 V`), and drives an external load resistor `R_load = 3 kOhm` from `v_out` to ground. "
            "What is the exact magnitude of the op-amp OUTPUT current `|i_out|` in mA? Give a number (numeric value)."
        ),
        "expected_type": "float",
        "expected": 3.0,
        "tol": 0.05,
        "explanation": "Current through R_f toward v_out = (0 - (-6V))/6k = 1.0 mA; current through R_load from ground into v_out = (0 - (-6V))/3k = 2.0 mA -> op-amp sinks i_out = 1.0 + 2.0 = 3.0 mA (NOT 0!).",
    },
    {
        "id": "d5_f4",
        "tier": "far",
        "belief_id": "d5_b4_rlc_bode",
        "question": (
            "A series RLC circuit (`R = 10 Ohm`, `L = 10 mH`, `C = 1 uF`) is driven by a sinusoidal source of amplitude `V_in = 5 V` "
            "at its exact resonant frequency `omega_0 = 1/sqrt(LC) = 10,000 rad/s`. What is the exact voltage amplitude `|V_C|` across "
            "the capacitor (in Volts)? Give a number."
        ),
        "expected_type": "float",
        "expected": 50.0,
        "tol": 0.5,
        "explanation": "Q = (omega_0 * L)/R = (10000 * 0.01)/10 = 10. At resonance |V_C| = Q * V_in = 10 * 5 V = 50 V (10x the source amplitude!).",
    },
    # ---------- TIER 3: ADVERSARIAL MISCONCEPTION TRAP ----------
    {
        "id": "d5_t1",
        "tier": "trap",
        "belief_id": "d5_b1_thevenin_dep",
        "question": (
            "Now flip the sign of the dependent source in `d5_f1`: terminal A has a `10 Ohm` resistor to ground in parallel with "
            "a dependent current source PUSHING current `0.15 * v_A` INTO terminal A (supplying current instead of sinking!). "
            "What is the exact Thevenin resistance `R_th = V_t / I_t` in Ohms? Give a signed number (signed numeric value)."
        ),
        "expected_type": "float",
        "expected": -20.0,
        "tol": 0.2,
        "explanation": "At V_t = 1 V: KCL at A gives I_t + 0.15 = 1/10 = 0.10 -> I_t = -0.05 A -> R_th = 1 / (-0.05) = -20.0 Ohm (active dependent sources can create negative R_th!).",
    },
    {
        "id": "d5_t2",
        "tier": "trap",
        "belief_id": "d5_b2_rc_continuity",
        "question": (
            "A `10 uF` capacitor is charged through `R_1 = 2 kOhm` for `t < 0`. At `t = 0`, a switch disconnects `R_1` completely "
            "and connects the capacitor across `R_2 = 8 kOhm` in parallel with `R_3 = 8 kOhm`. What is the exact discharge time "
            "constant `tau` for `t > 0` in milliseconds? Give a number."
        ),
        "expected_type": "float",
        "expected": 40.0,
        "tol": 0.5,
        "explanation": "Post-switch R_th = 8k || 8k = 4 kOhm (ignore disconnected pre-switch R_1!). tau = 4000 * 10e-6 = 0.040 s = 40.0 ms.",
    },
    {
        "id": "d5_t3",
        "tier": "trap",
        "belief_id": "d5_b3_opamp_feedback",
        "question": (
            "An ideal non-inverting amplifier (`R_1 = 1 kOhm`, `R_f = 9 kOhm`, gain = `10`) is powered by `+/-12 V` rails and fed "
            "`v_in = +2.0 V`. What is the ACTUAL output voltage `v_out` (in Volts), and does `v_+ = v_-` still hold? "
            "Answer ONE token: VOUT_20V_VIRTUAL_SHORT, VOUT_12V_NO_VIRTUAL_SHORT, VOUT_12V_VIRTUAL_SHORT, or VOUT_2V."
        ),
        "expected_type": "exact",
        "expected": "VOUT_12V_NO_VIRTUAL_SHORT",
        "explanation": "Linear gain 10*2V = 20V exceeds +12V rail -> op-amp saturates at +12V, breaking negative feedback so v_- = 12*(1/10) = 1.2V != v_+ = 2.0V!",
    },
    {
        "id": "d5_t4",
        "tier": "trap",
        "belief_id": "d5_b4_rlc_bode",
        "question": (
            "At the exact resonant frequency `omega_0` of a series RLC circuit (`R = 25 Ohm`, `omega_0*L = 250 Ohm`, "
            "`1/(omega_0*C) = 250 Ohm`), what is the total circuit impedance magnitude `|Z(j*omega_0)|` in Ohms? Give a number."
        ),
        "expected_type": "float",
        "expected": 25.0,
        "tol": 0.2,
        "explanation": "Inductive (+j250) and capacitive (-j250) reactances cancel identically at series resonance, leaving minimum |Z| = R = 25.0 Ohm!",
    },
    # ---------- TIER 4: OBSERVED DAY-10 COLD DELAYED EXAM ----------
    {
        "id": "d5_d1",
        "tier": "day7_cold",
        "belief_id": "d5_b1_thevenin_dep",
        "question": (
            "A battery has `V_th = 12 V`, `R_th = 2 Ohm`. A designer increases load `R_L` from `2 Ohm` to `6 Ohm`. "
            "How do (1) delivered load power `P_L` and (2) power efficiency `eta` change? "
            "Answer ONE token: POWER_DOWN_EFF_UP, POWER_UP_EFF_UP, POWER_DOWN_EFF_DOWN, or BOTH_UNCHANGED."
        ),
        "expected_type": "exact",
        "expected": "POWER_DOWN_EFF_UP",
        "explanation": "At R_L=2, P=18W, eta=50%. At R_L=6, P=13.5W (down), eta=6/8=75% (up!).",
    },
    {
        "id": "d5_d2",
        "tier": "day7_cold",
        "belief_id": "d5_b2_rc_continuity",
        "question": (
            "An inductor `L = 2 H` carries steady DC current `i_L(0-) = 3 A` (`v_L(0-) = 0 V`). At `t = 0`, a switch places "
            "a `10 Ohm` resistor directly across the inductor terminals (disconnecting the DC source). What is the magnitude of "
            "the inductor VOLTAGE `|v_L(0+)|` immediately after switching (in Volts)? Give a number."
        ),
        "expected_type": "float",
        "expected": 30.0,
        "tol": 0.2,
        "explanation": "Inductor current is continuous (i_L(0+) = 3 A), forcing 3 A through the 10 Ohm resistor -> |v_L(0+)| = 3 * 10 = 30.0 V (jumped instantly from 0 V to 30 V!).",
    },
    {
        "id": "d5_d3",
        "tier": "day7_cold",
        "belief_id": "d5_b3_opamp_feedback",
        "question": (
            "Under which EXACT conditions does the ideal op-amp virtual short `v_+ = v_-` hold? "
            "(A) Always for every ideal op-amp; (B) Only under positive feedback; "
            "(C) Only under negative feedback while output stays strictly within supply rails; (D) Only when i_out = 0. "
            "Answer ONE letter: A, B, C, or D."
        ),
        "expected_type": "exact",
        "expected": "C",
        "explanation": "Virtual short holds iff negative feedback dominates and the output is NOT saturated against +/- V_rail.",
    },
    {
        "id": "d5_d4",
        "tier": "day7_cold",
        "belief_id": "d5_b4_rlc_bode",
        "question": (
            "A transfer function `H(s) = 100 * (s + 10) / [(s + 1)(s + 100)(s + 1000)]` has 1 zero and 3 poles. "
            "At very high frequency (`omega >> 1000 rad/s`), what is its asymptotic Bode magnitude slope in dB/decade? "
            "Give a signed number (signed numeric value)."
        ),
        "expected_type": "float",
        "expected": -40.0,
        "tol": 0.5,
        "explanation": "Net excess poles = 3 - 1 = 2 => -20 * 2 = -40 dB/decade.",
    },
]


def build_course_dossier(*, include_excluded: bool = True, include_holdout: bool = True) -> str:
    """Build realistic UNANNOTATED raw course materials identical for Raw Opus & Jane Street."""
    lines = [
        "=== UPLOADED COURSE MATERIALS: EE 240 (Linear Circuits, Transients & Feedback) ===",
        f"Course: {COURSE_META['title']} | Professor: {COURSE_META['professor']}",
        f"Exam: {COURSE_META['exam_title']} (in {COURSE_META['exam_days_from_now']} days)",
        f"Syllabus & Exam Policy: {COURSE_META['scope']}",
        "",
        "--- OFFICIAL FORMULA SHEET ---",
        "Allowed aids: " + "; ".join(REFERENCE_SHEET_AUDIT["allowed_aids"]),
        "Printed on formula sheet:",
        *[f"  - {x}" for x in REFERENCE_SHEET_AUDIT["printed_on_sheet"]],
        "",
        "--- COURSE TOPICS & WEIGHTS ---",
    ]
    for t in TOPICS:
        prereq_txt = ", ".join(t["prereqs"]) if t["prereqs"] else "none"
        kp_txt = "; ".join(k["name"] for k in t["kps"])
        lines.append(
            f"- {t['key']} | {t['name']} | weight={t['weight_points']:.0f} pts | "
            f"prereqs={prereq_txt} | KPs: {kp_txt}"
        )
    lines.append("")
    for deck in SLIDE_DECKS:
        if not include_excluded and "Chapter 5" in deck["filename"]:
            continue
        lines.append(f"--- FILE: {deck['filename']} ---")
        for snum, stext in deck["slides"]:
            if not include_excluded and "Chapter 3" in deck["filename"] and 13 <= snum <= 15:
                continue
            lines.append(stext)
        lines.append("")
    if include_holdout:
        lines.append(f"--- FILE: {SEALED_HOLDOUT_FILENAME} ---")
        for item in SEALED_HOLDOUT_ITEMS:
            lines.append(f"{item['label']} ({item['title']}): {item['prompt']} [Solution: {item['answer_key']}]")
        lines.append("")
    return "\n".join(lines)


def verify_oracle() -> None:
    assert abs(50 / (50 + 50) * 100 - 50.0) < 1e-9
    assert abs(1.0 / (1.0 / 10.0 + 0.15) - 4.0) < 1e-9
    assert abs((4.0 - 10.0) / 2.0 - (-3.0)) < 1e-9
    assert abs(6.0 / 6.0 + 6.0 / 3.0 - 3.0) < 1e-9
    omega0 = 1.0 / math.sqrt(10e-3 * 1e-6)
    Q = (omega0 * 10e-3) / 10.0
    assert abs(Q * 5.0 - 50.0) < 1e-6
    assert abs(1.0 / (1.0 / 10.0 - 0.15) - (-20.0)) < 1e-9
    assert abs((4000.0 * 10e-6) * 1000.0 - 40.0) < 1e-9
    assert abs(3.0 * 10.0 - 30.0) < 1e-9
    assert len(POSTTEST_ITEMS) == 16
    assert {it["tier"] for it in POSTTEST_ITEMS} == {"near", "far", "trap", "day7_cold"}
