"""Bounded search of original topic labels and approved public locators."""

import re

from . import references
from .results import Envelope, failure
from .routing import _CITY, _label, PROJECT_FIELDS


_ASSUMPTION = "Dated locators only. No project applicability or compliance decision."
_MUNICIPAL = ("permit fees", "inspections", "contacts", "plumbing", "alterations", "permits")
_ELECTRICAL = ("plan review", "electrical code", "electrical notification")
_BUILDING = ("transition", "amendments", "historical edition", "2024 edition")
_CITIES = {city.casefold(): city for city in _CITY}
_EDITION = "Which Ontario Building Code edition or regulation number do you mean?"
_PLACE = "Which municipality governs this site?"
_USE = "Is this a small house, a commercial space or another use?"
# Require full topic coverage. An unrelated qualifier such as 'parking'
# must not produce building links just because it precedes 'permit'.
_FILLER = set("""
    a an the and for to of in on or do i need is it where what which when how
    can get find locate link cite show me please required apply check my with
    ontario ontairo city building bulding buildng interior work house commercial
    move moving replace replacing small schedule department
""".split())
_CODE = set("""
    obc code edition editions regulation regulations o reg adopting adoption
    rule numbered old historical historic label its era current archive
""".split())


def _terms():
    data = references._read("terms.json")
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        raise references.IncompatibleSnapshot
    topics = data["topics"]
    names = _MUNICIPAL + _ELECTRICAL + _BUILDING
    if not isinstance(topics, dict) or topics.keys() != set(names):
        raise ValueError
    phrases = {}
    for name in names:
        topic = topics[name]
        sources = topic["sources"]
        allowed = (set().union(*_CITY.values()) if name in _MUNICIPAL
                   else set(references._RIGHTS) - {"csa"})
        if (not isinstance(sources, list) or not sources or not set(sources) <= allowed
                or len(sources) != len(set(sources))
                or not isinstance(topic["terms"], list) or not topic["terms"]):
            raise ValueError
        for term in topic["terms"]:
            if not references._text(term) or term in phrases:
                raise ValueError
            phrases[term] = name
    return topics, phrases


def _parse(words, phrases):
    """Consume longer phrases first, independent of JSON key order."""
    found, rest, places = set(), set(), set()
    while words:
        for size in range(min(3, len(words)), 0, -1):
            phrase = " ".join(words[:size])
            if phrase in _CITIES:
                places.add(_CITIES[phrase])
                words = words[size:]
                break
            if phrase in phrases:
                found.add(phrases[phrase])
                words = words[size:]
                break
        else:
            rest.add(words[0])
            words = words[1:]
    return found, rest - _FILLER, places


def _intent(words, phrases, city, use):
    """Resolve one topic or ask a question before loading any inventory."""
    found, rest, places = _parse(words, phrases)
    if places and places != {city}:
        return None, "clarify", _PLACE
    if {"national", "nbc", "canada", "canadian", "2020"}.intersection(words):
        return None, "clarify", "Do you mean a national publication or an Ontario adoption date?"
    # A year alone cannot switch an electrical request to a building edition.
    if found.intersection(_ELECTRICAL) and "2024" in words and "163/24" not in words:
        found.discard("2024 edition")
    historical = "historical edition" in found or bool(
        rest.intersection({"old", "historical", "historic", "archive"})
    )
    if historical and ("2024 edition" in found or "current" in rest):
        return None, "clarify", _EDITION
    if found.intersection(_MUNICIPAL):
        if not city:
            return None, "clarify", _PLACE
        if rest.intersection({"new", "construction"}):
            return None, "clarify", "Is the project new construction or an interior alteration?"
        uses = {"house", "commercial"}.intersection(words)
        if uses and uses != {use}:
            return None, "clarify", _USE
        if not rest and found <= set(_MUNICIPAL):
            return next(k for k in _MUNICIPAL if k in found), "matched", None
    elif found and found <= set(_ELECTRICAL) and rest <= {"edition", "o", "reg", "regulation"}:
        return next(k for k in _ELECTRICAL if k in found), "matched", None
    elif found.intersection(_BUILDING) or rest.intersection(_CODE):
        if rest - _CODE or not found <= set(_BUILDING):
            return None, "unknown", _EDITION
        if "historical edition" in found and "amendments" in found:
            return None, "clarify", _EDITION
        if not found or (not rest and found <= {"historical edition", "2024 edition"}
                         and not {"332/12", "163/24"}.intersection(words)):
            return None, "clarify", _EDITION
        return next(k for k in _BUILDING if k in found), "matched", None
    return None, "unknown", "Which permit, inspection, code edition or electrical topic do you mean?"


def _candidates(place, ids, topic, use, clock, event):
    inventory = references._RIGHTS if place == "Ontario" else _CITY[place]
    report = references._report(place, inventory, clock, event, for_lookup=True)
    candidates = []
    for key in ids:
        if key not in inventory:
            continue
        item = report["sources"][key]
        if item["jurisdiction"] != place or "lookup" not in item["dependent_outputs"]:
            raise ValueError
        if item["building_use"] not in ("Unassessed", use):
            continue
        start, end = item["effective_from"], item["effective_until"]
        if event and ((start and event < start) or (end and event >= end)):
            continue
        if item["status"] == "future":
            continue
        link = {
            "source_id": key, "title": item["scope"], "authority": item["authority"],
            "url": item["url"], "edition": item["edition"], "amendment": item["amendment"],
            "checked_on": item["checked_on"], "version": report["version"],
            "status": item["status"], "reason": topic,
        }
        # Stable ties use the topic's editorial order. Never promote an
        # expired check or review over unexpired metadata.
        priority = {"verified": 0, "stale": 2}.get(item["status"], 1)
        candidates.append((priority, link, item["gaps"]))
    return sorted(candidates, key=lambda row: row[0])[:3]


def _search(query, city, use, clock, event):
    words = re.findall(r"\d+/\d+|[^\W_]+", query.casefold())
    result = {"as_of": clock, "event_date": event, "matches": [], "questions": []}
    questions = result["questions"]
    electrical_table = ({"table", "tables"}.intersection(words)
                        and {"oesc", "electrical", "wiring"}.intersection(words))
    if electrical_table or {"csa", "ampacity", "c22"}.intersection(words):
        result["status"] = "restricted_lookup"
        for _, link, gaps in _candidates("Ontario", ["csa"], "publisher", use, clock, event):
            result["publisher"] = link
            questions.extend(gaps)
        if not questions:
            questions.append("Which edition and permissions can the publisher confirm?")
        return result

    topics, phrases = _terms()
    topic, result["status"], question = _intent(words, phrases, city, use)
    if question:
        questions.append(question)
        return result
    place = city if topic in _MUNICIPAL else "Ontario"
    candidates = _candidates(place, topics[topic]["sources"], topic, use, clock, event)
    for _, link, gaps in candidates:
        result["matches"].append(link)
        questions.extend(gaps)
    if use not in ("house", "commercial"):
        questions = [q for q in questions if q != "Which building use is in scope?"]
        questions.insert(0, _USE)
    if not candidates:
        result["status"] = "unknown"
        questions.append("Which authority covers this topic, building use and date?")
    result["questions"] = list(dict.fromkeys(questions))
    return result


def lookup(operation: str, inputs: dict[str, object]) -> Envelope:
    try:
        query = inputs["query"]
        if (inputs.keys() - PROJECT_FIELDS - {"query"} or not references._text(query)
                or not query.isprintable() or len(query) > 256):
            raise ValueError
        for key in ("municipality", "building_use"):
            if key in inputs and not _label(inputs[key]):
                raise ValueError
        city = inputs.get("municipality")
        use = inputs.get("building_use")
        clock = references._date(inputs["as_of"]) if "as_of" in inputs else None
        event = references._date(inputs["event_date"]) if "event_date" in inputs else None
    except (KeyError, ValueError):
        return failure(operation, "invalid_inputs", "Supply a short query, optional municipality, "
                       "building_use, as_of and event_date (YYYY-MM-DD).")
    try:
        result = _search(query, city if city in _CITY else None, use, clock, event)
    except references.IncompatibleSnapshot:
        return failure(operation, "incompatible_snapshot", "Expected lookup schema 1.")
    except references.SNAPSHOT_ERRORS:
        return failure(operation, "invalid_snapshot", "Invalid or unauthorized lookup data.")
    return {
        "schema_version": 1, "operation": operation,
        "inputs": {} if result["status"] == "restricted_lookup" else dict(inputs),
        "result": result, "units": {}, "warnings": [], "error": None,
        "assumptions": [_ASSUMPTION],
        "provenance": {"source": operation, "version": "1"},
    }
