"""Synthetic inputs only, including all publisher responses."""

from datetime import date, datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import parse_qsl, urlsplit

import pytest

from openbuild_ontario import operations, permits, run
from openbuild_ontario.results import encode


HERE = Path(__file__).parent
CASES = json.loads((HERE / "fixtures/permits.json").read_text())
SCHEMA = json.loads((HERE.parent / "data/permits.schema.json").read_text())
TODAY = date(2024, 2, 1)


@pytest.mark.parametrize("case", CASES)
def test_contract(case, installed_cli, io_guard, tmp_path):
    op, inputs = case["operation"], case["inputs"]
    assert op in operations() and op not in operations(mcp_only=True)
    api = run(op, inputs)
    assert api == run(op, inputs)
    assert api["units"] == case["units"]
    args = (op, "--inputs", json.dumps(inputs))
    for _ in range(2):
        command = installed_cli(*args, "--json", guard=io_guard)
        assert command.returncode == int("error" in case)
        assert command.stdout == encode(api) + "\n" and command.stderr == ""
        assert "private" not in command.stdout
    display = installed_cli(*args, guard=io_guard)
    if "error" in case:
        assert api["error"]["code"] == case["error"]
        assert api["inputs"] == api["provenance"] == {} and api["result"] is None
        assert display.returncode == 1 and display.stdout == ""
        assert display.stderr.startswith(case["error"] + ":") and "private" not in display.stderr
    else:
        assert api["result"] == case["expected"]
        assert api["provenance"] == {"source": "synthetic", "version": "1"}
        assert display.returncode == 0 and display.stderr == ""
        assert "source: synthetic" in display.stdout and "example-" not in display.stdout
        assert "counts.completed: withheld" in display.stdout
        assert "median_days.issued: 5.5" in display.stdout
        assert "included: withheld" in display.stdout and "excluded: withheld" in display.stdout
    assert not list(tmp_path.iterdir())


def test_result_schema():
    jsonschema = pytest.importorskip("jsonschema")
    validator = jsonschema.Draft202012Validator(SCHEMA)
    validator.check_schema(SCHEMA)
    result = run("permit_report", {})["result"]
    validator.validate(result)
    assert not validator.is_valid(dict(result, rows=[]))
    assert not validator.is_valid(dict(result, counts=dict(result["counts"], completed=9)))


def test_ordinary_commands_offline(installed_cli, io_guard):
    for code, status in [('open("private-canary")', 91),
                         ('import sys; sys.audit("socket.connect")', 90)]:
        assert subprocess.run([sys.executable, "-c", code],
                              env={**os.environ, **io_guard}, timeout=5).returncode == status
    for args in [("convert", "2 m", "--to", "cm"), ("lookup", "permit"), ("permit_report",)]:
        assert installed_cli(*args, guard=io_guard).returncode == 0
    for args in [("permit_import", "--private-canary"), ("permit_report", "private-canary", "x"),
                 ("permit_import", "--inputs", "{private-canary")]:
        cmd = installed_cli(*args, "--json", guard=io_guard)
        assert cmd.returncode == 1 and "private" not in cmd.stdout + cmd.stderr
        assert json.loads(cmd.stdout)["error"]


@pytest.mark.parametrize("query", ["permit_import", "permit_report"])
def test_lookup_query_preserves_argument_errors(query, installed_cli, io_guard):
    cmd = installed_cli("lookup", query, "--municipality", "Toronto", "--municipality",
                        "Toronto", "--json", guard=io_guard)
    assert cmd.returncode == 1 and cmd.stderr == ""
    assert json.loads(cmd.stdout)["error"] == {
        "code": "invalid_arguments", "message": "Supply each option only once.",
    }


def row(number, **changes):
    return {"PERMIT_NUM": f"private-{number}", "REVISION_NUM": "00", "STATUS": "Issued",
            "APPLICATION_DATE": "2024-01-01", "ISSUED_DATE": "2024-01-02",
            "COMPLETED_DATE": None, **changes}


def test_overlap_revisions_status_and_dates():
    records = [
        row(1), row(1), row(1, REVISION_NUM="01", ISSUED_DATE="2024-01-01"),
        row(2, STATUS="Application Received", ISSUED_DATE=None),
        row(3, STATUS="Completed", COMPLETED_DATE="2024-01-31"),
        row(4), row(4, STATUS="Completed", COMPLETED_DATE="2024-01-31"), row(4),
        row(5, APPLICATION_DATE=None), row(6, ISSUED_DATE=""), row(7, STATUS="Completed"),
        row(8, REVISION_NUM=None), row(9, PERMIT_NUM=" "),
        row(10, ISSUED_DATE="2023-12-31"), row(11, ISSUED_DATE="2024-01-32"),
        row(12, STATUS="Completed", COMPLETED_DATE="2024-01-01"),
        row(13, ISSUED_DATE="20240102"), row(14, APPLICATION_DATE="1999-09-30"),
        row(15, ISSUED_DATE="2025-01-02"), row(16, STATUS="Closed"),
        row(17, STATUS="Application Received"), row(18, COMPLETED_DATE="2024-01-31"),
        row(19, REVISION_NUM="1"),
    ]
    counts, _, spans = permits._classify(records, TODAY)
    assert counts == {"unissued": 1, "issued": 2, "completed": 1, "conflicting": 1,
                      "missing": 5, "invalid_dates": 6, "uncertain": 4}
    assert spans == {"issued": [1, 0], "completed": [1]}
    assert permits._classify(reversed(records), TODAY)[0] == counts


def report(rows):
    return permits._report(*permits._classify(rows, TODAY))


def test_suppression_and_differencing():
    rows = list(permits._synthetic())
    baseline = report(rows)
    assert baseline == CASES[0]["expected"]
    assert permits._classify(rows, TODAY)[0]["completed"] == 9
    # Even removing the entire withheld cohort changes no released value.
    assert baseline == report(r for r in rows if r["STATUS"] != "Completed")
    for inputs in [{"feed": "active"}, {"status": "Issued"}, {"offset": 1}, {"exclude": 1}]:
        assert run("permit_report", inputs)["result"] is None
        assert run("permit_import", inputs)["result"] is None
    revisions = [row(1, REVISION_NUM=f"{i:02}") for i in range(10)]
    assert report(revisions)["counts"]["issued"] is None
    assert report(revisions)["median_days"]["issued"] is None


def test_margins_and_secondary_suppression():
    records = []
    for i in range(10):
        records.extend([
            row(i), row(i+10, STATUS="Application Received", ISSUED_DATE=None),
            row(i+20, STATUS="Completed", COMPLETED_DATE="2024-01-03"),
            row(i+30, STATUS="Other"), row(i+40, ISSUED_DATE="bad"),
            row(i+50), row(i+50, ISSUED_DATE="2024-01-05"), row(i+60, APPLICATION_DATE=None),
        ])
    full = report(records)
    assert (full["included"], full["excluded"]) == (30, 40)
    assert set(full["counts"].values()) == {10}
    partial = report(records[:-1])
    assert partial["included"] is partial["excluded"] is None
    assert partial["counts"]["missing"] is None
    assert list(partial["counts"].values()).count(None) == 2


@pytest.fixture
def publisher(monkeypatch):
    """Two synthetic CKAN packages with a reviewed, immutable projected snapshot."""
    fields = [{"id": name, "type": kind} for name, kind in [
        ("_id", "int"), ("PERMIT_NUM", "text"), ("REVISION_NUM", "text"),
        ("STATUS", "text"), ("APPLICATION_DATE", "date"), ("ISSUED_DATE", "date"),
        ("COMPLETED_DATE", "date"),
    ]]
    resources = {"active": "11111111-1111-4111-8111-111111111111",
                 "cleared": "22222222-2222-4222-8222-222222222222"}
    rows = {"active": [row(i, ISSUED_DATE=f"2024-01-{i+2:02}") for i in range(10)],
            "cleared": [row(0)] + [row(i+10, STATUS="Completed", COMPLETED_DATE="2024-01-10")
                                   for i in range(9)]}
    packages, metadata = {}, {}
    digest = sha256()
    for kind, resource in resources.items():
        name = f"building-permits-{kind}-permits"
        label = name if kind == "active" else "Cleared Building Permits since 2017"
        packages[kind] = {
            "id": kind, "name": name, "state": "active", "private": False, "is_retired": False,
            "license_id": "open-government-licence-toronto",
            "resources": [
                {"id": "archive", "name": "Cleared Permits 2000 to 2016", "datastore_active": False},
                {"id": resource, "name": label, "package_id": kind, "state": "active",
                 "datastore_active": True, "url": "https://private.invalid"},
            ],
        }
        metadata[kind] = {"resource_id": resource, "fields": fields, "records": [],
                          "total": len(rows[kind]), "total_was_estimated": False}
        for index, record in enumerate(rows[kind], 1):
            record["_id"] = index
            digest.update(json.dumps([kind, record], sort_keys=True).encode() + b"\n")
    packages["active"]["attribution"] = "Specific synthetic credit"
    pair = {k: [packages[k], metadata[k]] for k in resources}
    review = permits._Review(
        datetime.now(timezone.utc).date(),
        sha256(json.dumps(pair, sort_keys=True).encode()).hexdigest(),
        digest.hexdigest(), "Specific synthetic credit", "",
    )
    monkeypatch.setattr(permits, "_REVIEW", review)
    monkeypatch.setattr(permits, "_PAGE", 4)
    requests = []

    def get(action, **params):
        if action == "package_show":
            return next(p for p in packages.values() if p["name"] == params["id"])
        assert action == "datastore_search"
        kind = next(k for k, v in resources.items() if v == params["resource_id"])
        assert params["fields"] == ",".join(f["id"] for f in fields)
        assert params["sort"] == "_id asc"
        offset, limit = params["offset"], params["limit"]
        requests.append((kind, offset, limit))
        return dict(metadata[kind], records=rows[kind][offset:offset+limit])

    monkeypatch.setattr(permits, "_get", get)
    return requests, packages, metadata, rows


def test_import(publisher, capsys, caplog):
    from openbuild_ontario.cli import _print_result

    requests, _, _, _ = publisher
    api = run("permit_import", {})
    assert requests == [("active", 0, 0), ("cleared", 0, 0)] + [
        (kind, offset, 4) for kind in ("active", "cleared") for offset in (0, 4, 8)]
    assert api["result"]["counts"]["issued"] == 10
    assert api["result"]["median_days"] == {"issued": 5.5, "completed": None}
    assert api["result"]["counts"]["completed"] is api["result"]["included"] is None
    _print_result(api)
    out, err = capsys.readouterr()
    assert not err and not caplog.records
    for rendered in (json.dumps(api, ensure_ascii=False), out):
        assert "private" not in rendered and "PERMIT_NUM" not in rendered
        assert "Specific synthetic credit" in rendered
        assert "Contains information licensed under the Open Government Licence – Toronto." in rendered
        assert "https://open.toronto.ca/open-data-licence/" in rendered
        assert api["provenance"]["accessed"] in rendered
        for kind in ("active", "cleared"):
            assert api["provenance"][kind] in rendered


@pytest.mark.parametrize("change", ["hold", "schema", "credit", "licence", "ambiguous",
                                    "different_snapshot", "extra_column", "repeat", "short"])
def test_import_fails_closed(change, publisher, monkeypatch):
    requests, packages, metadata, rows = publisher
    if change == "hold":
        monkeypatch.setattr(permits, "_REVIEW", None)
    elif change == "schema":
        metadata["active"]["fields"][4]["type"] = "text"
    elif change == "credit":
        packages["active"]["attribution"] = "new private instruction"
    elif change == "licence":
        packages["cleared"]["license_id"] = "other"
    elif change == "ambiguous":
        packages["cleared"]["resources"].append(packages["cleared"]["resources"][-1])
    elif change == "different_snapshot":
        rows["cleared"][-1]["STATUS"] = "Issued"
    elif change == "extra_column":
        rows["active"][5]["ADDRESS"] = "private"
    elif change == "repeat":
        rows["active"][4]["_id"] = 4
    else:
        rows["active"].pop()
    api = run("permit_import", {})
    assert api["error"]["code"] == "import_unavailable"
    assert "private" not in encode(api) and api["result"] is None and not api["provenance"]
    if change in ("hold", "schema", "credit", "licence", "ambiguous"):
        assert all(limit == 0 for _, _, limit in requests)


def test_reject_redirect(monkeypatch):
    requests = []

    class Connection:
        status = 302
        headers = {"Location": "https://private.invalid"}

        def __init__(self, host, timeout):
            assert host == "ckan0.cf.opendata.inter.prod-toronto.ca" and timeout > 0

        def request(self, method, path):
            url = urlsplit(path)
            assert method == "GET" and url.path == "/api/3/action/package_show"
            requests.append(dict(parse_qsl(url.query)))

        def getresponse(self):
            return self

        def close(self):
            pass

    monkeypatch.setattr(permits, "HTTPSConnection", Connection)
    result = run("permit_import", {})
    assert result["error"]["code"] == "import_unavailable"
    assert requests == [{"id": "building-permits-active-permits"}]
    assert "private" not in encode(result)
