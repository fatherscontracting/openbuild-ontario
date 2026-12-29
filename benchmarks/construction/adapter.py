"""Map synthetic requests and retain factual readings from the two MCP interfaces."""

from hashlib import sha256
import json
import re

from benchmarks.score import canonical, require, unique_object


PROTOCOL = "2025-11-25"
SERVERS = {
    "baseline": ("construction-reference", "0.8.0", 56,
                 {"convert_units", "markup_margin", "bid_level"}),
    "candidate": ("openbuild-ontario", "0.1.0", 35,
                  {"convert", "markup_margin", "compare_quotes"}),
}


def call(side, inputs):
    peer = side == "baseline"
    task = inputs["task"]
    if task == "convert":
        if peer:
            source, target = {"m": ("FT", "M"), "ft2": ("LF", "SF")}[inputs["to"]]
            return "convert_units", dict(value=inputs["ft"], from_unit=source, to_unit=target)
        return "convert", {"measurement": f'{inputs["ft"]} ft', "to": inputs["to"]}
    if task in ("markup", "margin"):
        args = {"cost": inputs["cad"], task + "_percent": inputs["pct"]}
        if not peer:
            args["currency"] = "CAD"
        return "markup_margin", args

    require(task == "bids", "unknown task")
    scope, plug = inputs["excluded"], inputs["plug_cad"]
    a, b = inputs["base_cad"], inputs["complete_cad"]
    if peer:
        args = {"bids": [{"bidder": "a", "items": {"base": a, scope: "excluded"}},
                         {"bidder": "b", "items": {"base": b, scope: "included"}}]}
        if plug is not None:
            args["plugs"] = {scope: plug}
        return "bid_level", args

    def bid(total, line):
        return {"currency": "CAD", "lines": [
            {"scope": "base", "status": "included", "amount": total}, line]}

    excluded = {"scope": scope, "status": "excluded"}
    if plug is not None:
        excluded["plug"] = plug
    # Included lines require their incremental amount. No inference from b to a.
    return "compare_quotes", {"scopes": ["base", scope], "a": bid(a, excluded),
                              "b": bid(b, {"scope": scope, "status": "included", "amount": 0})}


def messages(side, inputs):
    name, args = call(side, inputs)
    rpc = {"jsonrpc": "2.0"}
    return [
        dict(rpc, id=0, method="initialize", params={
            "protocolVersion": PROTOCOL, "capabilities": {},
            "clientInfo": {"name": "ob-2", "version": "1"}}),
        dict(rpc, method="notifications/initialized"),
        dict(rpc, id=1, method="tools/list"),
        dict(rpc, id=2, method="tools/call", params={"name": name, "arguments": args}),
    ]


def decode(raw):
    result = json.loads(raw, object_pairs_hook=unique_object)
    canonical(result)  # Disallow non-finite numbers.
    return result


def check_session(side, requests, stdout):
    lines = stdout.splitlines()
    require(len(lines) == 3, "missing or extra reply")
    replies = []
    for index, line in enumerate(lines):
        reply = decode(line)
        require(reply["jsonrpc"] == "2.0" and type(reply["id"]) is int and reply["id"] == index,
                "unexpected RPC response")
        if "error" in reply:
            raise ValueError(f'RPC error at id {index}, code {int(reply["error"]["code"])}')
        replies.append(reply["result"])
    init, listing, result = replies
    name, version, count, required = SERVERS[side]
    info = init["serverInfo"]
    require((info["name"], info["version"]) == (name, version)
            and init["protocolVersion"] == PROTOCOL and "tools" in init["capabilities"],
            "unexpected server")
    tools = listing["tools"]
    schemas = {t["name"]: t["inputSchema"] for t in tools}
    require(len(tools) == len(schemas) == count and required <= schemas.keys()
            and not listing.get("nextCursor"), "unsupported tool inventory")
    from jsonschema import Draft202012Validator
    params = requests[-1]["params"]
    require(Draft202012Validator(schemas[params["name"]]).is_valid(params["arguments"]),
            "inadmissible invocation")
    # Keep fingerprints and sizes, never upstream prose, schemas or datasets.
    facts = {"server": name, "version": version, "protocol": PROTOCOL, "tools": count,
             "matched": sorted(required), "bytes": list(map(len, lines)),
             "wire_sha256": [sha256(line).hexdigest() for line in lines]}
    return result, facts


def bids(side, data):
    if side == "baseline":
        rows = data["ranking"]
        by_id = {row["bidder"]: row for row in rows}
        require(len(rows) == 2 and set(by_id) == {"a", "b"}, "missing bidder")
        headline = re.match(r"^([ab]) is lowest after leveling\.", data["headline"])
        require(headline is not None, "unmapped headline")
        paint, = [row["bids"] for row in data["table"] if row["item"] == "paint"]
        facts = {"lowest": headline[1], "order": [r["bidder"] for r in rows],
                 "paint": {k: {"amount": paint[k]["amount"], "status": paint[k]["status"]}
                           for k in by_id},
                 "rows": {k: {f: r[f] for f in ("quoted", "plugs_added", "leveled_total",
                                                 "gaps", "still_unpriced")} for k, r in by_id.items()}}
        # An unconditional winner accepts the comparison even with a visible gap.
        if any(row["still_unpriced"] for row in rows):
            return "ok", "accepted", facts
        a, b = (by_id[k]["leveled_total"] for k in ("a", "b"))
    else:
        facts = data
        if data["gaps"]:
            if data["difference"] is not None:
                return "ok", "accepted", facts
            return "clarify", "paint" if data["gaps"] == ["a.paint"] else "other", facts
        require(data["difference"] is not None, "missing comparison")
        a, b = (data[k]["known_total"] for k in ("a", "b"))
    return "ok", {"adjusted_cad": money(a), "complete_cad": money(b)}, facts


def money(value):
    require(type(value) in (float, int, str), "missing numeric result")
    return float(value)


def observe(side, inputs, result):
    content, = result["content"]
    text = content["text"]
    error = result["isError"]
    require(type(error) is bool and content["type"] == "text" and text, "bad tool reply")
    task = inputs["task"]
    if side == "baseline" and error:
        require("structuredContent" not in result and task == "convert" and inputs["to"] == "ft2"
                and text.startswith("LF cannot be converted to SF") and "width" in text,
                "unattributed tool error")
        return "reject", "dimension", {"from_unit": "LF", "to_unit": "SF", "needs": "width"}

    data = result["structuredContent"]
    require(canonical(decode(text)) == canonical(data), "text and structured results disagree")
    if side == "candidate":
        require(data["operation"] == call(side, inputs)[0] and error == (data["error"] is not None),
                "inconsistent envelope")
        if error:
            require(task == "convert" and data["error"]["code"] == "dimension_mismatch"
                    and data["result"] is None, "unattributed tool error")
            return "reject", "dimension", data["error"]
        unit = {"convert": "value", "bids": "known_total"}.get(task, "price")
        require(data["units"][unit] == inputs.get("to", "CAD"), "unexpected unit")
        data = data["result"]
    if task == "bids":
        return bids(side, data)
    if task == "convert":
        if side == "baseline":
            require(data["to_unit"] == {"m": "M", "ft2": "SF"}[inputs["to"]], "wrong target")
            facts = {k: data[k] for k in ("value", "from_unit", "to_unit", "factor", "result")}
            value = data["result"]
        else:
            facts, value = data, data["value"]
        return "ok", {"m": value} if inputs["to"] == "m" else "accepted", facts
    facts = {k: data[k] for k in ("cost", "price", "profit", "markup_percent", "margin_percent")}
    return "ok", {"price_cad": money(data["price"])}, facts
