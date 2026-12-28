"""Read-only status of the packaged Ontario metadata. No standards retrieval."""

from datetime import date
from importlib.resources import files
import json

from .results import Envelope, failure


# Compare coverage of the same building instrument, never unrelated editions.
_BUILDING = ("building-adoption", "building-amendment", "building-updates", "compendium")
_RIGHTS = {
    "building-history": "ontario-law",
    "building-adoption": "ontario-law",
    "building-transition": "ontario-law",
    "building-amendment": "ontario-law",
    "compendium": "ontario-guidance",
    "building-updates": "ontario-guidance",
    "electrical-adoption": "ontario-law",
    "esa-notification": "esa",
    "oesc": "esa",
    "esa-order": "esa",
    "csa": "csa",
}
_FIELDS = {
    "authority", "jurisdiction", "building_use", "scope", "url", "edition",
    "amendment", "published_on", "consolidated_on", "effective_from",
    "effective_until", "checked_on", "check_until", "accessible", "owner",
    "review", "rights_id", "dependent_outputs",
}
_REVIEW = {"reviewer", "signed_evidence", "reviewed_on", "expires_on", "version"}
_ASSUMPTION = "Reference metadata only. No project decisions or regulated calculations."


def _date(value: object) -> str:
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError
    return value


def _unique(pairs):
    obj = dict(pairs)
    if len(pairs) != len(obj):
        raise ValueError
    return obj


def _read(name):
    path = files(__package__).joinpath("data", *name.split("/"))
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique)


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _validate_rights(rights, inventory):
    """Require a complete decision and evidence for each publisher we link."""
    _date(rights["checked_on"])
    decisions = ("link", "hold", "conditional")
    if (rights["default"] != "hold" or type(rights["release_authorized"]) is not bool
            or not all(_text(rights["decisions"][d]) for d in decisions)):
        raise ValueError
    fields = ("publisher", "edition", "intended_use", "basis", "notice",
              "accountable_role", "requires", "fallback")
    actions = ("link", "quotation", "adaptation", "tables", "indexing",
               "redistribution", "commercial")
    for rights_id in set(inventory.values()):
        rule = rights["sources"][rights_id]
        if not all(_text(rule[field]) for field in fields):
            raise ValueError
        if not isinstance(rule["urls"], list) or not all(map(_text, rule["urls"])):
            raise ValueError
        if any(rule["uses"][action] not in decisions for action in actions):
            raise ValueError
        # Only public locators are used. A conditional decision is a hold.
        if rule["uses"]["link"] != "link":
            raise ValueError


def _validate(rights_id, item, rights):
    if not isinstance(item, dict) or item.keys() != _FIELDS:
        raise ValueError
    if item["rights_id"] != rights_id:
        raise ValueError
    for key in ("authority", "building_use", "scope", "edition", "url"):
        if not _text(item[key]):
            raise ValueError
    for key in ("jurisdiction", "amendment", "owner"):
        if item[key] is not None and not _text(item[key]):
            raise ValueError
    outputs = item["dependent_outputs"]
    if (not isinstance(outputs, list) or not outputs or not all(map(_text, outputs))
            or len(set(outputs)) != len(outputs) or type(item["accessible"]) is not bool):
        raise ValueError
    if _date(item["checked_on"]) >= _date(item["check_until"]):
        raise ValueError
    for key in ("published_on", "consolidated_on", "effective_from", "effective_until"):
        if item[key] is not None:
            _date(item[key])
    if item["effective_until"] and item["effective_from"]:
        if item["effective_until"] <= item["effective_from"]:
            raise ValueError
    review = item["review"]
    if review is not None:
        if (not isinstance(review, dict) or review.keys() != _REVIEW
                or not all(map(_text, review.values()))
                or _date(review["reviewed_on"]) >= _date(review["expires_on"])):
            raise ValueError

    rule = rights[item["rights_id"]]
    if not item["url"].startswith("https://") or item["url"] not in rule["urls"]:
        raise ValueError


def _assess(item, version, as_of, event, conflict, rights_checked_on, jurisdiction,
            *, for_lookup=False):
    """Evaluate reference freshness only. Keep every independent gap visible."""
    gaps = []
    states = []

    def gap(state, question):
        states.append(state)
        gaps.append(question)

    if not as_of:
        gap("unknown", "What is the evaluation date?")
    elif as_of < item["checked_on"]:
        gap("future", "What evidence was checked by the evaluation date?")
    elif as_of >= item["check_until"]:
        gap("stale", "Has the authority been checked again?")
    if as_of and as_of < rights_checked_on:
        gap("future", "Which rights had been checked by the evaluation date?")
    if not item["accessible"]:
        gap("unknown", "Can the authority confirm the inaccessible source?")
    if item["jurisdiction"] != jurisdiction:
        gap("unknown", "Which jurisdiction applies?")
    if conflict:
        gap("conflicting", "Which amendment coverage has Ontario confirmed?")
    if not event:
        gap("unknown", "What is the event date?")
    if not item["effective_from"]:
        gap("unknown", "When did this version take effect?")
    elif event and event < item["effective_from"]:
        gap("future", "Which earlier version covers the event?")
    elif event and item["effective_until"] and event >= item["effective_until"]:
        gap("stale", "Which later version covers the event?")

    review = item["review"]
    if not review or review["version"] != version:
        gap("link-only", "Where is the signed independent review of this snapshot?")
    elif as_of and as_of < review["reviewed_on"]:
        gap("future", "Was a review available by the evaluation date?")
    elif (as_of and as_of >= review["expires_on"]) or review["reviewed_on"] < item["checked_on"]:
        gap("stale", "Has the current evidence been reviewed again?")
    if not item["owner"]:
        gap("link-only", "Who maintains this reference?")
    if item["building_use"] == "Unassessed":
        gap("link-only", "Which building use is in scope?")
    # Status reports preserve the first gap. Search must filter a future
    # review and demote expiry even when other facts are also missing.
    status = states[0] if states else "verified"
    if for_lookup:
        if "future" in states:
            status = "future"
        elif "stale" in states:
            status = "stale"
    return {"status": status, "gaps": gaps}


class IncompatibleSnapshot(ValueError):
    """An installed resource needs a different reader."""


SNAPSHOT_ERRORS = (OSError, KeyError, TypeError, ValueError, RecursionError)


def _report(jurisdiction, inventory, as_of, event, source_id=None, *, for_lookup=False):
    snapshot = _read(f"sources/{jurisdiction.lower()}.json")
    rights = _read("rights.json")
    for data in (snapshot, rights):
        if type(data["schema_version"]) is not int or data["schema_version"] != 1:
            raise IncompatibleSnapshot
    version = snapshot["version"]
    sources = snapshot["sources"]
    if (snapshot.keys() != {"schema_version", "version", "sources"} or not _text(version)
            or not isinstance(sources, dict) or sources.keys() != inventory.keys()):
        raise ValueError
    _validate_rights(rights, inventory)
    for key, item in sources.items():
        _validate(inventory[key], item, rights["sources"])
        if jurisdiction != "Ontario" and (
            item["jurisdiction"] != jurisdiction
            or item["authority"] != rights["sources"][inventory[key]]["publisher"]
        ):
            raise ValueError

    conflict = False
    if jurisdiction == "Ontario":
        amendments = {sources[key]["amendment"] for key in _BUILDING}
        conflict = len(amendments) != 1 or None in amendments

    records = {}
    for key, item in sources.items():
        if source_id is not None and source_id != key:
            continue
        record = _assess(item, version, as_of, event, key in _BUILDING and conflict,
                         rights["checked_on"], jurisdiction, for_lookup=for_lookup)
        for field in ("authority", "scope", "url", "edition", "amendment", "checked_on"):
            record[field] = item[field]
        if for_lookup:
            for field in ("jurisdiction", "effective_from", "effective_until",
                          "accessible", "check_until"):
                record[field] = item[field]
        if jurisdiction != "Ontario" or for_lookup:
            record["building_use"] = item["building_use"]
            record["dependent_outputs"] = item["dependent_outputs"]
        if key in ("building-transition", "building-history"):
            record["gaps"].append(
                "Can Ontario confirm 332/12 given permit, design, application and start dates?"
            )
        if key == "csa":
            record["refusal"] = "restricted_lookup"
            record["gaps"].extend([
                "Which edition applies?",
                "What rights cover indexing and use of the requested material?",
            ])
        records[key] = record
    return {"version": version, "as_of": as_of, "event_date": event, "sources": records}


def snapshot_status(operation: str, inputs: dict[str, object]) -> Envelope:
    try:
        as_of = _date(inputs["as_of"])
        event = _date(inputs["event_date"]) if "event_date" in inputs else None
        source_id = inputs.get("source_id")
        if inputs.keys() - {"as_of", "event_date", "source_id"}:
            raise ValueError
        if "source_id" in inputs and (not _text(source_id) or source_id not in _RIGHTS):
            return failure(operation, "invalid_inputs", "Unknown source_id.")
    except (KeyError, ValueError):
        return failure(operation, "invalid_inputs",
                       "Supply as_of, optional event_date (YYYY-MM-DD) and optional source_id.")

    try:
        result = _report("Ontario", _RIGHTS, as_of, event, source_id)
    except IncompatibleSnapshot:
        return failure(operation, "incompatible_snapshot",
                       "Unsupported reference or rights schema. Expected version 1.")
    except SNAPSHOT_ERRORS:
        return failure(operation, "invalid_snapshot",
                       "Missing, invalid or unauthorized reference data.")

    return {
        "schema_version": 1,
        "operation": operation,
        "inputs": dict(inputs),
        "result": result,
        "units": {},
        "assumptions": [_ASSUMPTION],
        "provenance": {"source": "ontario", "version": result["version"]},
        "warnings": [],
        "error": None,
    }
