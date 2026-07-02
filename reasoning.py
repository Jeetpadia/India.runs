"""
Reasoning generator.

Deliberately NOT an LLM call (banned by the compute constraints anyway).
Every clause is built directly from a real field on the candidate record,
so it's structurally impossible for this to hallucinate a skill or employer
the candidate doesn't have. Variation across candidates comes from which
clauses actually apply (a real property of the data) plus a deterministic,
candidate_id-seeded choice of phrasing among a few equivalent templates —
deterministic so re-running rank.py on the same input reproduces the exact
same CSV, which Stage 3 requires.
"""
import hashlib

from . import config as cfg

OPENERS = [
    "{title} with {yoe:.1f} yrs",
    "{yoe:.1f}-year {title}",
    "{title} ({yoe:.1f} yrs experience)",
]


def _pick(seed_str, pool):
    h = int(hashlib.md5(seed_str.encode()).hexdigest(), 16)
    return pool[h % len(pool)]


def _top_skill_names(candidate, cluster, k=2):
    names = [s["name"] for s in candidate.get("skills", []) if s["name"] in cluster]
    return names[:k]


def build(candidate, feat):
    cid = candidate["candidate_id"]
    prof = candidate["profile"]
    parts = []

    opener = _pick(cid, OPENERS).format(title=prof["current_title"], yoe=feat["years_of_experience"])
    parts.append(opener)

    # --- honeypot: short-circuit with an honest flag, no padding ---
    from . import traps
    hp_flags = traps.honeypot_flags(candidate)
    if hp_flags:
        return f"{opener}; profile has an internal inconsistency ({hp_flags[0].replace('_', ' ')}) — excluded as a likely honeypot."

    strengths = []
    concerns = []

    core_names = _top_skill_names(candidate, cfg.EMBEDDINGS_SKILLS | cfg.VECTOR_SEARCH_SKILLS)
    if core_names:
        strengths.append(f"hands-on with {', '.join(core_names)}")
    elif feat["production_signal"] > 0.3:
        strengths.append("career history shows real ranking/retrieval work despite a generic title")
    else:
        concerns.append("no direct embeddings/vector-search skill evidence")

    if feat["company_tier"] >= 3:
        best_company = max(candidate["career_history"], key=lambda j: cfg.COMPANY_TIER.get(j["company"], 2))["company"]
        strengths.append(f"product-company background ({best_company})")
    elif feat["consulting_only"]:
        concerns.append("career is consulting-only, no product-company exposure")

    if feat["eval_framework_hit"]:
        strengths.append("shows evaluation-framework literacy (NDCG/MRR/MAP or A/B mentioned)")

    if feat["cv_without_nlp"]:
        concerns.append("AI background is CV/speech-heavy with little NLP/IR overlap")
    if feat["framework_tourist"]:
        concerns.append("skills read as recent LangChain/prompting exposure only, not deep production ML history")

    notice = candidate["redrob_signals"]["notice_period_days"]
    if notice > 60:
        concerns.append(f"{notice}-day notice period is long")

    loc = prof["location"]
    if feat["location_fit"] <= 1 and loc not in cfg.NON_INDIA_LOCATIONS:
        concerns.append(f"based in {loc}, outside the Pune/Noida/NCR hub")
    elif loc in cfg.NON_INDIA_LOCATIONS and not candidate["redrob_signals"].get("willing_to_relocate"):
        concerns.append(f"based in {loc} and not flagged willing to relocate; no visa sponsorship")

    bm = feat["behavioral_multiplier"]
    if bm < 0.55:
        concerns.append("low recent engagement/response signals suggest limited actual availability")

    if not strengths:
        strengths.append("adjacent experience only")

    strength_txt = "; ".join(strengths[:2])
    text = f"{opener}: {strength_txt}."
    if concerns:
        text += f" Concern: {concerns[0]}."
    return text
