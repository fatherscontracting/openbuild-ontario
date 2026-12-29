"""Summarize a synthetic worksheet locally. See docs/measurement.md."""

from datetime import date, timedelta
import json
from pathlib import Path
import sys


PANEL = "toronto-en-CA-mock-v1"
SLOTS = {"slab_1", "slab_2", "permit_1", "permit_2"}
END_DAYS = {"baseline": -1, "day90": 90, "day180": 180}
COUNTS = {
    "visibility": ("bing_citations", "google_impressions", "referrals"),
    "adoption": ("downstream_projects", "contributions", "downloads"),
    "business": ("qualified_enquiries", "awarded_jobs"),
}


def unique_fields(pairs):
    # The default JSON decoder would silently replace an earlier run.
    record = dict(pairs)
    if len(record) != len(pairs):
        raise ValueError("duplicate field")
    return record


def check_fields(record, fields):
    if not isinstance(record, dict) or record.keys() != set(fields):
        raise ValueError("unexpected or missing fields")


def sample(answers):
    check_fields(answers, SLOTS)
    observed = cited = mention_only = 0
    for tags in answers.values():
        if tags is None:
            continue
        if not isinstance(tags, list) or any(tag not in ("repo", "docs", "mention") for tag in tags):
            raise ValueError("invalid answer tags")
        observed += 1
        if "repo" in tags or "docs" in tags:
            cited += 1
        elif "mention" in tags:
            mention_only += 1
    return {
        "observed": observed,
        "unavailable": len(SLOTS) - observed,
        "cited": cited,
        "mention_only": mention_only,
        "citation_percent": round(100 * cited / observed, 2) if observed else None,
    }


def measure(data):
    check_fields(data, {"synthetic_release", "panel", *END_DAYS})
    if data["panel"] != PANEL or not isinstance(data["synthetic_release"], str):
        raise ValueError("invalid panel or release")
    release = date.fromisoformat(data["synthetic_release"])
    if release.isoformat() != data["synthetic_release"]:
        raise ValueError("expected YYYY-MM-DD")

    report = {"synthetic_release": release.isoformat(), "panel": PANEL}
    for name, offset in END_DAYS.items():
        window = data[name]
        check_fields(window, {"start", "end", "answers", *COUNTS})
        end = release + timedelta(days=offset)
        start = end - timedelta(days=6)
        if (window["start"], window["end"]) != (start.isoformat(), end.isoformat()):
            raise ValueError("incompatible reporting period")

        result = {"start": start.isoformat(), "end": end.isoformat(), "sample": sample(window["answers"])}
        for group, fields in COUNTS.items():
            counts = window[group]
            check_fields(counts, fields)
            if any(n is not None and (type(n) is not int or n < 0) for n in counts.values()):
                raise ValueError("expected nonnegative count or null")
            result[group] = counts
        report[name] = result

    baseline = report["baseline"]["sample"]
    for name in ("day90", "day180"):
        current = report[name]["sample"]
        current["change_from_baseline_pp"] = (
            current["citation_percent"] - baseline["citation_percent"]
            if current["unavailable"] == baseline["unavailable"] == 0 else None
        )
    return report


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python scripts/measure.py examples/metrics.json")
    try:
        source = Path(sys.argv[1]).read_text(encoding="utf-8")
        report = measure(json.loads(source, object_pairs_hook=unique_fields))
    except (OSError, ValueError, OverflowError, RecursionError):
        sys.exit("Invalid worksheet. Check fields, panel and periods in docs/measurement.md.")
    print(json.dumps(report, indent=2))
