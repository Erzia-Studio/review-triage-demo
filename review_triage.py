import argparse
import csv
import json
import sys
from collections import Counter
from datetime import datetime, timezone

FIELDS = {"app_id", "review_id", "updated_at", "rating", "version", "change", "issue"}


def summarize(stream):
    reader = csv.DictReader(stream, strict=True)
    names = reader.fieldnames or []
    if not FIELDS.issubset(names) or len(names) != len(set(names)):
        raise ValueError("CSV headers must include: " + ", ".join(sorted(FIELDS)))
    latest = {}
    seen = {}
    for row in reader:
        try:
            if None in row or any(row[name] is None for name in names):
                raise ValueError("wrong number of columns")
            app, rid = (row[k].strip() for k in ("app_id", "review_id"))
            if not app or not rid:
                raise ValueError("missing app_id or review_id")
            stamp = datetime.fromisoformat(row["updated_at"].strip().replace("Z", "+00:00"))
            if stamp.tzinfo is None:
                raise ValueError("updated_at requires a timezone")
            stamp = stamp.astimezone(timezone.utc)
            rating = int(row["rating"])
            if not 1 <= rating <= 5:
                raise ValueError("rating must be 1–5")
            change = row["change"].strip().lower()
            if change not in {"new", "edited"}:
                raise ValueError("change must be 'new' or 'edited'")
            issue = row["issue"].strip() or "unclassified"
            version = row["version"].strip() or None
            entry = stamp, rating, change, version, issue
            key = app, rid, stamp
            if key in seen and entry != seen[key]:
                raise ValueError("conflicting duplicate with the same updated_at")
            seen[key] = entry
            old = latest.get((app, rid))
            if old is None or stamp > old[0]:
                latest[app, rid] = entry
        except ValueError as exc:
            raise ValueError(f"CSV line {reader.line_num}: {exc}") from exc

    counts = Counter(
        (app, version, issue)
        for (app, _), (_, rating, _, version, issue) in latest.items()
        if rating <= 2
    )
    ordered = sorted(counts, key=lambda k: (k[0], k[1] is None, k[1] or "", -counts[k], k[2]))
    return {
        "unique_reviews": len(latest),
        "low_rating_reviews": sum(counts.values()),
        "issue_counts": [
            {"app_id": app, "version": version, "issue": issue, "count": counts[app, version, issue]}
            for app, version, issue in ordered
        ],
    }


def main():
    parser = argparse.ArgumentParser(description="Summarize low-rated new or edited reviews from a CSV file.")
    parser.add_argument("csv_file", help="UTF-8 CSV path or - for stdin")
    args = parser.parse_args()
    try:
        if args.csv_file == "-":
            result = summarize(sys.stdin)
        else:
            with open(args.csv_file, encoding="utf-8-sig", newline="") as stream:
                result = summarize(stream)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
