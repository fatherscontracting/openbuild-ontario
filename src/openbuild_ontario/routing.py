"""Local questions and dated public links. Never infer a municipality or permit."""

from copy import deepcopy
from dataclasses import dataclass

from . import references
from .results import Envelope, failure


def _inventory(prefix, *pages):
    return {f"{prefix}-{page}": f"{prefix}-guidance" for page in pages}


_CITY = {
    "Toronto": dict.fromkeys(
        ("toronto-house", "toronto-commercial", "toronto-contact", "toronto-fees"),
        "toronto-guidance",
    ),
    "Mississauga": dict.fromkeys(
        ("mississauga-projects", "mississauga-permits"), "mississauga-guidance",
    ),
    "Brampton": _inventory("brampton", "permits", "house"),
    "Vaughan": _inventory("vaughan", "permits", "plumbing", "commercial"),
    "Markham": _inventory("markham", "permits", "projects", "fees"),
    "Richmond Hill": _inventory("richmond-hill", "permits", "commercial"),
    "Oakville": _inventory("oakville", "permits", "house"),
    "Burlington": _inventory("burlington", "permits", "applications"),
    "Pickering": _inventory("pickering", "permits"),
    "Ajax": _inventory("ajax", "permits", "zoning"),
    "Whitby": _inventory("whitby", "permits"),
    "Oshawa": _inventory("oshawa", "permits", "inspections"),
}
_WATER = {"bathroom", "plumbing", "replace_fixture", "move_fixture", "drainage", "reverse_driveway"}
PROJECT_FIELDS = {"as_of", "event_date", "municipality", "building_use"}
_SCOPE = {
    "alteration": "Which rooms, walls and services will change?",
    "bathroom": "Will any bathroom fixtures, drains or wiring move?",
    "plumbing": "Which water connections, fixtures and drains will change?",
    "replace_fixture": "Will the replacement stay in place with unchanged connections?",
    "move_fixture": "Where will the fixture move and how will its connections change?",
    "drainage": "Which drains or service connections will change?",
    "reverse_driveway": "How does the reverse-sloping driveway affect drainage and drawings?",
    "change_use": "What are the existing and proposed uses of each space?",
    "added_area": "Which addition guide applies and how much floor area will be added?",
    "electrical": "Which wiring changes, notification dates and inspections should ESA confirm separately?",
}


def _label(value):
    return (isinstance(value, str) and 0 < len(value) <= 64
            and value.isprintable() and bool(value.strip()))


@dataclass(frozen=True)
class Project:
    city: str | None
    use: str | None
    as_of: str
    event: str | None

    @classmethod
    def parse(cls, inputs):
        for field in ("municipality", "building_use"):
            if field in inputs and not _label(inputs[field]):
                raise ValueError
        city = inputs.get("municipality")
        return cls(city if city in _CITY else None, inputs.get("building_use"),
                   references._date(inputs["as_of"]),
                   references._date(inputs["event_date"]) if "event_date" in inputs else None)

    def questions(self):
        questions = []
        if not self.city:
            questions.append("Which municipality governs this site?")
        if self.use not in ("house", "commercial"):
            questions.append("Is this a small house, a commercial space or another use?")
        if not self.event:
            questions.append("What is the event date?")
        return questions

    def sources(self, local, provincial=(), *, operation="route_project"):
        """Select only from fixed inventories. Keep each snapshot version with its link."""
        sources = {}
        for place, keys in ((self.city, local), ("Ontario", provincial)):
            if not place or not keys:
                continue
            inventory = references._RIGHTS if place == "Ontario" else _CITY[place]
            report = references._report(place, inventory, self.as_of, self.event)
            for key in keys:
                record = report["sources"][key]
                if place != "Ontario" and (
                    operation not in record["dependent_outputs"]
                    or record["building_use"] not in ("Unassessed", self.use)
                ):
                    raise ValueError
                sources[key] = {field: record[field] for field in (
                    "authority", "url", "edition", "checked_on", "status", "gaps",
                )}
                sources[key]["version"] = report["version"]
        return sources


def _route(project, scope):
    questions = project.questions()
    local, provincial = [], []
    if not scope or any(work not in _SCOPE for work in scope):
        questions.append("What work is planned, including plumbing and electrical changes?")
    for work in scope:
        if work == "electrical" and not project.city:
            questions.append("Which electrical authority covers the wiring changes?")
        elif work in _SCOPE:
            questions.append(_SCOPE[work])
    if project.city:
        questions.append("Which city contact can confirm zoning, current forms and inspections?")
        provincial.append("building-adoption")
        if project.city == "Toronto":
            local.append("toronto-contact")
            if (project.use in ("house", "commercial") and "added_area" not in scope
                    and any(work in _SCOPE for work in scope)):
                local.append(f"toronto-{project.use}")
            if project.use == "house" and "reverse_driveway" not in scope:
                questions.append("Is there a reverse-sloping driveway or a drainage change?")
        elif project.city == "Mississauga":
            local.extend(["mississauga-projects", "mississauga-permits"])
        else:
            # Each directory includes the municipal contact, even for unresolved work.
            prefix = project.city.lower().replace(" ", "-")
            local.append(f"{prefix}-permits")
            if project.city == "Markham":
                local.append("markham-projects")
            elif project.city == "Burlington":
                local.append("burlington-applications")
            elif project.city == "Brampton" and project.use == "house":
                local.append("brampton-house")
            elif project.city in ("Richmond Hill", "Vaughan") and project.use == "commercial":
                local.append(f"{prefix}-commercial")
            if _WATER.intersection(scope):
                if project.city == "Vaughan":
                    local.append("vaughan-plumbing")
                elif project.city == "Oakville" and project.use == "house":
                    local.append("oakville-house")
                questions.append("Which authority handles the building drains and any service connection?")
        if "electrical" in scope:
            provincial.append("esa-notification")
        if "added_area" not in scope and "change_use" not in scope:
            questions.append("Will the use change or floor area increase?")
        elif "added_area" not in scope:
            questions.append("Will the floor area increase?")
        elif "change_use" not in scope:
            questions.append("Will the use change?")
    return {
        "as_of": project.as_of, "event_date": project.event, "questions": questions,
        "sources": project.sources(local, provincial),
    }


def route_project(operation: str, inputs: dict[str, object]) -> Envelope:
    try:
        project = Project.parse(inputs)
        scope = inputs.get("scope", [])
        if (inputs.keys() - PROJECT_FIELDS - {"scope"} or not isinstance(scope, list)
                or len(scope) > 32 or not all(map(_label, scope)) or len(scope) != len(set(scope))):
            raise ValueError
    except (KeyError, ValueError):
        return failure(operation, "invalid_inputs",
                       "Supply as_of, optional event_date (YYYY-MM-DD), municipality, "
                       "building_use and a list of distinct scope IDs.")
    try:
        result = _route(project, scope)
    except references.IncompatibleSnapshot:
        return failure(operation, "incompatible_snapshot", "Expected snapshot schema 1.")
    except references.SNAPSHOT_ERRORS:
        return failure(operation, "invalid_snapshot", "Invalid or unauthorized routing data.")
    return {
        "schema_version": 1, "operation": operation, "inputs": deepcopy(inputs),
        "result": result, "units": {}, "warnings": [], "error": None,
        "assumptions": ["Questions and dated links only. No permit decision."],
        "provenance": {"source": operation, "version": "1"},
    }
