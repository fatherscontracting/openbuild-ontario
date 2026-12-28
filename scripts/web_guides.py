"""Original questions and public locators only. Never publish regulated answers."""

from dataclasses import dataclass
from html import escape

from openbuild_ontario import references, routing, run

EVENT = "2026-12-31"


@dataclass(frozen=True)
class Guide:
    title: str
    example: str
    questions: tuple[str, ...]
    sources: tuple[str, ...] = ()
    city: str = ""
    use: str = ""
    scope: tuple[str, ...] = ()


GUIDES = {
    "ontario": Guide(
        "How do I check Ontario building sources?",
        "A house was designed a year before the proposed start. Bring a timeline and "
        "compare the amendment and compendium records with the authority.",
        ("When were the drawings completed, the application filed and the permit issued?",
         "When will work start? Which transition dates should the authority check?",
         "Which adoption instrument and amendments cover those dates? Can Ontario reconcile "
         "the editions before anyone relies on a provision?"),
        ("building-adoption", "building-transition", "building-amendment",
         "building-updates", "compendium"),
    ),
    "esa": Guide(
        "What should I ask ESA about electrical notification?",
        "A bathroom renovation includes moving a receptacle. Write down the proposed wiring "
        "change and work date for the Electrical Safety Authority (ESA), separately from "
        "the city inquiry.",
        ("Who will do the work? Who should ask ESA about notification and when?",
         "Which dates, inspections and records should ESA confirm?",
         "Which electrical edition applies? Is plan review a separate question for this scope?"),
        ("esa-notification", "electrical-adoption", "oesc", "esa-order"),
    ),
    "basement": Guide(
        "How do I prepare a Toronto basement inquiry?",
        "A Toronto homeowner wants to turn basement storage into a family room. Mark the "
        "existing walls and proposed partitions on separate sketches. Flag the floor drain.",
        ("How should Toronto classify the proposed use? Which drawings show the changes?",
         "Will the work affect the drain, stairs or exits? Who should assess those changes?"),
        city="Toronto", use="house", scope=("alteration", "drainage"),
    ),
    "plumbing": Guide(
        "What should I ask about Toronto bathroom plumbing?",
        "In a Toronto house, a basin moves to the opposite wall and an outlet moves with it. "
        "Show the old and new water and drain connections to Toronto. List wiring changes "
        "separately for ESA.",
        ("Which drawings and plumbing inspection stages should the city confirm?",),
        city="Toronto", use="house", scope=("bathroom", "electrical"),
    ),
    "commercial": Guide(
        "How do I describe a Toronto commercial alteration?",
        "A tenant proposes turning a shop into an office. List the old and proposed uses "
        "room by room. Mark partition changes and unknown fixture counts on the plan.",
        ("Which use review and drawings should Toronto confirm before the layout is settled?",
         "Who should review access, exits and occupant loads?"),
        city="Toronto", use="commercial", scope=("alteration", "change_use"),
    ),
    "fixture": Guide(
        "What changes when a fixture moves in Mississauga?",
        "In a Mississauga house, a laundry sink moves across the room. Sketch the old and "
        "new locations and trace the proposed drain change for Mississauga.",
        ("How does the city distinguish moving the sink from replacing it in place?",
         "Which project category, drawings and inspection contacts should I use?"),
        city="Mississauga", use="house", scope=("move_fixture", "drainage"),
    ),
}


def locators(today):
    # Use lookup precedence so an earlier gap cannot mask an expired review or event.
    links = {}
    for place, inventory in {"Ontario": references._RIGHTS, **routing._CITY}.items():
        try:
            report = references._report(place, inventory, today, EVENT, for_lookup=True)
        except references.SNAPSHOT_ERRORS:
            continue
        for key, item in report["sources"].items():
            # An unknown start can mask a known exclusive end in the status report.
            if (not item["accessible"] or item["jurisdiction"] != place
                    or (item["effective_until"] and EVENT >= item["effective_until"])
                    or item["status"] in ("stale", "future") or "refusal" in item):
                continue
            links[key] = (
                f'<li><a href="{escape(item["url"])}">{escape(item["scope"])}</a>'
                f' · {escape(item["authority"])}'
                f'<small>{key} ({item["status"]}) · Snapshot {escape(report["version"])}<br>'
                f'Checked <time>{item["checked_on"]}</time>'
                f' · Expires <time>{item["check_until"]}</time></small></li>'
            )
    return links


def research_pages(template, today):
    links = locators(today)
    for name, guide in GUIDES.items():
        questions = list(guide.questions)
        keys = guide.sources
        if guide.city:
            route = run("route_project", {
                "as_of": today, "event_date": EVENT, "municipality": guide.city,
                "building_use": guide.use, "scope": list(guide.scope),
            })["result"]
            if not route:
                continue
            keys = route["sources"]
            questions.extend(route["questions"])
        if not keys or any(key not in links for key in keys):
            continue
        yield name, template.substitute(
            today=today, event=EVENT, example=guide.example,
            questions="".join(f"<li>{escape(q)}</li>" for q in questions),
            sources="".join(links[key] for key in keys),
        )
