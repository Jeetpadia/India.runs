"""
Final scoring.

score = clip( base_fit(features) * penalty_multipliers * behavioral_multiplier, 0, 1 )

Weights below sum to 1.0 across the "base fit" terms and were set directly
from the JD's own stated priority order (embeddings/vector-search production
experience and Python are "things you absolutely need"; fine-tuning/LTR/infra
are "would like but won't reject you for"; eval-framework literacy gets its
own explicit slice because the JD calls it out as a hard requirement even
though it isn't a listed skill tag in this dataset).

Honeypots are not just down-weighted — they're forced to the bottom of the
score range entirely, per the JD: profiles like this are "forced to
relevance tier 0 in the ground truth."
"""
from . import config as cfg

WEIGHTS = {
    "title": 0.15,
    "company": 0.08,
    "embeddings": 0.15,
    "vector_search": 0.15,
    "python": 0.07,
    "production_signal": 0.12,
    "eval_framework": 0.05,
    "nice_to_have": 0.08,
    "experience": 0.06,
    "location": 0.05,
    "notice": 0.04,
}
assert abs(sum(WEIGHTS.values()) - 1.0) < 1e-9


def base_fit(feat):
    sk = feat["skills"]
    nice_to_have = min(1.0, (sk["finetune"] + sk["ltr"] + sk["infra"] + sk["general_ai"]) / 3.0)

    consulting_penalty = 0.5 if feat["consulting_only"] else 1.0
    company_term = (feat["company_tier"] / 5.0) * consulting_penalty

    off_target_penalty = 1.0 if sk["off_target_ai"] < 1.0 else max(0.4, 1.0 - 0.15 * sk["off_target_ai"])

    fit = (
        WEIGHTS["title"] * (feat["title_tier"] / 5.0)
        + WEIGHTS["company"] * company_term
        + WEIGHTS["embeddings"] * min(1.0, sk["embeddings"] / 1.5)
        + WEIGHTS["vector_search"] * min(1.0, sk["vector_search"] / 1.5)
        + WEIGHTS["python"] * min(1.0, sk["python"] / 1.0)
        + WEIGHTS["production_signal"] * min(1.0, feat["production_signal"] / 3.0)
        + WEIGHTS["eval_framework"] * (1.0 if feat["eval_framework_hit"] else 0.0)
        + WEIGHTS["nice_to_have"] * nice_to_have
        + WEIGHTS["experience"] * feat["experience_fit"]
        + WEIGHTS["location"] * (feat["location_fit"] / 3.0)
        + WEIGHTS["notice"] * feat["notice_fit"]
    )
    return fit * off_target_penalty


def final_score(feat, keyword_stuffing_multiplier, is_honeypot):
    if is_honeypot:
        # Deterministic, tiny, distinguishable score — keeps sort stable
        # without ever letting a honeypot rank inside the top 100 next to
        # a genuine low-fit-but-real candidate.
        return round(0.001 + 0.0001 * (feat["title_tier"]), 6)

    cv_penalty = 0.4 if feat["cv_without_nlp"] else 1.0
    tourist_penalty = 0.3 if feat["framework_tourist"] else 1.0

    fit = base_fit(feat) * keyword_stuffing_multiplier * cv_penalty * tourist_penalty
    score = fit * feat["behavioral_multiplier"]
    return round(max(0.0, min(1.0, score)), 4)
