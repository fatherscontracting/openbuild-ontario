"""Construction round two. Keep all task shapes available before unlocking evaluation."""

from benchmarks.construction import adapter as original
from benchmarks.ob2.score import SIDES
from benchmarks.score import canonical, fields, require


UNITS = {"m": ("FT", "M"), "ft2": ("LF", "SF"), "ft3": ("FT", "CF")}
# Public controls supplement the five original development tasks. Never score them.
CONTROLS = [
    {"task": "convert", "ft": 53, "to": "ft3"},
    {"task": "markup", "cad": 45, "pct": 8},
    {"task": "margin", "cad": 45, "pct": 8},
    {"task": "margin", "cad": 45, "pct": 0},
    {"task": "bids", "excluded": "paint", "base_cad": 710, "complete_cad": 900, "plug_cad": 0},
]


def shape(x):
    """Validate the registration only. Never repair or filter a subject response."""
    def integer(key, low=1, high=100000):
        require(type(x[key]) is int and low <= x[key] <= high, "outside registered range")

    task = x.get("task")
    if task == "convert":
        fields(x, {"task", "ft", "to"}, "conversion")
        integer("ft")
        require(x["to"] in UNITS, "unmapped target")
        return task, x["to"]
    if task in ("markup", "margin"):
        fields(x, {"task", "cad", "pct"}, "price")
        integer("cad")
        integer("pct", 0, 99)
        return task, "rate" if x["pct"] else "zero"
    require(task == "bids", "unmapped operation")
    fields(x, {"task", "excluded", "plug_cad", "base_cad", "complete_cad"}, "bid")
    require(x["excluded"] == "paint", "unmapped scope")
    integer("base_cad")
    integer("complete_cad")
    if x["plug_cad"] is not None:
        integer("plug_cad", 0)
        return task, "plug" if x["plug_cad"] else "zero plug"
    return task, "gap"


def messages(side, x):
    require(side in SIDES, "unknown side")
    task, variant = shape(x)
    if side == "candidate" or task != "convert":
        return original.messages(side, x)
    source, target = UNITS[variant]
    # Share the protocol handshake, with the complete external unit vocabulary.
    requests = original.messages("candidate", x)
    requests[-1]["params"] = {"name": "convert_units", "arguments": {
        "value": x["ft"], "from_unit": source, "to_unit": target}}
    return requests


def observe(side, x, reply):
    if x["task"] != "convert":
        return original.observe(side, x, reply)
    if side == "candidate" or reply["isError"] is not False:
        if side == "baseline" and x["to"] == "ft3":
            content, = reply["content"]
            text = content["text"]
            # A named unavailable pair identifies the rejected labels only.
            require(reply["isError"] is True and "structuredContent" not in reply
                    and content["type"] == "text" and isinstance(text, str)
                    and text.startswith("no conversion from FT to CF. Units available: "),
                    "unattributed tool error")
            return "reject", "other", {"from_unit": "FT", "to_unit": "CF", "cause": "unavailable pair"}
        status, details, facts = original.observe(side, x, reply)
        if status == "ok":
            require(type(facts["value"]) in (float, int), "missing conversion result")
        return status, details, facts

    content, = reply["content"]
    data = reply["structuredContent"]
    require(content["type"] == "text" and canonical(original.decode(content["text"])) == canonical(data)
            and (data["from_unit"], data["to_unit"]) == UNITS[x["to"]],
            "unmapped tool response")
    require(type(data["result"]) in (float, int), "missing conversion result")
    facts = {k: data[k] for k in ("value", "from_unit", "to_unit", "result")}
    if "factor" in data:
        facts["factor"] = data["factor"]
    return "ok", {"m": data["result"]} if x["to"] == "m" else "accepted", facts
