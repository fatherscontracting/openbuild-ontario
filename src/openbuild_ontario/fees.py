"""One supplied CAD area line. A dated locator cannot supply or approve a price."""

from dataclasses import dataclass
from fractions import Fraction

from . import references
from .estimating import _decimal, _money, _rounded
from .results import Envelope, failure
from .routing import PROJECT_FIELDS, Project
from .units import DimensionError, UNITS, parse_measurement


@dataclass(frozen=True)
class AreaLine:
    rate: Fraction
    minimum: Fraction
    start: str
    end: str

    @classmethod
    def parse(cls, inputs):
        if (inputs["line_id"] != "area_rate" or inputs["rate_unit"] != "CAD/m2"
                or inputs["rounding"] != "half_up_cent"
                or inputs["label"] not in ("supplied", "synthetic")
                or type(inputs["exceptions"]) is not bool):
            raise ValueError
        start = references._date(inputs["valid_from"])
        end = references._date(inputs["valid_until"])
        if start >= end:
            raise ValueError
        return cls(_decimal(inputs["rate"], "rate", 6),
                   _decimal(inputs["minimum_cad"], "minimum_cad"), start, end)

    def covers(self, event):
        return event is not None and self.start <= event < self.end


@dataclass(frozen=True)
class ReviewedItem:
    """Internal evidence for one exact area_rate line with half-up cent rounding."""

    version: str
    use: str
    line: AreaLine


# No cleared item accompanies the real locator. Never accept evidence from inputs.
_ITEM: ReviewedItem | None = None


def _eligibility(project, line, exceptions):
    questions = project.questions()
    sources = {}
    if project.city == "Toronto":
        try:
            sources = project.sources(["toronto-fees"], operation="area_fee")
        except references.SNAPSHOT_ERRORS:
            questions.append("Can the missing or unauthorized fee reference be verified?")
    else:
        questions.append("Which local authority can confirm the fee schedule?")
    if exceptions:
        questions.append("Which exceptions apply to this work?")
    if not line.covers(project.event):
        questions.append("Which supplied interval covers the event?")
    locator = sources.get("toronto-fees")
    if (not locator or locator["status"] != "verified" or _ITEM is None
            or _ITEM.version != locator["version"] or _ITEM.use != project.use
            or _ITEM.line != line):
        questions.append("Where is the reviewed schedule item matching this use, rate and minimum?")
    return sources, questions


def area_fee(operation: str, inputs: dict[str, object]) -> Envelope:
    fields = {"area", "line_id", "label", "rate", "rate_unit", "minimum_cad",
              "rounding", "valid_from", "valid_until", "exceptions"}
    try:
        if inputs.keys() - fields - PROJECT_FIELDS:
            raise ValueError
        project = Project.parse(inputs)
        line = AreaLine.parse(inputs)
        area = parse_measurement(inputs["area"]).to(UNITS["m2"]).value
    except DimensionError as exc:
        return failure(operation, "dimension_mismatch", str(exc))
    except (ValueError, KeyError):
        return failure(operation, "invalid_inputs",
                       "Supply project dates, label (supplied or synthetic), area_rate line_id, "
                       "area with units, nonnegative rate with rate_unit CAD/m2, minimum_cad, "
                       "half_up_cent rounding, valid_from < valid_until and boolean exceptions.")

    sources, questions = _eligibility(project, line, inputs["exceptions"])
    amount = max(area * line.rate, line.minimum)
    result = {
        "as_of": project.as_of, "event_date": project.event,
        "label": inputs["label"], "generic_amount": _money(_rounded(amount)),
        "in_interval": line.covers(project.event), "schedule_eligible": not questions,
        "city_estimate": None, "questions": questions, "sources": sources,
        "exclusions": ["Mixed uses and exceptions", "Other lines, charges and taxes"],
    }
    return {
        "schema_version": 1, "operation": operation, "inputs": dict(inputs),
        "result": result, "units": {"generic_amount": "CAD"}, "warnings": [], "error": None,
        "assumptions": [
            "Generic arithmetic only. Take the greater of area × rate and the CAD minimum, "
            "then round half up to cents. No municipal invoice.",
        ],
        "provenance": {"source": operation, "version": "1"},
    }
