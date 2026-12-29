"""Static admission for the Canadian index, without importing the wheel."""

from hashlib import file_digest

from benchmarks import discovery
from benchmarks.score import read_json, require


PEER = "canadian"
INPUTS = "directory with PyPI release.json and the 1.3.2 universal wheel"
WHEEL = "building_code_mcp-1.3.2-py3-none-any.whl"
MISSING = (
    "Missing or unverified Canadian release metadata or wheel.",
    "Repeat --report --inputs DIR with release.json and the unyanked registered wheel.",
)
BLOCKED = (
    "Index use is not cleared. The 1.3.2 Ontario maps identify 2024 only. Section search "
    "does not establish equivalent edition discovery for all six cases.",
    "Verify separate index permission and both edition identifiers on a query-preserving "
    "interface. Require a reviewed amendment before execution. Register any new pin separately.",
)
ALIASES = {**discovery.AUTHORITIES, "OBC_Vol1": "163/24", "OBC_Vol2": "163/24"}


def verify(folder, peer):
    release = read_json(folder / "release.json")
    info = release["info"]
    require(info["name"] == "building-code-mcp" and info["version"] == peer["version"]
            and info["requires_python"] == ">=3.10", "unexpected release")
    entry, = [item for item in release["urls"] if item["filename"] == WHEEL]
    require(entry["yanked"] is False and entry["packagetype"] == "bdist_wheel"
            and "sha256:" + entry["digests"]["sha256"] == peer["digest"], "unverified release")
    with (folder / WHEEL).open("rb") as wheel:
        digest = file_digest(wheel, "sha256").hexdigest()
    require("sha256:" + digest == peer["digest"], "unverified wheel")


def request(query):
    # The only query-shaped input, for inspection. No code filter or PDF.
    return {"name": "search_code", "arguments": {"query": query, "limit": 3}}
