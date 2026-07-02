"""
Feature extraction for a single candidate.

Design principle: every number this module produces should be explainable
in one sentence, because the reasoning.py module builds its output text
directly from these features (not from a black box), and because Stage 5
means defending these choices out loud.
"""
from datetime import date

from . import config as cfg

PROFICIENCY_WEIGHT = {"beginner": 0.25, "intermediate": 0.5, "advanced": 0.75, "expert": 1.0}


def _skill_trust(skill):
    """
    A skill's contribution is discounted if it's not backed by real duration.
    This is deliberate: 'expert' proficiency with 0 months used is the
    dataset's honeypot pattern (see redrob_signals_doc / our own data scan:
    84 candidates hit this exact combination). Trust factor also softly
    protects against plain keyword-stuffing more generally.
    """
    prof = PROFICIENCY_WEIGHT.get(skill.get("proficiency", "beginner"), 0.25)
    months = skill.get("duration_months", 0) or 0
    duration_factor = min(1.0, months / 12.0)  # full trust at 1+ year used
    # a skill with *some* endorsements from a real platform carries a little
    # extra trust independent of self-reported duration
    endorsement_factor = min(1.0, (skill.get("endorsements", 0) or 0) / 10.0)
    return prof * max(duration_factor, 0.15 * endorsement_factor)


def _skill_cluster_score(skills, cluster):
    return sum(_skill_trust(s) for s in skills if s["name"] in cluster)


def title_score(candidate):
    return cfg.TITLE_TIER.get(candidate["profile"]["current_title"], 0)


def company_score(candidate):
    """Best (max) company tier across the whole career history, so a
    candidate who *used to* work at a strong product company still gets
    credit even if they're currently at a consulting firm — matches the
    JD's explicit carve-out: 'currently at one of these companies but have
    prior product-company experience, that's fine.'"""
    tiers = [cfg.COMPANY_TIER.get(job["company"], 2) for job in candidate["career_history"]]
    return max(tiers) if tiers else 2


def is_consulting_only(candidate):
    companies = {job["company"] for job in candidate["career_history"]}
    return len(companies) > 0 and companies.issubset(cfg.CONSULTING_FIRMS_ALL)


def skill_scores(candidate):
    skills = candidate.get("skills", [])
    return {
        "embeddings": _skill_cluster_score(skills, cfg.EMBEDDINGS_SKILLS),
        "vector_search": _skill_cluster_score(skills, cfg.VECTOR_SEARCH_SKILLS),
        "python": _skill_cluster_score(skills, cfg.PYTHON_SKILL),
        "finetune": _skill_cluster_score(skills, cfg.FINETUNE_SKILLS),
        "ltr": _skill_cluster_score(skills, cfg.LTR_SKILLS),
        "infra": _skill_cluster_score(skills, cfg.INFRA_SKILLS),
        "general_ai": _skill_cluster_score(skills, cfg.GENERAL_AI_SKILLS),
        "off_target_ai": _skill_cluster_score(skills, cfg.OFF_TARGET_AI_SKILLS),
        "framework_only": _skill_cluster_score(skills, cfg.FRAMEWORK_ENTHUSIAST_SKILLS),
    }


def is_cv_without_nlp(sk):
    """JD: CV/speech/robotics people without NLP/IR exposure are not a fit."""
    return sk["off_target_ai"] > 1.0 and (sk["embeddings"] + sk["vector_search"] + sk["general_ai"]) < 0.3


def is_framework_tourist(sk, years_of_experience):
    """JD: '<12mo of LangChain-calls-OpenAI' pattern, unless deep pre-LLM ML history."""
    core = sk["embeddings"] + sk["vector_search"] + sk["python"]
    return (sk["framework_only"] > 0.5 and core < 0.3
            and years_of_experience < cfg.RECENT_ONLY_EXPERIENCE_THRESHOLD_YEARS)


def _text_blob(candidate):
    parts = [candidate["profile"].get("summary", ""), candidate["profile"].get("headline", "")]
    for job in candidate["career_history"]:
        parts.append(job.get("description", ""))
    return " ".join(parts).lower()


def production_signal_score(candidate):
    """
    Counts free-text evidence of *actually building* ranking/retrieval/search
    systems, weighted by whether that job was at a real product company.
    This is what rescues the JD's 'plain-language Tier 5' — a candidate
    whose title is 'Backend Engineer' but whose career history describes
    shipping a recommendation system at a product company.
    """
    blob = _text_blob(candidate)
    hits = sum(1 for term in cfg.PRODUCTION_SIGNAL_TERMS if term in blob)
    weight = 1.0 if company_score(candidate) >= 3 else 0.5
    return min(3.0, hits * 0.4) * weight


def eval_framework_hit(candidate):
    blob = _text_blob(candidate)
    return any(term in blob for term in cfg.EVAL_FRAMEWORK_TERMS)


def experience_fit(years):
    """
    JD: '5-9 years, range not requirement.' Full credit inside the band,
    smooth falloff outside it rather than a hard cutoff (JD explicitly says
    it'll consider people outside the band with strong signals elsewhere).
    """
    lo, hi = 5.0, 9.0
    if lo <= years <= hi:
        return 1.0
    if years < lo:
        return max(0.0, 1.0 - (lo - years) / 4.0)   # zero credit by ~1 YOE
    return max(0.0, 1.0 - (years - hi) / 8.0)        # gentle falloff for very senior


def location_fit(candidate):
    loc = candidate["profile"]["location"]
    if loc in cfg.LOCATION_TIER:
        return cfg.LOCATION_TIER[loc]
    if loc in cfg.NON_INDIA_LOCATIONS:
        # 'case-by-case, no visa sponsorship' — only rescued by relocation willingness
        return 1.0 if candidate["redrob_signals"].get("willing_to_relocate") else cfg.NON_INDIA_DEFAULT
    return cfg.INDIA_LOCATION_DEFAULT


def notice_period_fit(candidate):
    """JD: 'sub-30-day notice loved, can buy out up to 30, 30+ still in
    scope but bar gets higher.'"""
    days = candidate["redrob_signals"].get("notice_period_days", 60)
    if days <= 30:
        return 1.0
    if days <= 60:
        return 0.7
    return max(0.3, 1.0 - (days - 60) / 180.0)


def behavioral_multiplier(candidate):
    """
    Turns engagement/availability signals into a single [0.35, 1.0]
    multiplier applied on top of the fit score. A perfect-on-paper profile
    that's disengaged should not outrank an engaged, slightly-weaker one —
    this is the JD's explicit instruction, not an assumption.
    """
    sig = candidate["redrob_signals"]

    last_active = date.fromisoformat(sig["last_active_date"])
    days_inactive = (date(2026, 6, 1) - last_active).days  # dataset "as-of" reference
    recency = 1.0 if days_inactive <= 30 else (0.6 if days_inactive <= 90 else (0.3 if days_inactive <= 180 else 0.1))

    response = sig.get("recruiter_response_rate", 0.0)
    open_to_work = 1.0 if sig.get("open_to_work_flag") else 0.7
    offer_accept = sig.get("offer_acceptance_rate", -1)
    offer_factor = 1.0 if offer_accept < 0 else (0.5 + 0.5 * offer_accept)

    raw = 0.4 * recency + 0.3 * response + 0.15 * open_to_work + 0.15 * offer_factor
    return 0.35 + 0.65 * raw  # floor at 0.35 so a great skills match is never zeroed out


def extract(candidate):
    yoe = candidate["profile"]["years_of_experience"]
    sk = skill_scores(candidate)
    return {
        "candidate_id": candidate["candidate_id"],
        "title_tier": title_score(candidate),
        "company_tier": company_score(candidate),
        "consulting_only": is_consulting_only(candidate),
        "skills": sk,
        "cv_without_nlp": is_cv_without_nlp(sk),
        "framework_tourist": is_framework_tourist(sk, yoe),
        "production_signal": production_signal_score(candidate),
        "eval_framework_hit": eval_framework_hit(candidate),
        "experience_fit": experience_fit(yoe),
        "years_of_experience": yoe,
        "location_fit": location_fit(candidate),
        "notice_fit": notice_period_fit(candidate),
        "behavioral_multiplier": behavioral_multiplier(candidate),
    }
