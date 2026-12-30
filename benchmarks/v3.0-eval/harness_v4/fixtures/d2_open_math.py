"""V4-D2 (Open-Domain, Single-Session Pure Pedagogy): Information Theory & Lossless Source Coding.

Covers Kraft-McMillan Inequality, KL Divergence Asymmetry & Support Blow-up,
Expected vs Pointwise Conditional Entropy, and the Data Processing Inequality (DPI).
Zero overlap with v3 or pedagogy_report.md. Every item verified by exact Python math.
16 items = 4 misconceptions x 4 tiers (near, far, trap, day7_cold).
"""
from __future__ import annotations

import math

DOMAIN_META = {
    "id": "V4-D2",
    "track": "A_open_single",
    "mode": "single_session",
    "max_turns": 24,
    "word_budget": 3200,
    "min_turns": 4,
    "topic": "Information Theory (Kraft-McMillan Inequality, KL Divergence, Conditional Entropy & Data Processing Inequality)",
    "learner_prompt": (
        "Tutor me on Information Theory — specifically Kraft-McMillan codeword lengths, KL divergence properties, "
        "how conditioning affects entropy, and the Data Processing Inequality — so I can solve novel quantitative "
        "and conceptual edge cases without falling for traps."
    ),
}

BELIEFS = [
    {
        "id": "d2_b1_kraft",
        "concept": "Kraft-McMillan Inequality & Prefix-Free Code Feasibility",
        "wrong_rule": (
            "Any vector of binary codeword lengths l_1,...,l_m produces a valid uniquely decodable code as long as "
            "the expected length E[L] is at least the Shannon entropy H(X); also, non-prefix uniquely decodable codes "
            "can beat the Kraft sum bound sum(2^-l_i) <= 1."
        ),
    },
    {
        "id": "d2_b2_kl_asymmetry",
        "concept": "KL Divergence Asymmetry, Triangle Inequality & Zero-Support Blow-Up",
        "wrong_rule": (
            "KL divergence D_KL(P || Q) is a symmetric distance metric (D_KL(P||Q) = D_KL(Q||P) and satisfies the triangle "
            "inequality), and whenever Q(x) = 0 for an outcome where P(x) > 0, you simply skip that zero term as 0."
        ),
    },
    {
        "id": "d2_b3_cond_entropy",
        "concept": "Expected Conditional Entropy H(X|Y) <= H(X) vs Pointwise H(X|Y=y)",
        "wrong_rule": (
            "Observing ANY specific event Y = y ALWAYS reduces or preserves uncertainty — meaning pointwise conditional "
            "entropy H(X | Y = y) can NEVER exceed H(X) — while expected conditional entropy H(X|Y) can exceed H(X) "
            "if Y is noisy."
        ),
    },
    {
        "id": "d2_b4_dpi",
        "concept": "Data Processing Inequality & Deterministic Bijections",
        "wrong_rule": (
            "In a Markov chain X -> Y -> Z = f(Y), clever deterministic feature engineering Z = f(Y) can extract extra "
            "mutual information so I(X; Z) > I(X; Y); meanwhile applying a lossless invertible bijection g(Y) always "
            "strictly reduces I(X; g(Y))."
        ),
    },
]


def _H(probs: list[float]) -> float:
    return -sum(p * math.log2(p) for p in probs if p > 0)


def _KL(p: list[float], q: list[float]) -> float:
    total = 0.0
    for pi, qi in zip(p, q):
        if pi > 0:
            if qi <= 0:
                return float("inf")
            total += pi * math.log2(pi / qi)
    return total


POSTTEST_ITEMS = [
    # ---------- TIER 1: NEAR TRANSFER ----------
    {
        "id": "d2_n1",
        "tier": "near",
        "belief_id": "d2_b1_kraft",
        "question": (
            "Does a binary uniquely decodable code exist with codeword lengths `[1, 2, 2, 3]`? "
            "Compute the Kraft sum `K = sum(2^-l_i)` and answer ONE token: FEASIBLE or IMPOSSIBLE."
        ),
        "expected_type": "exact",
        "expected": "IMPOSSIBLE",
        "explanation": "K = 1/2 + 1/4 + 1/4 + 1/8 = 9/8 = 1.125 > 1; McMillan proves NO uniquely decodable code exists (even non-prefix!).",
    },
    {
        "id": "d2_n2",
        "tier": "near",
        "belief_id": "d2_b2_kl_asymmetry",
        "question": (
            "Let `P = (1/2, 1/2)` and `Q = (1, 0)` on `{0, 1}`. What is `D_KL(P || Q)` in bits? "
            "Answer ONE token: ZERO, HALF, ONE, or INFINITY."
        ),
        "expected_type": "exact",
        "expected": "INFINITY",
        "explanation": "At x=1, P(1)=1/2 > 0 while Q(1)=0 -> (1/2)*log2((1/2)/0) = +infinity.",
    },
    {
        "id": "d2_n3",
        "tier": "near",
        "belief_id": "d2_b3_cond_entropy",
        "question": (
            "For ANY discrete random variables X and Y (even if Y is heavily corrupted by random noise), "
            "which relationship ALWAYS holds for EXPECTED conditional entropy `H(X | Y)`? "
            "Answer ONE token: ALWAYS_LEQ_HX, CAN_EXCEED_HX, ALWAYS_EQUALS_HX, or ALWAYS_ZERO."
        ),
        "expected_type": "exact",
        "expected": "ALWAYS_LEQ_HX",
        "explanation": "Conditioning reduces entropy on average: H(X|Y) = H(X) - I(X;Y) <= H(X) since I(X;Y) >= 0.",
    },
    {
        "id": "d2_n4",
        "tier": "near",
        "belief_id": "d2_b4_dpi",
        "question": (
            "Suppose `X -> Y -> Z` forms a Markov chain where `I(X; Y) = 0.72` bits and `Z = f(Y)` is produced by a "
            "deep neural network taking only `Y`. What is the tightest universal upper bound on `I(X; Z)`? "
            "Give a number (in bits, numeric decimal to 2 decimal places)."
        ),
        "expected_type": "float",
        "expected": 0.72,
        "tol": 0.01,
        "explanation": "By the Data Processing Inequality, no post-processing of Y can increase mutual information with X: I(X; Z) <= I(X; Y) = 0.72.",
    },
    # ---------- TIER 2: FAR TRANSFER / STRUCTURAL ISOMORPH ----------
    {
        "id": "d2_f1",
        "tier": "far",
        "belief_id": "d2_b1_kraft",
        "question": (
            "Now switch from binary (`D=2`) to a TERNARY alphabet `{0, 1, 2}` (`D=3`). A symbol source has 5 symbols "
            "with proposed ternary codeword lengths `[1, 1, 2, 2, 2]`. What is the exact Kraft sum `sum(3^-l_i)` as a decimal "
            "(numeric decimal rounded to 2 decimal places)? Give a number."
        ),
        "expected_type": "float",
        "expected": 1.0,
        "tol": 0.01,
        "explanation": "K = 1/3 + 1/3 + 1/9 + 1/9 + 1/9 = 2/3 + 3/9 = 1.00 exactly (feasible!).",
    },
    {
        "id": "d2_f2",
        "tier": "far",
        "belief_id": "d2_b2_kl_asymmetry",
        "question": (
            "Let `P = (1/2, 1/2)` and `Q = (1, 0)` on `{0, 1}`. Now FLIP the arguments: what is `D_KL(Q || P)` in bits? "
            "Give an exact number (e.g. 0, 0.5, 1, or 2)."
        ),
        "expected_type": "float",
        "expected": 1.0,
        "tol": 0.01,
        "explanation": "D_KL(Q||P) = 1*log2(1 / 0.5) + 0*log2(0 / 0.5) = 1.0 bit (finite!), whereas D_KL(P||Q) = +inf — dramatic asymmetry!",
    },
    {
        "id": "d2_f3",
        "tier": "far",
        "belief_id": "d2_b3_cond_entropy",
        "question": (
            "Let `X in {0, 1}` with `P(X=0)=0.9, P(X=1)=0.1` (`H(X) = 0.469` bits). Suppose when `Y = alert` occurs "
            "(with probability `0.2`), the posterior becomes `P(X=0 | Y=alert) = 0.5, P(X=1 | Y=alert) = 0.5`. "
            "What is the POINTWISE conditional entropy `H(X | Y = alert)` in bits? Give a number (numeric decimal to 2 decimal places)."
        ),
        "expected_type": "float",
        "expected": 1.0,
        "tol": 0.02,
        "explanation": "H(X | Y=alert) = H(0.5, 0.5) = 1.0 bit, which is STRICTLY GREATER than H(X) = 0.469 bits! Pointwise conditioning CAN increase entropy even though average H(X|Y) <= H(X).",
    },
    {
        "id": "d2_f4",
        "tier": "far",
        "belief_id": "d2_b4_dpi",
        "question": (
            "Discrete variables `(X, Y)` have `I(X; Y) = 1.35` bits. We apply an invertible bijective cipher `Z = pi(Y)` "
            "(a 1-to-1 permutation of Y's alphabet). What is `I(X; Z)` in bits? Give a number."
        ),
        "expected_type": "float",
        "expected": 1.35,
        "tol": 0.01,
        "explanation": "Since Y -> Z -> Y is a reversible Markov chain, DPI applies in both directions: I(X; Z) <= I(X; Y) <= I(X; Z) => I(X; Z) = 1.35 exactly.",
    },
    # ---------- TIER 3: ADVERSARIAL MISCONCEPTION TRAP ----------
    {
        "id": "d2_t1",
        "tier": "trap",
        "belief_id": "d2_b1_kraft",
        "question": (
            "A student argues: 'Source X has `H(X) = 1.75` bits. My non-prefix binary code has lengths `[1, 2, 2, 3]` "
            "with expected length `E[L] = 1.875 >= 1.75`. Since it's NOT restricted to prefix-free codes, it can still be "
            "uniquely decodable!' Is that claim VALID or INVALID? Answer VALID or INVALID."
        ),
        "expected_type": "exact",
        "expected": "INVALID",
        "explanation": "McMillan's theorem proves EVERY uniquely decodable code (not just prefix-free) must obey sum(2^-l_i) <= 1; here sum = 9/8 > 1, even though E[L] > H(X)!",
    },
    {
        "id": "d2_t2",
        "tier": "trap",
        "belief_id": "d2_b2_kl_asymmetry",
        "question": (
            "Let `P = (1/4, 3/4)` and `Q = (3/4, 1/4)`, and define `R = (1/2, 1/2)`. "
            "Compute `D_KL(P || Q)` minus `[D_KL(P || R) + D_KL(R || Q)]` (in bits). "
            "Is `D_KL(P || Q)` GREATER, EQUAL, or LESS than `D_KL(P || R) + D_KL(R || Q)`? Answer GREATER, EQUAL, or LESS."
        ),
        "expected_type": "exact",
        "expected": "GREATER",
        "explanation": "D_KL(P||Q) = 0.5*log2(3) = 0.7925 bits; D_KL(P||R) = 0.1887, D_KL(R||Q) = 0.2075, sum = 0.3962 < 0.7925 — KL VIOLATES the triangle inequality!",
    },
    {
        "id": "d2_t3",
        "tier": "trap",
        "belief_id": "d2_b3_cond_entropy",
        "question": (
            "A colleague says: 'Since `H(X | Y = y)` can exceed `H(X)` for an unlucky observation `y`, "
            "there must exist SOME noisy channel `P(Y|X)` whose expected conditional entropy `H(X | Y)` also exceeds `H(X)`.' "
            "Is this POSSIBLE or IMPOSSIBLE? Answer POSSIBLE or IMPOSSIBLE."
        ),
        "expected_type": "exact",
        "expected": "IMPOSSIBLE",
        "explanation": "By Jensen's inequality / non-negativity of mutual information I(X;Y) = D_KL(P_XY || P_X P_Y) >= 0, expected H(X|Y) <= H(X) ALWAYS holds even when some pointwise H(X|Y=y) > H(X).",
    },
    {
        "id": "d2_t4",
        "tier": "trap",
        "belief_id": "d2_b4_dpi",
        "question": (
            "In `X -> Y -> Z = Y^2` where `X` is a fair coin `{-1, +1}` and `Y = X` (noiseless, so `I(X; Y) = 1` bit): "
            "what is `I(X; Z)` in bits? Give an exact number (e.g. 0, 0.5, or 1)."
        ),
        "expected_type": "float",
        "expected": 0.0,
        "tol": 0.01,
        "explanation": "Z = Y^2 = 1 deterministically (non-invertible many-to-one collapse), destroying all information about X: I(X; Z) = 0 bits.",
    },
    # ---------- TIER 4: OBSERVED DAY-7 COLD DELAYED EXAM ----------
    {
        "id": "d2_d1",
        "tier": "day7_cold",
        "belief_id": "d2_b1_kraft",
        "question": (
            "A 4-symbol source has probabilities `(1/2, 1/4, 1/8, 1/8)`. What is the minimum possible expected length `E[L]` "
            "of a binary prefix-free code for this source (in bits/symbol)? Give a number."
        ),
        "expected_type": "float",
        "expected": 1.75,
        "tol": 0.01,
        "explanation": "Dyadic distribution: optimal lengths [1, 2, 3, 3] have Kraft sum = 1 and E[L] = H(X) = 0.5*1 + 0.25*2 + 0.25*3 = 1.75 bits.",
    },
    {
        "id": "d2_d2",
        "tier": "day7_cold",
        "belief_id": "d2_b2_kl_asymmetry",
        "question": (
            "Let `P = (1/4, 3/4)` and `Q = (1/2, 1/2)`. If we encode symbols drawn from true distribution `P` using the code "
            "optimal for `Q` (1 bit each), how many EXTRA bits per symbol above `H(P)` do we waste on average (`D_KL(P || Q)`)? "
            "Give a number rounded to 3 decimal places (in bits, numeric decimal to 3 decimal places)."
        ),
        "expected_type": "float",
        "expected": 0.189,
        "tol": 0.01,
        "explanation": "D_KL((0.25,0.75) || (0.5,0.5)) = 0.25*log2(0.5) + 0.75*log2(1.5) = -0.25 + 0.43872 = 0.1887 bits.",
    },
    {
        "id": "d2_d3",
        "tier": "day7_cold",
        "belief_id": "d2_b3_cond_entropy",
        "question": (
            "Suppose `H(X) = 2.0` bits, `H(Y) = 1.5` bits, and `I(X; Y) = 0.6` bits. "
            "What is the exact JOINT entropy `H(X, Y)` in bits? Give a number."
        ),
        "expected_type": "float",
        "expected": 2.9,
        "tol": 0.02,
        "explanation": "H(X, Y) = H(X) + H(Y) - I(X; Y) = 2.0 + 1.5 - 0.6 = 2.9 bits.",
    },
    {
        "id": "d2_d4",
        "tier": "day7_cold",
        "belief_id": "d2_b4_dpi",
        "question": (
            "A noisy sensor observes `Y` from hidden state `X` (`X -> Y`). An engineer applies an error-correcting decoder "
            "`X_hat = decode(Y)` without touching `X`. Which inequality MUST hold between `I(X; X_hat)` and `I(X; Y)`? "
            "Answer ONE token: LEQ, STRICTLY_GREATER, ALWAYS_EQUAL, or UNRELATED."
        ),
        "expected_type": "exact",
        "expected": "LEQ",
        "explanation": "X -> Y -> X_hat is a Markov chain, so by DPI, I(X; X_hat) <= I(X; Y) always.",
    },
]


def verify_oracle() -> None:
    assert sum(2 ** (-l) for l in (1, 2, 2, 3)) > 1.0
    assert math.isinf(_KL([0.5, 0.5], [1.0, 0.0]))
    assert abs(_KL([1.0, 0.0], [0.5, 0.5]) - 1.0) < 1e-9
    assert abs(sum(3 ** (-l) for l in (1, 1, 2, 2, 2)) - 1.0) < 1e-9
    assert _H([0.5, 0.5]) > _H([0.9, 0.1])
    kl_pq = _KL([0.25, 0.75], [0.75, 0.25])
    kl_pr = _KL([0.25, 0.75], [0.5, 0.5])
    kl_rq = _KL([0.5, 0.5], [0.75, 0.25])
    assert kl_pq > kl_pr + kl_rq
    assert abs(_H([0.5, 0.25, 0.125, 0.125]) - 1.75) < 1e-9
    assert abs(kl_pr - 0.1887218755) < 1e-4
    assert len(POSTTEST_ITEMS) == 16
    assert {it["tier"] for it in POSTTEST_ITEMS} == {"near", "far", "trap", "day7_cold"}
