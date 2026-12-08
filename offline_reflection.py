"""Lab 11 offline reflection over completed runs and optional analyst ratings.

Run separately from Streamlit. Lab 10's utility function ranks the resulting
recommendations using counts of affected, unresolved, and analyst-flagged runs.
The report contains aggregate counts and recommendations for team review.
"""
import argparse
import json
from collections import Counter
from pathlib import Path

from feedback_log import ANALYST_RATINGS, SCHEMA_VERSION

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


def analyze(log_dir):
    """Group QA gaps by type and prioritize improvements across past runs."""
    affected = Counter()
    unresolved = Counter()
    flagged = Counter()
    ratings = Counter()
    reviewed = skipped = 0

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
        affected.update(gaps)
        unresolved.update(remaining)

    priorities = []
    for gap, count in affected.items():
        # Lab 10 weighted utility: frequency gives the base priority.
        # An unresolved QA gap weighs twice as much as one base occurrence.
        # Each analyst flag contributes one additional point.
        utility = count + 2 * unresolved[gap] + flagged[gap]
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
        "priorities": sorted(priorities, key=lambda row: (-row["priority"], row["category"])),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--log-dir", type=Path, default=Path("logs"))
    args = parser.parse_args()
    print(json.dumps(analyze(args.log_dir), indent=2))


if __name__ == "__main__":
    main()
