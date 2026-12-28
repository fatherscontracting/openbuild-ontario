"""Build and drive the portable archive through its visible browser interface."""

from contextlib import asynccontextmanager
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from playwright.async_api import async_playwright
import pytest

from openbuild_ontario import run


ROOT = Path(__file__).resolve().parents[1]


def extract_bundle(tmp_path):
    out = tmp_path / "build"
    out.mkdir()
    (out / "unrelated.txt").write_text("Do not bundle")
    subprocess.run([sys.executable, ROOT / "scripts/build_web.py", "--out", out],
                   cwd=tmp_path, check=True)
    dest = tmp_path / "Extracted tools"
    assert not dest.resolve().is_relative_to(ROOT)
    with ZipFile(out.with_suffix(".zip")) as archive:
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
        await field.fill(", ".join(raw) if isinstance(raw, list) else str(raw))
    await page.get_by_role("button", name="Calculate").press("Enter")

    alert = page.get_by_role("alert", include_hidden=True)
    cells = page.locator("#estimate dd")
    if "error" in case:
        assert api["result"] is None
        assert await alert.get_attribute("data-code") == case["error"] == api["error"]["code"]
        assert await alert.is_visible() and await alert.inner_text()
        assert await cells.count() == 0
        return

    assert api["error"] is None and not await alert.inner_text()
    assert await page.locator("#estimate:focus").count() == 1
    assert await cells.count() == len(case["expected"])
    for name, expected in case["expected"].items():
        cell = page.locator(f'dd[data-result="{name}"]')
        assert await cell.is_visible()
        text = await cell.inner_text()
        unit = case["units"][name]
        value = api["result"][name]
        if unit == "1":
            assert text == str(expected) == str(value)
        else:
            number, symbol = text.split()
            assert symbol == unit.replace("2", "²").replace("3", "³")
            actual = json.loads(number)
            tolerance = case["tolerance"]
            assert actual == pytest.approx(expected, abs=tolerance, rel=0)
            assert actual == pytest.approx(value, abs=tolerance, rel=0)
