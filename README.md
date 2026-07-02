# Redrob Hackathon — Signal-Aware Explainable Ranker

Ranks the 100k-candidate pool against the Senior AI Engineer JD and produces
the top-100 CSV required by `submission_spec.md`.

## Reproduce

```bash
pip install -r requirements.txt   # no-op, stdlib only
python rank.py --candidates ./data/candidates.jsonl --out ./submission.csv
python validate_submission.py ./submission.csv
```

Runs the full 100k pool in ~15 seconds on a single CPU core, well inside the
5-minute / 16GB / CPU-only / no-network budget. No pre-computation step is
required — everything is done in the single pass above.

## Architecture

```
candidates.jsonl
      │
      ▼
src/features.py   — turns one candidate into ~12 interpretable sub-scores
      │              (title tier, company tier, skill-cluster trust scores,
      │               production-history text signal, experience/location/
      │               notice fit, behavioral-engagement multiplier)
      ▼
src/traps.py      — honeypot detection (internal profile inconsistencies)
      │              + keyword-stuffing detection (skills unsupported by
      │              title/company/history)
      ▼
src/scoring.py    — weighted combination → final_score, honeypots forced
      │              to the bottom of the range
      ▼
src/reasoning.py  — builds the CSV reasoning text directly from the same
      │              features (not from an LLM — can't hallucinate a skill
      │              that isn't on the record)
      ▼
  submission.csv
```

## Why no ML library, no embeddings model, no LLM

The compute constraints (CPU-only, no GPU, no network, 5-minute budget)
rule out calling a hosted LLM per candidate and make a real-time embeddings
model impractical to justify for a one-shot ranking pass. Instead of
building something that *looks* like an ML system but is secretly a
disguised keyword matcher, we scanned the full dataset first
(`scripts/scan_dataset.py`) and found it uses a **closed vocabulary**: 47
job titles, 63 companies, 133 skills, 28 locations. That makes an explicit,
hand-tiered rule system both fast and — more importantly — fully
defensible: every weight in `src/config.py` traces back to a specific
sentence in `job_description.docx`, and every reasoning string traces back
to a real field on the candidate record.

## What each trap check catches

- **Honeypots** (`src/traps.py::honeypot_flags`): three independent
  internal-inconsistency signals found by scanning the dataset — a skill
  rated "expert" with 0 months of use, career-history duration exceeding
  stated total experience, and job date ranges that don't match their own
  stated duration. Together these flag 58 candidates, in the ballpark of
  the doc's "~80 honeypots." Honeypots score in the 0.001–0.002 range,
  nowhere near the top 100. Verified: **0% honeypot rate in top 100** on
  the full run.
- **Keyword stuffing**: candidates with strong core-skill scores but no
  supporting title, company tier, or production-history text get a 0.35×
  penalty. ~6,400 of 100k candidates hit this pattern.
- **CV/speech-without-NLP**: JD explicitly disqualifies computer-vision/
  speech candidates without NLP/IR overlap — penalized 0.6×.
- **"Framework tourist"**: JD's explicit "<12mo of LangChain calling
  OpenAI" pattern — penalized 0.7×, distinct from candidates with real
  pre-LLM production ML history who happen to also list LangChain.

## Methodology summary (also in submission_metadata.yaml)

Rule-based, fully explainable ranker over 12 engineered features derived
directly from JD text, combined with a linear weighted score (weights sum
to 1.0, set from the JD's own stated priority order) and a behavioral
availability multiplier (0.35–1.0) built from `redrob_signals`. Honeypots
and keyword-stuffing/CV-without-NLP/framework-tourist patterns are
penalized via dedicated trap detectors built by scanning the actual
dataset for internally-inconsistent profiles, not assumed a priori.
Runtime: ~15s for 100k candidates on a single CPU core.

## Repo layout

```
rank.py                 # CLI entrypoint
src/config.py            # JD-derived tier maps and skill clusters
src/features.py           # per-candidate feature extraction
src/traps.py               # honeypot + keyword-stuffing detection
src/scoring.py              # weighted score combination
src/reasoning.py             # feature-grounded reasoning text
validate_submission.py       # organizer-provided format validator
submission_metadata.yaml     # portal metadata mirror
data/candidate_schema.json    # organizer-provided schema (kept for reference)
```

`data/candidates.jsonl` itself is gitignored (465MB) — download it fresh
per the hackathon bundle instructions before running `rank.py`.
