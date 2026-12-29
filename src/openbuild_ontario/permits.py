"""Local Toronto research. Only permit_import can contact the publisher."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from http.client import HTTPException, HTTPSConnection
import json
import re
from statistics import median
from urllib.parse import urlencode
from uuid import UUID

from .results import Envelope, failure


_HOST = "ckan0.cf.opendata.inter.prod-toronto.ca"
_FEEDS = {
    "active": "building-permits-active-permits",
    "cleared": "Cleared Building Permits since 2017",
}
_FIELDS = {
    "_id": "int", "PERMIT_NUM": "text", "REVISION_NUM": "text", "STATUS": "text",
    "APPLICATION_DATE": "date", "ISSUED_DATE": "date", "COMPLETED_DATE": "date",
}
_LICENCE = "https://open.toronto.ca/open-data-licence/"
_DEFAULT = "Contains information licensed under the Open Government Licence – Toronto."
_STAGES = ("unissued", "issued", "completed")
_EXCLUSIONS = ("missing", "invalid_dates", "uncertain", "conflicting")
_PAGE = 1000


@dataclass(frozen=True)
class _Review:
    """One reviewed pair only. Pin both metadata and projected contents."""

    accessed: date
    metadata_digest: str
    rows_digest: str
    active_credit: str
    cleared_credit: str


# No clearance for real data. No CLI, environment or file override.
_REVIEW: _Review | None = None


def _get(action, **params):
    # No proxy, URL from metadata, pagination link or redirect handling.
    connection = HTTPSConnection(_HOST, timeout=20)
    try:
        connection.request("GET", f"/api/3/action/{action}?{urlencode(params)}")
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError
        raw = response.read(8_000_001)
        if len(raw) > 8_000_000:
            raise ValueError
        payload = json.loads(raw.decode("utf-8"))
        if payload["success"] is not True or not isinstance(payload["result"], dict):
            raise ValueError
        return payload["result"]
    finally:
        connection.close()


def _resource(kind, package):
    name = f"building-permits-{kind}-permits"
    if (package["name"] != name or package["private"] is not False
            or package["state"] != "active" or package["is_retired"] is not False
            or package["license_id"] != "open-government-licence-toronto"):
        raise ValueError
    resource, = (r for r in package["resources"]
                 if r["name"] == _FEEDS[kind] and r["datastore_active"] is True)
    if (resource["package_id"] != package["id"] or resource["state"] != "active"
            or str(UUID(resource["id"])) != resource["id"]):
        raise ValueError
    return resource["id"]


def _search(resource, limit, offset=0):
    page = _get("datastore_search", resource_id=resource, limit=limit,
                fields=",".join(_FIELDS), sort="_id asc", offset=offset)
    if (page["resource_id"] != resource or page["total_was_estimated"] is not False
            or type(page["total"]) is not int or not 0 <= page["total"] <= 2_000_000
            or not isinstance(page["records"], list) or len(page["records"]) > limit
            or len(page["fields"]) != len(_FIELDS)
            or {f["id"]: f["type"] for f in page["fields"]} != _FIELDS):
        raise ValueError
    return page


def _rows(resource, metadata):
    total = metadata["total"]
    offset = last = 0
    while offset < total:
        page = _search(resource, _PAGE, offset)
        records = page["records"]
        if (page["total"] != total or page["fields"] != metadata["fields"]
                or not records or offset + len(records) > total):
            raise ValueError
        for row in records:
            if (row.keys() != _FIELDS.keys() or type(row["_id"]) is not int
                    or row["_id"] <= last or any(
                        row[k] is not None and not isinstance(row[k], str)
                        for k in _FIELDS if k != "_id")):
                raise ValueError
            last = row["_id"]
            yield row
        offset += len(records)


def _canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False).encode()


def _import_pair(today):
    sources = {}
    provenance = {"source": "toronto-permits", "version": "1", "accessed": today.isoformat(),
                  "licence": _LICENCE, "terms": "Open Government Licence – Toronto v1.0"}
    for kind in _FEEDS:
        package = _get("package_show", id=f"building-permits-{kind}-permits")
        resource = _resource(kind, package)
        provenance[kind] = resource
        sources[kind] = (package, _search(resource, 0))
    review = _REVIEW
    if (not review or review.accessed != today
            or sha256(_canonical(sources)).hexdigest() != review.metadata_digest):
        raise ValueError
    provenance["active_credit"] = review.active_credit or _DEFAULT
    provenance["cleared_credit"] = review.cleared_credit or _DEFAULT

    digest = sha256()

    def projected():
        for kind, (_, metadata) in sources.items():
            for row in _rows(provenance[kind], metadata):
                digest.update(_canonical([kind, row]) + b"\n")
                yield row

    counts = _classify(projected(), today)
    if digest.hexdigest() != review.rows_digest:
        raise ValueError
    return counts, provenance


def _observation(row, today):
    status = row["STATUS"]
    application, issue, completion = (row[k] for k in (
        "APPLICATION_DATE", "ISSUED_DATE", "COMPLETED_DATE"))
    if (not application or not status or (status in ("Issued", "Completed") and not issue)
            or (status == "Completed" and not completion)):
        return "missing", None
    supplied = [d for d in (application, issue, completion) if d]
    try:
        dates = [date.fromisoformat(d) for d in supplied]
    except ValueError:
        return "invalid_dates", None
    if ([d.isoformat() for d in dates] != supplied or dates != sorted(dates)
            or dates[0] < date(1999, 10, 1) or dates[-1] > today):
        return "invalid_dates", None
    if status == "Application Received" and not issue and not completion:
        return "unissued", None
    if (status == "Issued" and not completion) or status == "Completed":
        return ("completed" if completion else "issued"), (dates[1] - dates[0]).days
    return "uncertain", None


def _classify(rows, today):
    # Exact repeats (including overlap) collapse. Never pick a winner on conflict.
    unique = {}
    counts = Counter()
    spans = defaultdict(list)
    permits = defaultdict(set)
    for row in rows:
        number, revision = row["PERMIT_NUM"], row["REVISION_NUM"]
        if not number or not number.strip() or not revision:
            counts["missing"] += 1
            continue
        if not re.fullmatch("[0-9]{2}", revision):
            counts["uncertain"] += 1
            continue
        key = (number.strip(), revision)
        observation = {k: row[k] for k in _FIELDS if k not in (
            "_id", "PERMIT_NUM", "REVISION_NUM")}
        if unique.setdefault(key, observation) != observation:
            unique[key] = None
    for (number, _), row in unique.items():
        category, days = _observation(row, today) if row else ("conflicting", None)
        counts[category] += 1
        permits[category].add(number)
        if days is not None:
            spans[category].append(days)
    return counts, permits, spans


def _report(counts, permits, spans):
    # Use independent permit numbers as a second floor, even for exclusions.
    cells = _STAGES + _EXCLUSIONS
    hidden = {k for k in cells if len(permits[k]) < 10}
    if len(hidden) == 1:
        hidden.add(min((k for k in cells if k not in hidden), key=counts.__getitem__))
    visible = {k: None if k in hidden else counts[k] for k in cells}
    return {
        "included": None if hidden else sum(counts[k] for k in _STAGES),
        "excluded": None if hidden else sum(counts[k] for k in _EXCLUSIONS),
        "counts": visible,
        "median_days": {k: None if k in hidden else median(spans[k]) for k in _STAGES[1:]},
    }


def _synthetic():
    start = date(2024, 1, 1)
    for status, size in (("Issued", 10), ("Completed", 9), ("Application Received", 12),
                         ("Issued", 11)):
        for i in range(1, size + 1):
            yield {
                "PERMIT_NUM": f"example-{size}-{i}", "REVISION_NUM": "00", "STATUS": status,
                "APPLICATION_DATE": None if size == 11 else start.isoformat(),
                "ISSUED_DATE": None if status == "Application Received"
                else (start + timedelta(days=i)).isoformat(),
                "COMPLETED_DATE": "2024-02-01" if status == "Completed" else None,
            }


def permit_cohorts(operation: str, inputs: dict[str, object]) -> Envelope:
    if inputs:
        return failure(operation, "invalid_inputs", "Permit operations accept no inputs.")
    if operation == "permit_import":
        try:
            counts, provenance = _import_pair(datetime.now(timezone.utc).date())
        except (ValueError, TypeError, KeyError, AttributeError, RecursionError, OSError, HTTPException):
            return failure(operation, "import_unavailable",
                           "No verified Toronto pair available. Use permit_report for synthetic data.")
    else:
        counts = _classify(_synthetic(), date(2024, 2, 1))
        provenance = {"source": "synthetic", "version": "1"}
    return {
        "schema_version": 1, "operation": operation, "inputs": {},
        "result": _report(*counts),
        "units": {"counts": "1", "included": "1", "excluded": "1", "median_days": "days"},
        "assumptions": [
            "One observation per permit and revision. Unkeyed exclusions count by row.",
            "Calendar days from application entry to issuance within each stage.",
            "Null means withheld. Cells require at least ten distinct permits.",
        ],
        "provenance": provenance,
        "warnings": ["Local research only. No publication approval, service standard or forecast."],
        "error": None,
    }
