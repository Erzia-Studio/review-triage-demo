# Post-release review triage demo

Group one- and two-star app reviews by app, version, and issue from a CSV export. All included data is synthetic. The demo does not call Google Play or Apify, compare snapshots, detect edits, assign issue labels, or track releases. Map your export to this demo schema before using it.

## Run

Python 3.12.6 tested on Windows. No third-party packages, credentials, or network access are needed.

```sh
python3 review_triage.py sample.csv
python3 -m unittest -v test_review_triage
```

Use `-` instead of a file path to read CSV from stdin. Required columns: `app_id,review_id,updated_at,rating,version,change,issue`. Use a timezone-bearing ISO timestamp and a rating from 1 to 5. The change type must be `new` or `edited`. An empty version is unknown (JSON `null`); an empty issue is `unclassified`. Issue categories are inputs, not inferred from text.

Reviews are deduplicated by app and review ID. The most recently updated record wins, then only ratings of 1 or 2 count. Conflicting duplicates with the same time fail; resolve the conflict before running. Output sorts by app, version (unknown last), descending count and issue. The sample has 6 unique reviews, 4 low ratings, and 3 groups: 1 sync at Notes 1.1, 2 login at Reader 2.2 and 1 crash with unknown version. A valid empty result exits 0 and prints JSON. Malformed data or unreadable files exit 2 and report an error to stderr, not a misleading result.
