"""Build and drive the portable archive through its visible browser interface."""

from contextlib import asynccontextmanager
import json
from pathlib import Path
import subprocess
import sys
from urllib.parse import unquote, urljoin, urlsplit
from zipfile import ZipFile

from playwright.async_api import async_playwright
import pytest

from openbuild_ontario import run


ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/fatherscontracting/openbuild-ontario/blob/"
BASE = REPO + "c8d93e71c4dc81ac5f8f2862d97dbe3a29da9ea5/"
CREDIT = "https://fatherscontracting.com"
PROJECT_LINKS = {CREDIT, REPO + "main/README.md"} | {
    BASE + path for path in (
        "web/estimate.js", "web/schedule.js", "pyproject.toml",
        "src/openbuild_ontario/routing.py", "src/openbuild_ontario/references.py",
        "README.md#try-it-locally", "README.md#portable-agent-skills",
        "skills/compare-bids/SKILL.md", "docs/mcp.md",
    )
}


def check_target(directory, current, href, allowed=PROJECT_LINKS):
    if href in allowed:
        return
    assert href and not urlsplit(href).scheme and not href.startswith("/")
    url = urlsplit(urljoin(current, href))
    target = Path(unquote(url.path))
    assert url.scheme == "file" and not url.netloc and not url.query
    assert target.is_relative_to(directory) and target.is_file()
    if url.fragment:
        assert f'id="{unquote(url.fragment)}"' in target.read_text(encoding="utf-8")


def extract_bundle(tmp_path):
    out = tmp_path / "build"
    out.mkdir()
    (out / "unrelated.txt").write_text("Do not bundle")
    subprocess.run([sys.executable, ROOT / "scripts/build_web.py", "--out", out],
                   cwd=tmp_path, check=True)
    return unpack(out, tmp_path / "Extracted tools")


def unpack(out, dest):
    assert not dest.resolve().is_relative_to(ROOT)
    with ZipFile(out.parent / (out.name + ".zip")) as archive:
        assert "unrelated.txt" not in archive.namelist()
        archive.extractall(dest)
        for name in archive.namelist():
            assert (dest / name).read_bytes() == (out / name).read_bytes()
    return dest


@asynccontextmanager
async def offline_page(directory, width, scripts=True):
    external, errors = [], []
    async with async_playwright() as driver:
        browser = await driver.chromium.launch()
        print(f"Chromium {browser.version}, {width}px, JS={scripts}, {directory}")
        context = await browser.new_context(
            offline=True, java_script_enabled=scripts, service_workers="block",
            viewport={"width": width, "height": 850},
        )
        prefix = directory.as_uri() + "/"
        context.on("request", lambda req: external.append(req.url)
                   if not req.url.startswith(prefix) else None)
        context.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)
        page = await context.new_page()
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.on("websocket", lambda socket: external.append(socket.url))
        page.set_default_timeout(4000)
        try:
            yield page
        finally:
            await context.close()
            await browser.close()
        assert external == []
        assert errors == []


def cases_for(operations, *groups):
    for group in groups:
        path = ROOT / "tests" / "fixtures" / f"{group}.json"
        for case in json.loads(path.read_text(encoding="utf-8")):
            if case["operation"] in operations:
                yield case


async def replay(page, case):
    api = run(case["operation"], case["inputs"])
    assert api["units"] == case["units"]
    controls = {}
    for label in await page.locator("form label").all():
        field = page.get_by_label(await label.inner_text(), exact=True)
        controls[await field.get_attribute("name")] = field
    assert case["inputs"].keys() <= controls.keys()
    for name, field in controls.items():
        raw = case["inputs"].get(name, "")
        await field.fill(",".join(raw) if isinstance(raw, list) else str(raw))
    await page.get_by_role("button", name="Calculate").press("Enter")

    alert = page.get_by_role("alert", include_hidden=True)
    cells = page.locator("#estimate dd")
    if "error" in case:
        assert api["result"] is None
        assert await alert.get_attribute("data-code") == case["error"] == api["error"]["code"]
        assert await alert.is_visible() and await alert.inner_text()
        assert await page.locator("input[aria-invalid=true]:focus").count() == 1
        assert await cells.count() == 0
        return

    assert api["error"] is None and not await alert.inner_text()
    assert await page.locator("#estimate:focus").count() == 1
    await check_table(page.locator("#estimate dl"), case["expected"], api["result"],
                      case["units"], case["tolerance"])


async def check_table(table, expected, result, units, tolerance):
    assert await table.locator("dd").count() == len(expected)
    assert expected.keys() == result.keys()
    for name, target in expected.items():
        cell = table.locator(f'dd[data-result="{name}"]')
        assert await cell.is_visible()
        text = await cell.inner_text()
        unit = units.get(name, "")
        value = result[name]
        if unit and unit != "1":
            text, symbol = text.split()
            assert symbol == unit.replace("2", "²").replace("3", "³")
        if target is None:
            assert value is None and text == "Unknown"
        elif isinstance(target, str) or (unit == "1" and name != "slope_multiplier"):
            assert text == str(target) == str(value)
        else:
            actual = json.loads(text)
            assert actual == pytest.approx(target, abs=tolerance, rel=0)
            assert actual == pytest.approx(value, abs=tolerance, rel=0)


async def keyboard_edit(page):
    fields = await page.get_by_role("textbox").all()
    await fields[0].focus()
    for field in fields:
        assert await field.evaluate("input => input === document.activeElement && input.labels.length")
        await page.keyboard.press("Tab")
    assert await page.locator("button[type=submit]:focus").count() == 1
    await page.keyboard.press("Enter")
    assert await page.locator("#estimate:focus dd").count() > 0
    assert await page.locator("#estimate .result-note").is_visible()
    await fields[0].focus()
    await page.keyboard.press("End")
    await page.keyboard.type("!")
    assert await page.locator("dd").count() == 0
    await page.keyboard.press("Enter")
    assert await page.locator('input[aria-invalid=true]:focus').count() == 1
    assert await page.get_by_role("alert").get_attribute("data-code") == "invalid_inputs"
    assert await page.locator("dd").count() == 0
    await page.get_by_role("button", name="Load example").press("Enter")
    assert await page.locator("dd").count() > 0


async def navigation(directory, width, tools):
    async with offline_page(directory, width, scripts=False) as page:
        await page.goto((directory / "index.html").as_uri())
        assert await page.evaluate("document.body.scrollWidth <= innerWidth")
        for name in tools:
            await page.locator(f'a[href="{name}.html"]').press("Enter")
            assert page.url == (directory / f"{name}.html").as_uri()
            assert not await page.locator("form").is_visible()
            assert await page.locator("nav [aria-current]").get_attribute("href") == name + ".html"
            for title in ("Formula", "Worked example", "Assumptions"):
                heading = page.get_by_role("heading", name=title)
                assert await heading.is_visible()
                assert await heading.locator("+ p").inner_text()
            assert await page.get_by_role("link", name="Calculation code").is_visible()
            for anchor in await page.get_by_role("link").all():
                check_target(directory, page.url, await anchor.get_attribute("href"))
            assert await page.evaluate("document.body.scrollWidth <= innerWidth")
            other = tools[(tools.index(name) + 1) % len(tools)]
            await page.locator(f'nav a[href="{other}.html"]').press("Enter")
            assert page.url == (directory / f"{other}.html").as_uri()
            await page.get_by_role("link", name="OpenBuild Ontario").press("Enter")
            assert page.url == (directory / "index.html").as_uri()
