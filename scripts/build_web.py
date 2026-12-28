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
TOOLS = {
    "slab": {
        "title": "Concrete slab",
        "fields": [
            ("length", "Length", "20 ft"), ("width", "Width", "12 ft"),
            ("thickness", "Thickness", "4 in"), WASTE,
            ("purchase_step", "Purchase step (optional)", "0.1 m³"),
            ("bag_yield", "Bag yield (optional)", ""),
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
}


def render(operation, tool):
    def field(key, label, value):
        return (
            f'<label class="{key}">{escape(label)}'
            f'<input name="{key}" value="{escape(value)}" aria-describedby="guide"></label>'
        )

    fields = "".join(field(*args) for args in tool["fields"])
    guide = tool.get("guide", "Include area units such as ft² or m². Use ft2 or m2 on a "
                     "keyboard. Enter up to 100 openings.")
    return Template((WEB / "calculator.html").read_text(encoding="utf-8")).substitute(
        operation=operation, fields=fields, guide=guide, formula=tool["formula"],
        example=tool["example"], assumptions=tool["assumptions"],
    )


def pages():
    template = Template((WEB / "page.html").read_text(encoding="utf-8"))
    scripts = "".join(f'<script defer src="{name}.js"></script>'
                      for name in ("units", "estimate", "form"))
    cards = []
    for operation, tool in TOOLS.items():
        navigation = []
        for name, item in TOOLS.items():
            active = ' aria-current="page"' if name == operation else ""
            navigation.append(f'<a href="{name}.html"{active}>{item["title"]}</a>')
        yield operation + ".html", template.substitute(
            title=tool["title"], content=render(operation, tool),
            navigation="".join(navigation), scripts=scripts,
        )
        cards.append(f'<a href="{operation}.html"><img src="{operation}.svg" alt="">'
                     f'{tool["title"]} →</a>')
    yield "index.html", template.substitute(
        title="Material calculators", content='<div class="cards">' + "".join(cards) + "</div>",
        navigation="", scripts="",
    )


def build(out):
    out.mkdir(parents=True, exist_ok=True)
    units = {key: [unit.dimension, str(unit.factor.numerator), str(unit.factor.denominator)]
             for key, unit in UNITS.items()}
    files = dict(pages())
    files["units.js"] = f"const units = {json.dumps(units, indent=2)};\n"
    for asset in ("estimate.js", "form.js", "style.css", *(f"{op}.svg" for op in TOOLS)):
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
