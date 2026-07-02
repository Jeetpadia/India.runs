"""
Trap detection.

These checks were derived by scanning the full 100k-candidate file for
internally-inconsistent profiles *before* writing any thresholds — see
scripts/scan_honeypots.py. Three independent inconsistency signals turned up:

  1. A skill marked "expert" proficiency with 0 months of duration
     (~21 candidates as the sole trigger, ~1300 expert-rated skills total
     across the pool so this is a rare, deliberate combination).
  2. Total career_history duration_months exceeding stated
     years_of_experience by more than 2 years.
  3. A career_history entry whose start/end dates don't match its own
     stated duration_months by more than ~7 months.

Together these flag 58 distinct candidates out of 100k — in the ballpark of
the doc's "~80 honeypots," treated here as a heuristic proxy, not a claim of
having recovered the exact ground-truth list. A submission's honeypot rate
is checked post-hoc against this list before finalizing the CSV.
"""
from datetime import date


def _parse(d):
    return date.fromisoformat(d) if d else date(2026, 6, 1)


def honeypot_flags(candidate):
    flags = []

    for s in candidate.get("skills", []):
        if s.get("proficiency") == "expert" and (s.get("duration_months", 0) or 0) == 0:
            flags.append("expert_skill_zero_duration")
            break

    total_months = sum(j["duration_months"] for j in candidate["career_history"])
    yoe_months = candidate["profile"]["years_of_experience"] * 12
    if total_months > yoe_months + 24:
        flags.append("career_history_exceeds_stated_experience")

    for j in candidate["career_history"]:
        s, e = _parse(j["start_date"]), _parse(j["end_date"])
        expected_days = j["duration_months"] * 30
        if abs((e - s).days - expected_days) > 210:
            flags.append("job_dates_dont_match_duration")
            break

    return flags


def is_honeypot(candidate):
    return len(honeypot_flags(candidate)) > 0


def keyword_stuffing_score(feat):
    """
    High core-skill score but no title/company/production-history support
    is exactly the trap the JD calls out: 'all the AI keywords listed as
    skills but whose title is Marketing Manager.' Returns a 0-1 penalty
    multiplier (1.0 = no penalty, lower = more stuffing-like).
    """
    core_skill_strength = feat["skills"]["embeddings"] + feat["skills"]["vector_search"]
    has_support = (feat["title_tier"] >= 2) or (feat["production_signal"] > 0.3)
    if core_skill_strength > 1.0 and not has_support:
        return 0.35
    return 1.0
