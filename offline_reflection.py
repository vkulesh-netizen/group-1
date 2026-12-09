"""Lab 11 offline reflection over completed runs and optional analyst ratings.

Run separately from Streamlit. Lab 10's utility function ranks the resulting
recommendations using counts of affected, unresolved, and analyst-flagged runs.
The report contains aggregate counts and recommendations for team review.
"""
import argparse
import json
import math
from collections import Counter
from pathlib import Path

from feedback_log import ANALYST_RATINGS, SCHEMA_VERSION

BASE_WEIGHTS = {"frequency": 0.25, "unresolved": 0.5, "analyst_flags": 0.25}
MIN_FEEDBACK_RUNS = 3

RECOMMENDATIONS = {
    "no_evidence": "Review corpus coverage and retrieval keywords using approved sources.",
    "uncited_claim": "Review citation instructions and draft parsing.",
    "citation_not_retrieved": "Check whether the prompt clearly identifies the returned passage IDs.",
    "low_support": "Review claim wording, passage selection, and lexical QA examples.",
    "analyst_flagged": "Review the usefulness and scope of answers flagged by analysts.",
}


def read_record(path):
    """Skip unreadable or malformed files so other runs can still be reviewed."""
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return record if isinstance(record, dict) else None


def propose_weights(active, signals):
    """Return a normalized candidate using one bounded update per batch.

    Week 11 separates feedback collection from adjustment. Signals here
    indicate what needs review, so stronger signals increase the corresponding
    priority by up to 10%. Re-reading the same batch with the same active
    profile gives the same candidate. The command never activates it.
    """
    adjusted = {key: weight * (1 + 0.1 * signals[key]) for key, weight in active.items()}
    total = sum(adjusted.values())
    return {key: value / total for key, value in adjusted.items()}


def load_weights(path):
    """Accept only a complete, positive, normalized profile."""
    weights = read_record(path)
    if (weights is None or weights.keys() != BASE_WEIGHTS.keys()
            or any(type(value) not in (int, float) or not 0 < value < 1
                   for value in weights.values())
            or not math.isclose(sum(weights.values()), 1.0)):
        raise ValueError("Expected a JSON object with three positive weights summing to 1.")
    return weights


def analyze(log_dir, weights=None):
    """Group QA gaps and analyst ratings, then score and propose a profile."""
    weights = BASE_WEIGHTS if weights is None else weights
    affected = Counter()
    unresolved = Counter()
    flagged = Counter()
    ratings = Counter()
    reviewed = skipped = 0
    feedback_runs = unresolved_runs = flagged_runs = qa_gap_runs = 0

    # Read one completed run at a time. A rating sidecar belongs to its run
    # and must not be counted as another completed question.
    for path in sorted(Path(log_dir).glob("run-*.json")):
        if path.name.endswith(".rating.json"):
            continue
        record = read_record(path)
        if (not record or record.get("schema_version") != SCHEMA_VERSION
                or not isinstance(record.get("feedback"), list)
                or not isinstance(record.get("outcome"), dict)):
            skipped += 1
            continue
        reviewed += 1
        final_attempt = record["outcome"].get("revision_count")
        rating_record = read_record(path.with_suffix(".rating.json")) or {}
        rating = rating_record.get("rating")
        if rating in ANALYST_RATINGS:
            ratings[rating] += 1

        # A category gets at most one vote per run, even if it occurs in
        # multiple claims or in both the original draft and the revision.
        gaps = set()
        remaining = set()
        for entry in record["feedback"]:
            if not isinstance(entry, dict):
                continue
            gap = entry.get("gap")
            if not isinstance(gap, str) or gap not in RECOMMENDATIONS or gap == "analyst_flagged":
                continue
            gaps.add(gap)
            if entry.get("attempt") == final_attempt:
                remaining.add(gap)
        if rating == "needs_improvement":
            gaps.add("analyst_flagged")
            # A rating describes the final displayed outcome and does not
            # diagnose the cause. Keep it separate from the QA categories.
            flagged.update(gaps)
        feedback_runs += bool(gaps)
        qa_gap_runs += bool(gaps - {"analyst_flagged"})
        unresolved_runs += bool(remaining)
        flagged_runs += rating == "needs_improvement"
        affected.update(gaps)
        unresolved.update(remaining)

    # Score with the selected profile first. A candidate is reported separately
    # so its proposal never changes this batch's ranking.
    priorities = []
    for gap, count in affected.items():
        # Scale normalized weights by four to retain the original score with
        # the baseline profile (one point, two points, one point).
        utility = 4 * (weights["frequency"] * count
                       + weights["unresolved"] * unresolved[gap]
                       + weights["analyst_flags"] * flagged[gap])
        priorities.append({
            "category": gap,
            "affected_runs": count,
            "unresolved_runs": unresolved[gap],
            "analyst_flagged_runs": flagged[gap],
            "priority": utility,
            "recommendation": RECOMMENDATIONS[gap],
        })
    return {
        "reviewed_runs": reviewed,
        "skipped_runs": skipped,
        "analyst_ratings": dict(ratings),
        "active_weights": weights,
        "feedback_runs": feedback_runs,
        "candidate_weights": propose_weights(weights, {
            "frequency": qa_gap_runs / feedback_runs,
            "unresolved": unresolved_runs / feedback_runs,
            "analyst_flags": flagged_runs / feedback_runs,
        }) if feedback_runs >= MIN_FEEDBACK_RUNS else None,
        "priorities": sorted(priorities, key=lambda row: (-row["priority"], row["category"])),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--log-dir", type=Path, default=Path("logs"))
    parser.add_argument("--profile", type=Path, help="Use a team-approved weights JSON file.")
    parser.add_argument("--write-candidate", type=Path, help="Save a candidate JSON file for team review.")
    args = parser.parse_args()
    try:
        weights = load_weights(args.profile) if args.profile else BASE_WEIGHTS
    except ValueError as exc:
        parser.error(str(exc))
    if (args.profile and args.write_candidate
            and args.profile.resolve() == args.write_candidate.resolve()):
        parser.error("Choose a separate file for the candidate profile.")
    report = analyze(args.log_dir, weights)
    if args.write_candidate and report["candidate_weights"] is not None:
        try:
            # Exclusive creation protects earlier candidates and approved
            # profiles even when two offline reviews run concurrently.
            with args.write_candidate.open("x", encoding="utf-8") as stream:
                json.dump(report["candidate_weights"], stream, indent=2)
        except OSError as exc:
            parser.error(str(exc))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
