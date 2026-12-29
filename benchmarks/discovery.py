"""Admission and request planning only. Neither held peer may run under ob-2."""

import argparse
import json
from pathlib import Path
import subprocess

from benchmarks.ob2 import score
from benchmarks.score import canonical, fields, generate, require


# Edition identities at registration, independent of snapshot review or applicability.
AUTHORITIES = {
    "163/24": "163/24",
    "332/12": "332/12",
    "https://www.ontario.ca/laws/regulation/240163": "163/24",
    "https://www.ontario.ca/laws/regulation/120332": "332/12",
    "https://www.ontario.ca/laws/regulation/120332/v25": "332/12",
    "building-adoption": "163/24",
    "building-history": "332/12",
}


def diagnostics(response, citations, questions, *, status, cause=None, aliases=AUTHORITIES):
    """Describe ordered, visible metadata. Never choose a winning hit or infer status."""
    require(isinstance(response, str) and response.strip(), "missing reply")
    require(isinstance(citations, list) and isinstance(questions, list)
            and all(isinstance(s, str) and s.strip() for s in citations + questions),
            "invalid lookup metadata")
    if status in ("clarify", "unknown"):
        require(cause in ("edition", "other"), "missing observed cause")
    else:
        require(status in ("current", "historical") and citations and cause is None,
                "missing citation or unsupported status")
    return {
        "status": status,
        "cause": cause,
        "utf8_bytes": len(response.encode("utf-8")),
        "questions": questions,
        "hits": [
            {"rank": rank, "id": identifier, "top_three": rank <= 3,
             "regulation": aliases.get(identifier)}
            for rank, identifier in enumerate(citations, 1)
        ],
    }


def plan(peer, request):
    """Export only proposed development requests. No expected answers or execution."""
    for line in generate(peer, "development"):
        case = json.loads(line)
        inputs = case["inputs"]
        fields(inputs, {"query"}, "lookup input")
        yield {"id": case["id"], "candidate": {"operation": "lookup", "inputs": inputs},
               "baseline": request(inputs["query"])}


def report(adapter, peer, folder):
    require(peer["hold"], "this adapter only records held comparisons")
    try:
        if folder is None:
            raise ValueError("missing inputs")
        adapter.verify(folder, peer)
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError):
        reason, retry = adapter.MISSING
    else:
        # The finding is specific to the reviewed bytes. A new pin requires review.
        reason, retry = adapter.BLOCKED
    return {"revision": "ob-2", "peer": adapter.PEER, "mode": "blocked",
            "reason": reason, "retry": retry}


def main(adapter):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--report", action="store_true", help="emit a blocked ob-2 report")
    mode.add_argument("--plan", action="store_true", help="print development requests only")
    parser.add_argument("--inputs", type=Path, help=adapter.INPUTS)
    args = parser.parse_args()
    manifest = score.corpus()
    peer = manifest["peers"][adapter.PEER]
    if args.plan:
        for row in plan(peer, adapter.request):
            print(canonical(row))
        return
    result = report(adapter, peer, args.inputs)
    score.replay(manifest, result)
    print(canonical(result))
