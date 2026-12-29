"""Reproduce a public diagnostic. No held maps, Chat execution, or paired scoring."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import platform
import socket
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic
from zipfile import ZipFile

from benchmarks.canadian import adapter as canadian
from benchmarks.obc_chat import adapter as chat
from benchmarks.ob2 import score
from benchmarks.score import canonical, generate, read_json, require
from .worker import package_digest


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "08209807b03d2326745f25d7cd5bf18f60758f36"
GROUPS = ("canadian", "obc_chat")
MODES = ("lookup", "ascending", "descending")
TARGETS = {
    "2012": ("https://www.ontario.ca/laws/regulation/120332",
             "https://www.ontario.ca/laws/regulation/120332/v25"),
    "2024": ("https://www.ontario.ca/laws/regulation/240163",
             "https://www.ontario.ca/document/2024-building-code-compendium"),
}


def fixture():
    """Transpose every provincial topic into one synthetic record per linked ID."""
    sources = read_json(ROOT / "data/sources/ontario.json")["sources"]
    topics = read_json(ROOT / "data/terms.json")["topics"]
    rows = []
    for key in sorted(sources):
        names = [name for name, topic in topics.items() if key in topic["sources"]]
        if names:
            terms = {word for name in names for term in topics[name]["terms"]
                     for word in (term, *term.split())}
            source = sources[key]
            title = " ".join([*names, source["scope"], source["edition"]])
            rows.append({"id": key, "title": title, "keywords": sorted(terms)})
    return rows


def prompts():
    peers = score.corpus()["peers"]
    for group in GROUPS:
        require(peers[group]["hold"], "registration changed")
        for line in generate(peers[group], "development"):
            case = json.loads(line)
            yield case["id"], case["inputs"]["query"]


def links(document):
    # Exact destinations in these pinned Markdown files. Inspect prose separately.
    return {year: [url for url in targets if f"]({url})" in document]
            for year, targets in TARGETS.items()}


def inspect_inputs(work, folder):
    peers = score.corpus()["peers"]
    chat.verify(work / "chat", peers["obc_chat"])
    canadian.verify(work, peers["canadian"])
    with ZipFile(work / canadian.WHEEL) as wheel:
        info = "building_code_mcp-1.3.2.dist-info/"
        description = wheel.read(info + "METADATA").decode().split("\r\n\r\n", 1)[1]
        (folder / "LICENSE").write_bytes(wheel.read(info + "licenses/LICENSE"))
        (folder / "mcp_server.py").write_bytes(wheel.read("building_code_mcp/mcp_server.py"))
    return {"openbuild": links((ROOT / "README.md").read_text()),
            "canadian": links(description),
            "obc_chat": links((work / "chat/README.md").read_text())}


def observe(mode, query, reply, records):
    value = json.loads(reply)
    if mode == "lookup":
        require(value["operation"] == "lookup" and value["error"] is None
                and value["inputs"] == {"query": query}, "lookup call failed")
        result = value["result"]
        require(result["status"] in {"matched", "unknown", "clarify"}
                and len(result["matches"]) <= 3, "unexpected lookup")
        return {"status": result["status"], "questions": result["questions"],
                "hits": [{k: hit[k] for k in ("source_id", "url", "status")}
                         for hit in result["matches"]]}
    by_id = {row["id"]: row for row in records}
    hits, total = value["results"], value["total"]
    require("error" not in value and type(total) is int and 0 <= total <= len(records)
            and len(hits) == min(3, total) and len({h["id"] for h in hits}) == len(hits),
            "incomplete search")
    for hit in hits:
        require(hit["code"] == "lab" and hit["id"] in by_id
                and hit["title"] == by_id[hit["id"]]["title"]
                and type(hit["score"]) in (int, float), "foreign hit")
    return {"total": total, "suggestion": bool(value.get("suggestion")),
            "hits": [{"source_id": h["id"], "score": h["score"]} for h in hits]}


def call(work, folder, mode, query, records, digest):
    if mode == "lookup":
        env, arg = "openbuild", digest
    else:
        env, arg = "engine", str(folder)
        rows = records if mode == "ascending" else records[::-1]
        (folder / "fixture/lab.json").write_text(canonical({"code": "lab", "sections": rows}))
    start = monotonic()
    reply = subprocess.run(
        [work / env / "bin/python", "-I", "-B", HERE / "worker.py", mode, arg],
        cwd=folder, env={}, input=query.encode(), capture_output=True, check=True, timeout=60,
    ).stdout
    seconds = monotonic() - start
    score.duration(seconds, 60)
    return {"seconds": seconds, "bytes": len(reply), "sha256": sha256(reply).hexdigest(),
            **observe(mode, query, reply, records)}


def run(work, output):
    try:
        with socket.socket() as probe:
            probe.connect(("127.0.0.1", 1))
    except PermissionError:
        pass
    else:
        raise ValueError("network denial required")

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()

    require(not git("status", "--porcelain"), "dirty checkout")
    git("diff", "--exit-code", BASE, "HEAD", "--", "README.md", "src", "data", "uv.lock")
    report = output.with_suffix(output.suffix + ".json")
    require(not report.exists(), "report already exists")
    records = fixture()
    digest = package_digest(ROOT / "src/openbuild_ontario")
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "fixture").mkdir()
        docs = inspect_inputs(work, folder)
        evidence = {"scope": "public-locator-diagnostic", "commit": git("rev-parse", "HEAD"),
                    "utc": datetime.now(timezone.utc).isoformat(), "python": platform.python_version(),
                    "package": digest, "documents": docs, "records": records, "events": []}
        # A failure leaves an incomplete journal. Never overwrite an earlier attempt.
        with output.open("x", encoding="utf-8") as stream:
            for key, query in prompts():
                for mode in MODES:
                    event = {"id": key, "query": query, "mode": mode,
                             **call(work, folder, mode, query, records, digest)}
                    evidence["events"].append(event)
                    stream.write(canonical(event) + "\n")
                    stream.flush()
        data = (canonical(evidence) + "\n").encode()
        with report.open("xb") as stream:
            stream.write(data)
        print(sha256(data).hexdigest())


def replay(path, digest):
    evidence = read_json(path, digest)
    require(evidence["scope"] == "public-locator-diagnostic" and len(evidence["records"]) == 10,
            "wrong diagnostic")
    events = evidence["events"]
    planned = [(key, query, mode) for key, query in prompts() for mode in MODES]
    require([(e["id"], e["query"], e["mode"]) for e in events] == planned, "changed calls")
    result = {"documents": evidence["documents"], "orders_changed": [], "ranks": {}}
    for event in events:
        score.duration(event["seconds"], 60)
        require(event["bytes"] > 0, "empty reply")
        row = result["ranks"].setdefault(event["id"], {})
        row[event["mode"]] = [h["source_id"] for h in event["hits"]]
        if event["mode"] == "lookup":
            row["lookup_status"] = event["status"]
        if event["mode"] == "descending" and row["ascending"] != row["descending"]:
            result["orders_changed"].append(event["id"])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    execute = sub.add_parser("run")
    execute.add_argument("work", type=Path)
    execute.add_argument("journal", type=Path)
    check = sub.add_parser("replay")
    check.add_argument("report", type=Path)
    check.add_argument("--sha256", required=True)
    args = parser.parse_args()
    if args.action == "run":
        run(args.work.resolve(), args.journal)
    else:
        print(canonical(replay(args.report, args.sha256)))


if __name__ == "__main__":
    main()
