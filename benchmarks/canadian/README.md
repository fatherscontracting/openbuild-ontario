# Canadian Building Code MCP

**Blocked · 0/6 pairs** on 2026-12-29 UTC. No separate clearance for
index use. The two Ontario Building Code map identifiers cover 2024.
No 2012 counterpart or equivalent discovery operation across all six
tasks was established. [Follow-up #39](https://github.com/fatherscontracting/openbuild-ontario/issues/39)
requires permission and equivalent coverage before a reviewed amendment.
Any changed pin needs a new registration. [Chat](../obc_chat/README.md)
has an independent verdict.

## Source evidence

The unyanked [1.3.2 release](https://pypi.org/project/building-code-mcp/1.3.2/)
and 2,150,772-byte universal wheel matched the manifest SHA-256
`e85cb0aed459ed30085f436444b50185edb9aecb574f0208c0463fe202c14181`.
dist-info records MIT software, Python ≥3.10, mcp ≥0.1.0, rapidfuzz ≥3.0.0
and `building-code-mcp = building_code_mcp.mcp_server:main`.
The optional pdf and all extras include PyMuPDF. Neither is in scope.
The package describes coordinates and user-supplied PDFs. This statement
and the package licence do not establish separate map permission under
the project's rights gates. No PDF, supplied document, index search,
section retrieval, peer install or tool execution.

The wheel has 16 map files. The top-level code and version fields in
maps/OBC_Vol1.json and maps/OBC_Vol2.json identify OBC_Vol1 and OBC_Vol2,
both 2024. These identifiers would be equivalent to 163/24 for edition
identity at this pin. Bare OBC is ambiguous. No need to inspect section
content. In building_code_mcp/mcp_server.py the following limits apply.

| Tool and lines | Contract and gap |
| --- | --- |
| list_codes 312–349, 1285–1297 | Inventory with optional verbosity. Cannot accept an edition question. |
| get_applicable_code 1000–1050, 1452–1464 | City, province or territory. Ontario maps to OBC at 219. Extracting a location would discard the edition conflict. |
| search_code 459–611, 1307–1333 | Accepts unchanged keywords. Ranks sections using IDs, titles, keywords, synonyms and fuzzy matches. Unfiltered results can carry a code. Generic spelling suggestions cannot establish edition-specific clarification or unknown. |

## Run record

Clean adapter commit `0ee96265a6d5f1aebc13d00ef84351f6c37d212e`,
02:40 UTC, macOS 26.7.3 arm64, uv 0.14.0, CPython 3.15.3.
The [request plan](runs/2026-12-29-0ee9626/plan.jsonl) covers edition,
typo, conflict and unknown. All IDs in `peers.canadian.cases` are
blocked, including the two unopened reserved cases. No setup or case
budget consumed by subject runs. Top-three accuracy, status, payload
and retrieval quality are unmeasured. No gains or losses. The
[report](runs/2026-12-29-0ee9626/report.json) replayed with zero pairs.
A changed copy failed.

Start with [shared preparation and review rules](../discovery.md).
Provision the wheel for static inspection only.

```sh
WHEEL=building_code_mcp-1.3.2-py3-none-any.whl
curl -fsS https://pypi.org/pypi/building-code-mcp/1.3.2/json -o "$WORK/release.json"
curl -fsS "https://files.pythonhosted.org/packages/c0/52/fbb8176a1d528e270a3de985c34c575cdc31ed82f3f1f91949f6cbdc1952/$WHEEL" -o "$WORK/$WHEEL"
```

Verify release, yanked flag and bytes before inspecting the wheel.

```sh
export UV_OFFLINE=1
offline -m benchmarks.canadian --plan > "$WORK/plan.jsonl"
offline -m benchmarks.canadian --report --inputs "$WORK" > "$WORK/report.json"
REPORT=benchmarks/canadian/runs/2026-12-29-0ee9626/report.json
RECORDED_SHA256=640639766027557400efe9c22592ce2a718831b2c1e6c9a7a372403892720eb3
cmp "$WORK/plan.jsonl" "$(dirname "$REPORT")/plan.jsonl"
cmp "$WORK/report.json" "$REPORT"
offline -m benchmarks.ob2.score --report "$REPORT" --sha256 "$RECORDED_SHA256"
unzip -l "$WORK/$WHEEL"
unzip -p "$WORK/$WHEEL" '*/licenses/LICENSE' '*/METADATA' '*/entry_points.txt'
unzip -p "$WORK/$WHEEL" '*/mcp_server.py' | nl -ba | sed -n '312,349p;459,611p;1000,1050p;1285,1333p;1452,1464p'
offline - "$WORK/$WHEEL" <<'PY'
import re, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as archive:
    for name in ("OBC_Vol1", "OBC_Vol2"):
        with archive.open("maps/" + name + ".json") as source:
            header = source.read(512).split(b'"sections"')[0]
            print(re.findall(rb'"(code|version)"\s*:\s*"([\w. -]+)"', header))
PY
```

For any future authorized run verify stdio initialize and tools/list,
then check the proposed unfiltered `search_code` call with the original
query and limit 3 for equivalence before accepting any measurement.
Never preselect the expected code or treat a section match as proof of
project applicability.
