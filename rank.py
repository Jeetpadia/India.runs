#!/usr/bin/env python3
"""
Redrob Hackathon — ranking entrypoint.

Usage:
    python rank.py --candidates ./data/candidates.jsonl --out ./submission.csv

No GPU, no network calls, no hosted LLM calls — everything here is plain
Python feature extraction + arithmetic, by design (see submission_spec
Section 3 compute constraints). Designed to run the full 100k pool in well
under the 5-minute / 16GB budget on a single CPU core.
"""
import argparse
import csv
import gzip
import json
import time

from src import features, traps, scoring, reasoning


def load_candidates(path):
    opener = gzip.open if path.endswith(".gz") else open
    with opener(path, "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def rank(candidates_path, out_path, top_n=100):
    t0 = time.time()
    rows = []
    n = 0

    for candidate in load_candidates(candidates_path):
        n += 1
        feat = features.extract(candidate)
        hp = traps.is_honeypot(candidate)
        ks_mult = traps.keyword_stuffing_score(feat)
        score = scoring.final_score(feat, ks_mult, hp)
        reason = reasoning.build(candidate, feat)
        rows.append((candidate["candidate_id"], score, reason, hp))

    # Sort: score desc, then candidate_id ascending for deterministic tie-break
    # (matches validator's required tie-break rule in Section 3).
    rows.sort(key=lambda r: (-r[1], r[0]))
    top = rows[:top_n]

    honeypot_count = sum(1 for r in top if r[3])
    honeypot_rate = honeypot_count / top_n

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["candidate_id", "rank", "score", "reasoning"])
        for i, (cid, score, reason, _) in enumerate(top, start=1):
            w.writerow([cid, i, f"{score:.4f}", reason])

    elapsed = time.time() - t0
    print(f"Scored {n} candidates in {elapsed:.1f}s")
    print(f"Wrote top {top_n} to {out_path}")
    print(f"Honeypot rate in top {top_n}: {honeypot_rate:.1%} "
          f"({honeypot_count}/{top_n}) — must be <= 10% or Stage-3 disqualified")
    if honeypot_rate > 0.10:
        raise SystemExit("FAIL: honeypot rate exceeds 10% threshold, do not submit this CSV")
    return elapsed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--top-n", type=int, default=100)
    args = ap.parse_args()
    rank(args.candidates, args.out, args.top_n)


if __name__ == "__main__":
    main()
