"""Build the offline calculator directory and its sibling ZIP from named assets."""

import argparse
from html import escape
import json
from pathlib import Path
from string import Template
from zipfile import ZIP_DEFLATED, ZipFile

from openbuild_ontario.units import UNITS

WEB = Path(__file__).resolve().parents[1] / "web"
AREA = ("area", "Total area", "100 ft²")
OPENINGS = ("openings", "Openings (optional, comma-separated)", "20 ft²")
WASTE = ("waste_percent", "Waste (%)", "10")
PACK = ("pack_area", "Area per pack", "20 ft²")
SURFACE = "Subtract the sum of the openings from the total area."
FINISH = "Use your own product coverage. Subtract openings once. Layout, cuts and prices are excluded."
PURCHASE = [
    ("purchase_step", "Purchase step (optional)", "0.1 m³"),
    ("bag_yield", "Bag yield (optional)", ""),
]
TOOLS = {
    "slab": {
        "title": "Concrete slab",
        "fields": [
            ("length", "Length", "20 ft"), ("width", "Width", "12 ft"),
            ("thickness", "Thickness", "4 in"), WASTE,
            *PURCHASE,
        ],
        "guide": "Include units such as ft, in or m. For purchases, enter one volume "
                 "(m³, ft³ or L) for either a step or a bag.",
        "formula": "Net volume = length × width × thickness in metres.",
        "example": "20 ft × 12 ft × 4 in gives 80 ft³ net. With 10% waste, gross is "
                   "2.491882500096 m³. Buy 25 increments of 0.1 m³ for 2.5 m³.",
        "assumptions": "Uniform rectangular slab. Volume only. No strength, reinforcement, "
                       "sizing or order minimum.",
    },
    "drywall": {
        "title": "Drywall",
        "fields": [AREA, ("sheet_area", "Area per sheet", "32 ft²"), OPENINGS, WASTE],
        "formula": SURFACE + " Use the area of one sheet as the unit size.",
        "example": "100 ft² less 20 ft² gives 80 ft² net. With 10% waste, 88 ft² "
                   "requires three 32 ft² sheets covering 96 ft².",
        "assumptions": FINISH,
    },
    "paint": {
        "title": "Paint",
        "fields": [AREA, ("coats", "Coats", "2"), OPENINGS,
                   ("coverage_per_litre", "Coverage per litre", "100 ft²"),
                   ("can_size", "Can size (optional)", "1 L"), WASTE],
        "guide": "Include area units (ft² or m²) for surfaces and coverage per coat. "
                 "Use L or another volume unit for cans. Enter up to 100 openings.",
        "formula": SURFACE + " Multiply net area by coats and divide by coverage per litre.",
        "example": "100 ft² less 20 ft², painted twice at 100 ft² per litre, needs 1.6 L. "
                   "With 10% waste, 1.76 L requires two 1 L cans.",
        "assumptions": "Same coverage for each coat. Use your product’s coverage. "
                       "No primer or extra coats included.",
    },
    **{
        name: {
            "title": name.title(),
            "fields": [AREA, PACK, OPENINGS, WASTE],
            "formula": SURFACE + " Use the area covered by one pack as the unit size.",
            "example": f"100 ft² less 20 ft² gives 80 ft² of {name}. With 10% waste, "
                       "88 ft² requires five 20 ft² packs covering 100 ft².",
            "assumptions": FINISH,
        }
        for name in ("flooring", "tile")
    },
    "trim": {
        "title": "Trim",
        "fields": [("length", "Net length", "12 ft"),
                   ("piece_length", "Piece length (optional)", "48 in"),
                   ("waste_percent", "Waste (%)", "5")],
        "guide": "Include length units such as ft, in or m. Enter stock length for a piece count.",
        "formula": "Use the measured run as the net length.",
        "example": "12 ft plus 5% waste gives 12.6 ft. Buy four 48 in pieces for 16 ft.",
        "assumptions": "One stock length. No cut layout or joint allowance.",
    },
    "cylinder": {
        "title": "Concrete cylinder",
        "fields": [("radius", "Radius", ""), ("diameter", "Diameter", "200 cm"),
                   ("height", "Height", "1 m"), WASTE, *PURCHASE],
        "guide": "Enter either radius or diameter and a height, with units. For purchases, "
                 "use one volume (m³, ft³ or L) for either a step or a bag.",
        "formula": "Halve the diameter for radius. Net volume = π × radius² × height in metres.",
        "example": "A 200 cm diameter and 1 m height give about 3.142 m³. With 10% waste, "
                   "buy 35 increments of 0.1 m³ for 3.5 m³.",
        "assumptions": "Solid cylinder. π to 36 decimal places. Volume only. No sizing or strength.",
    },
    "board_feet": {
        "title": "Board feet",
        "fields": [("thickness", "Actual thickness", "1 1/2 in"),
                   ("width", "Actual width", "5 1/2 in"), ("length", "Length", "8 ft")],
        "guide": "Use measured dimensions with units. Fractions such as 1 1/2 in are welcome.",
        "formula": "Convert all lengths to inches. Multiply thickness × width × length and "
                   "divide by 144 cubic inches per board foot.",
        "example": "1½ in × 5½ in × 96 in gives 792 in³, or 5.5 board feet.",
        "assumptions": "One rectangular board. No nominal size conversion or waste.",
    },
    "roof_area": {
        "title": "Pitched roof area",
        "fields": [("projection", "Horizontal projection", "100 ft²"),
                   ("overhang", "Overhang area (optional)", "20 ft²"),
                   ("rise", "Rise", "3 in"), ("run", "Run", "4 in")],
        "guide": "Enter areas (ft² or m²) and lengths (in, ft or m). Rise and extra horizontal "
                 "overhang area may be zero. Run must be positive.",
        "formula": "Add overhang area to projection. Multiply this horizontal area by "
                   "√(1 + (rise ÷ run)²).",
        "example": "100 ft² plus 20 ft² of overhang gives 120 ft². A 3 in rise over 4 in "
                   "of run gives a factor of 1.25 and 150 ft² of roof.",
        "assumptions": "Uniform slope. Include the overhang only once. No roofing waste or design.",
    },
    "markup_margin": {
        "title": "Markup and margin",
        "heading": "Pricing inputs",
        "fields": [("currency", "Currency code", "CAD"), ("cost", "Cost", "15000.00"),
                   ("markup_percent", "Markup (%)", "25"), ("margin_percent", "Margin (%)", "")],
        "guide": "Enter three uppercase letters, a positive cost and one rate. Clear the other "
                 "rate. Use up to 16 whole digits, two decimals for cost and six for rates.",
        "formula": "Price = cost × (1 + markup ÷ 100) or cost ÷ (1 − margin ÷ 100). "
                   "Profit = price rounded half up to cents minus cost.",
        "example": "On CAD 15,000.00, 25% markup or 20% margin gives CAD 18,750.00 "
                   "selling price and CAD 3,750.00 profit.",
        "assumptions": "Rates use unrounded price and round half up to six places. "
                       "Use nonnegative rates with margin below 100% even after rounding. "
                       "No taxes or currency conversion.",
    },
    "room_schedule": {
        "title": "Commercial worksheet",
        "heading": "Zones",
        "fields": [("id", "Zone ID", "A"), ("use", "Reported use", "office"),
                   ("area", "Area", "10 m²"), ("fixed_seats", "Fixed seats", "1"),
                   ("plumbing_fixtures", "Plumbing fixtures", "0"),
                   ("finish_id", "Finish ID", "oak"), ("pack_area", "Area per pack", "9 m²"),
                   ("waste_percent", "Waste (%)", "")],
        "guide": "Enter 1–20 zones with unique IDs, uses and areas (m2 or ft2). "
                 "Use short labels without personal data. Blank counts mean unknown. "
                 "Seats must be positive whole numbers. Fixtures can be zero. "
                 "For a finish, supply both ID and pack area. Blank waste means 0%.",
        "formula": "Convert areas to m² and sum them. Total each count only when all zones "
                   "report it. For shared orders, combine areas with identical finish ID, "
                   "pack area and waste rate. Add waste, divide by pack area and round up "
                   "once per group. Separate orders round up per zone instead.",
        "example": "10 m² and 15 m² total 25 m². One seat plus three gives four. Zero fixtures "
                   "and one blank leave the total unknown. With no waste and 9 m² oak packs, "
                   "order two per zone separately or three together (27 m²).",
        "assumptions": "One finish per whole zone. Use 1–32 printable characters per label "
                       "without outer spaces. Case matters. Counts and waste are capped at 10²⁰. "
                       "Inventory only. Have each use reviewed. No occupant load or approval.",
    },
}


def render(operation, tool):
    fields = "".join(
        f'<label class="{key}">{escape(label)}'
        f'<input name="{key}" value="{escape(value)}" aria-describedby="guide"></label>'
        for key, label, value in tool["fields"]
    )
    controls = f'<div class="fields">{fields}</div>'
    formula, assumptions = tool["formula"], tool["assumptions"]
    source = ""
    if operation == "room_schedule":
        controls = (
            '<template><fieldset><legend></legend>' + controls +
            '<button type="button">Remove zone</button></fieldset></template>'
            '<div id="zones"></div><button type="button" id="add">+ Add zone</button>'
        )
        source = ' · <a href="schedule.js">Worksheet code</a>'
    elif any(key == "waste_percent" for key, *_ in tool["fields"]):
        formula += (" Add net × waste ÷ 100 to get gross. For purchases, divide gross "
                    "by the unit size, round up once and multiply by the size.")
        assumptions += " Blank waste means 0%."
    guide = tool.get("guide", "Include area units such as ft² or m². Use ft2 or m2 on a "
                     "keyboard. Enter up to 100 openings.")
    return Template((WEB / "calculator.html").read_text(encoding="utf-8")).substitute(
        operation=operation, heading=tool.get("heading", "Measurements"), controls=controls,
        guide=guide, formula=formula, example=tool["example"], assumptions=assumptions,
        source=source,
    )


def pages():
    template = Template((WEB / "page.html").read_text(encoding="utf-8"))
    cards = []
    for operation, tool in TOOLS.items():
        scripts = ["units", "estimate"]
        if operation == "room_schedule":
            scripts.append("schedule")
        scripts.append("form")
        navigation = []
        for name, item in TOOLS.items():
            active = ' aria-current="page"' if name == operation else ""
            navigation.append(f'<a href="{name}.html"{active}>{item["title"]}</a>')
        yield operation + ".html", template.substitute(
            title=tool["title"], content=render(operation, tool),
            navigation="".join(navigation),
            scripts="".join(f'<script defer src="{name}.js"></script>' for name in scripts),
        )
        cards.append(f'<a href="{operation}.html"><img src="{operation}.svg" alt="">'
                     f'{tool["title"]} →</a>')
    yield "index.html", template.substitute(
        title="Calculators and worksheet", content='<div class="cards">' + "".join(cards) + "</div>",
        navigation="", scripts="",
    )


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    units = {key: [unit.dimension, str(unit.factor.numerator), str(unit.factor.denominator)]
             for key, unit in UNITS.items()}
    files = dict(pages())
    files["units.js"] = f"const units = {json.dumps(units, indent=2)};\n"
    for asset in ("estimate.js", "schedule.js", "form.js", "style.css", *(f"{op}.svg" for op in TOOLS)):
        files[asset] = (WEB / asset).read_text(encoding="utf-8")
    with ZipFile(out.parent / (out.name + ".zip"), "w", ZIP_DEFLATED) as bundle:
        for name, source in files.items():
            content = source.encode("utf-8")
            (out / name).write_bytes(content)
            bundle.writestr(name, content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    build(parser.parse_args().out.resolve())
