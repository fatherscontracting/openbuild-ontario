"""Development intake only. Never expose peer output beyond supplied quantities."""

from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess
import sys
import sysconfig

from benchmarks.score import canonical, require


FILES = ("LICENSE", "README.md", "occupant_load.py", "web/index.html")
USES = {"offices": "office", "storage": "storage", "fixed-seats": "seating"}
SQFT = Decimal("0.3048") ** 2


def verify(folder, peer):
    def git(*args):
        return subprocess.check_output(
            ["git", "--no-lazy-fetch", "--no-replace-objects", *args], cwd=folder,
            env={}, stderr=subprocess.DEVNULL, text=True, timeout=10,
        ).splitlines()

    head, tree, *blobs = git("rev-parse", "HEAD", "HEAD^{tree}", *("HEAD:" + f for f in FILES))
    require(head == peer["version"] and "git-tree:" + tree == peer["digest"], "wrong pin")
    require(len(blobs) == len(FILES) and blobs == git("hash-object", "--no-filters", "--", *FILES),
            "modified sources")


def requests(zones):
    """Map the supplied fields only. IDs are positional labels, never measurements."""
    rooms, rows = [], []
    for key, value in zones.items():
        name, _, unit = key.partition("_")
        room = {"id": chr(65 + len(rooms))}
        if key == "seats":
            name, unit = "fixed-seats", "count"
            room["fixed_seats"] = value
        else:
            require(name in ("offices", "storage") and unit in ("m2", "ft2"), "unknown zone")
            room["area"] = f"{value} {unit}"
            if unit == "ft2":
                unit = "sqft"
        rooms.append(dict(room, use=USES[name]))
        rows.append((name, str(value), unit))
    return rooms, rows


def peer_args(rows):
    # One global CLI flag. Normalize only for the unscored mixed-area diagnostic.
    units = {unit for _, _, unit in rows} - {"count"}
    args = ["--sqft"] if units == {"sqft"} else []
    for name, value, unit in rows:
        if unit == "sqft" and "m2" in units:
            value = format(Decimal(value) * SQFT, "f")
        args.append(f"{name}={value}")
    return args


def echoes(text, rows):
    """Keep each visible input echo in order. Ignore computed quantities entirely."""
    matches = re.findall(r"^(.+?)\s+(-?\d+(?:\.\d+)?) (fixed seats|sq m)\b", text, re.M)
    require(len(matches) == len(rows), "missing zone echo")
    values = []
    for (label, value, unit), (name, _, kind) in zip(matches, rows, strict=True):
        require(name.replace("-", " ") in label.lower()
                and unit == ("fixed seats" if kind == "count" else "sq m"), "wrong zone echo")
        values.append(value)
    return {"utf8_bytes": len(text.encode()), "echoes": values}


def cli(folder, request, peer):
    if peer:
        args = peer_args(request)
        command = [sys.executable, "-I", "-B", folder / "occupant_load.py", *args]
    else:
        args = ["room_schedule"]
        for zone in request:
            args.extend(["--zone", canonical(zone)])
        args.append("--json")
        command = [Path(sysconfig.get_path("scripts")) / "openbuild", *args]
    result = subprocess.run(command, cwd=folder, env={}, capture_output=True, timeout=60)
    require(not result.stderr and result.stdout, "missing or unexpected CLI reply")
    text = result.stdout.decode()
    if peer:
        require(result.returncode == 0, "peer CLI failed")
        return dict(echoes(text, request), args=args)
    reply = json.loads(text)
    require(reply["operation"] == "room_schedule" and
            result.returncode == int(reply["error"] is not None), "unexpected CLI status")
    if reply["error"]:
        require(reply["result"] is None, "partial schedule")
        values = {"error": reply["error"]}
    else:
        require(reply["inputs"] == {"zones": request}, "changed CLI inputs")
        values = {"zones": reply["result"]["zones"]}
    return dict(values, args=args, exit=result.returncode, utf8_bytes=len(result.stdout))


def worksheet(page, rooms):
    if len(rooms) == 1:
        page.get_by_role("button", name="Remove zone 2").press("Enter")
    groups = page.locator("#zones fieldset").all()
    for row, room in zip(groups, rooms, strict=True):
        remaining = room.copy()
        for field in row.locator("input").all():
            value = str(remaining.pop(field.get_attribute("name"), ""))
            field.fill(value)
            require(field.input_value() == value, "changed worksheet input")
        require(not remaining, "unmapped control")
    page.get_by_role("button", name="Calculate").press("Enter")
    alert = page.locator("#error")
    results = page.locator("#results")
    if alert.is_visible() and alert.inner_text():
        require(not results.locator("> *").count(), "partial schedule")
        field = page.locator("input[aria-invalid=true]:focus").get_attribute("name")
        message = alert.inner_text()
        return {"field": field, "error": {"code": alert.get_attribute("data-code"),
                "message": message}, "utf8_bytes": len(message.encode())}
    zones = []
    for table in results.locator("dl").all()[1:]:
        zones.append({key: table.locator(f'[data-result="{key}"]').inner_text()
                      for key in ("id", "use", "area")})
    return {"zones": zones, "utf8_bytes": len(results.inner_text().encode())}


def browser(folder, request, peer):
    from playwright.sync_api import sync_playwright

    path = folder / ("web/index.html" if peer else "room_schedule.html")
    errors = []
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        context = browser.new_context(offline=True, service_workers="block")
        page = context.new_page()
        page.set_default_timeout(4000)
        page.on("pageerror", errors.append)
        page.on("request", lambda req: errors.append(req.url)
                if not req.url.startswith(path.parent.as_uri() + "/") else None)
        page.goto(path.as_uri())
        if peer:
            for index, values in enumerate(request):
                if index:
                    page.get_by_role("button", name="Add a zone").click()
                row = page.locator("#rows > div").nth(index)
                for selector, value in zip((".u", ".v", ".t"), values, strict=True):
                    field = row.locator(selector)
                    if selector == ".v":
                        field.fill(value)
                    else:
                        field.select_option(value)
                    require(field.input_value() == value, "changed peer input")
            page.get_by_role("button", name="Calculate occupant load").click()
            result = echoes(page.locator("#out").inner_text(), request)
        else:
            result = worksheet(page, request)
        result["chromium"] = browser.version
        browser.close()
        require(not errors, "browser error or external request")
        return result
