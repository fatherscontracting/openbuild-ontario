"""Inspect both static exports, including withdrawal from an existing directory."""

import argparse
import asyncio
from datetime import date
import json
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from openbuild_ontario import references
from web_runner import BASE, CREDIT, PROJECT_LINKS, ROOT, check_target, offline_page, unpack


CHECKED = date(2026, 12, 28)
EXPIRED = date(2026, 12, 29)
ORIGIN = "https://example.org"
PUBLIC = {"index", "install", "slab", "cylinder", "paint", "drywall", "trim", "tile",
          "flooring", "board_feet", "roof_area", "markup_margin", "room_schedule"}
QUESTIONS = {"ontario", "esa", "basement", "plumbing", "commercial", "fixture"}
COMMANDS = ["uv tool install openbuild-ontario", "uv tool install 'openbuild-ontario[mcp]'"]


@pytest.fixture
def builder(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    import build_web
    return build_web


def fixtures(name):
    return json.loads((ROOT / "tests/fixtures" / f"{name}.json").read_text(encoding="utf-8"))


def check_discovery(directory, origin, guides):
    assert {p.stem for p in directory.glob("*.html")} == PUBLIC | guides
    sitemap = directory / "sitemap.xml"
    assert sitemap.exists() == bool(origin)
    if origin:
        entries = ElementTree.parse(sitemap).findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")
        assert sorted(e.text for e in entries) == sorted(f"{origin}/{p}.html" for p in PUBLIC)
    for name in PUBLIC | guides:
        html = (directory / f"{name}.html").read_text(encoding="utf-8")
        assert ('<meta name="robots" content="noindex">' in html) == (name in guides)
        if origin and name in PUBLIC:
            assert f'<link rel="canonical" href="{origin}/{name}.html">' in html
            assert html.count('rel="canonical"') == 1
        else:
            assert 'rel="canonical"' not in html
            assert ORIGIN not in html


async def check_install(page):
    choices = page.locator(".choices code")
    assert await choices.all_inner_texts() == COMMANDS
    for code, command in zip(await choices.all(), COMMANDS):
        assert await code.is_visible()
        assert await code.evaluate("el => el.getBoundingClientRect().bottom <= innerHeight")
        await code.select_text()
        assert await page.evaluate("getSelection().toString()") == command
    text = await page.locator("main").inner_text()
    for phrase in ("Post-release only", "Publication is unverified", "choose one command",
                   "Command line only", "no third-party runtime dependencies",
                   "Command line and local AI tools", "CLI and optional MCP dependencies",
                   "Keep the quotes", "Installation alone starts no server",
                   "stdio command", "openbuild-mcp", "uv sync --locked --extra mcp",
                   "import openbuild_ontario", ".agents/skills/compare-bids/"):
        assert phrase in text
    checkout = page.get_by_role("link", name="working checkout instructions")
    assert await checkout.is_visible()
    assert await checkout.get_attribute("href") == BASE + "README.md#try-it-locally"
    config = json.loads(await page.locator("#mcp ~ pre code").inner_text())
    server = config["mcpServers"]["openbuild"]
    assert server["command"].endswith("/.venv/bin/openbuild-mcp") and server["args"] == []


async def crawl(directory, width):
    authorities = {item["url"] for place in ("ontario", "toronto", "mississauga")
                   for item in references._read(f"sources/{place}.json")["sources"].values()}
    async with offline_page(directory, width, scripts=False) as page:
        index = (directory / "index.html").as_uri()
        await page.goto(index)
        paths = await page.locator("main a").evaluate_all("links => links.map(a => a.href)")
        assert {(directory / f"{p}.html").as_uri() for p in PUBLIC - {"index"} | QUESTIONS} <= set(paths)
        for name in sorted(PUBLIC | QUESTIONS):
            await page.goto((directory / f"{name}.html").as_uri())
            assert await page.evaluate("document.body.scrollWidth <= innerWidth")
            assert (await page.locator("h1").inner_text()).endswith("?")
            assert (await page.title()).startswith(await page.locator("h1").inner_text())
            assert await page.locator(f'a[href="{CREDIT}"]').is_visible()
            footer = await page.locator("footer").inner_text()
            assert "A free resource by Fathers Contracting" in footer
            assert "Use at your own risk" in await page.locator("main .caution").inner_text()
            assert "including claims based on negligence" in footer
            assert "cannot legally be excluded" in footer
            assert "OpenBuild Ontario contributors" in footer and "2026-12-28" in footer
            assert await page.locator(f'footer a[href^="{BASE}"]').count() == 1
            for href in await page.locator("a").evaluate_all("links => links.map(a => a.getAttribute('href'))"):
                check_target(directory, page.url, href, PROJECT_LINKS | authorities)
            if name == "install":
                await check_install(page)
            await page.get_by_role("link", name="Liability limits").click()
            assert page.url.endswith("#limits")
            assert await page.locator("#limits-title").evaluate(
                "el => el.getBoundingClientRect().bottom <= innerHeight")
            if name in QUESTIONS:
                text = await page.locator("main").inner_text()
                assert "No signed review" in text and "2026-12-31" in text
                assert "Snapshot 2026-12-28.2" in text and "Checked 2026-12-28" in text
                assert "Expires 2026-12-29" in text and "verified" not in text
                await page.get_by_role("link", name="Verify currency with the publishers").click()
                assert page.url.endswith("#sources")
                assert await page.locator("#sources a").count() >= 2


@pytest.mark.parametrize("origin", [None, ORIGIN])
@pytest.mark.parametrize("width", [390, 1280])
def test_extracted_pages(tmp_path, builder, origin, width):
    out = tmp_path / "Site files"
    builder.build(out, origin, today=CHECKED)
    directory = unpack(out, tmp_path / "Extracted reference pages")
    check_discovery(directory, origin, QUESTIONS)
    asyncio.run(crawl(directory, width))


def test_examples_match_shared_cases(tmp_path, builder):
    builder.build(tmp_path / "site", today=CHECKED)

    def body(name):
        return (tmp_path / "site" / f"{name}.html").read_text(encoding="utf-8")

    for name, case in zip(("plumbing", "commercial", "fixture"), fixtures("routing")[:3], strict=True):
        html = body(name)
        assert case["inputs"]["municipality"] in html
        assert all(q in html for q in case["expected"]["questions"])
        for key, item in case["expected"]["sources"].items():
            assert key in html and item["url"] in html and item["status"] in html
    assert "toronto.ca" not in body("fixture") and "mississauga.ca" not in body("plumbing")
    for match in fixtures("lookup")[1]["expected"]["matches"]:
        assert match["url"] in body("fixture")
    order = fixtures("references")[0]["expected"]["sources"]["esa-order"]
    assert order["url"] in body("esa") and order["status"] in body("esa")
    assert "conflicting" in body("ontario") and "floor drain" in body("basement")


@pytest.mark.parametrize("damage", ["expired", "invalid", "rights", "partial", "event_end"])
def test_withdrawal(tmp_path, builder, monkeypatch, damage):
    out = tmp_path / "Rebuild here"
    builder.build(out, ORIGIN, today=CHECKED)
    check_discovery(out, ORIGIN, QUESTIONS)
    assert "toronto.ca" in (out / "plumbing.html").read_text()
    (out / "unrelated.txt").write_text("keep")
    data = {name: references._read(name) for name in (
        "rights.json", "sources/ontario.json", "sources/toronto.json", "sources/mississauga.json",
    )}
    monkeypatch.setattr(references, "_read", data.__getitem__)
    remaining = set()
    if damage == "invalid":
        data["sources/ontario.json"]["sources"]["building-adoption"]["url"] = "https://invalid.test/"
    elif damage == "rights":
        data["rights.json"]["sources"]["toronto-guidance"]["uses"]["link"] = "hold"
        remaining = {"fixture", "esa", "ontario"}
    elif damage == "partial":
        data["sources/toronto.json"]["sources"]["toronto-house"].update(
            checked_on="2026-12-27", check_until="2026-12-28")
        remaining = QUESTIONS - {"basement", "plumbing"}
    elif damage == "event_end":
        data["sources/toronto.json"]["sources"]["toronto-house"].update(
            effective_from=None, effective_until="2026-12-31")
        remaining = QUESTIONS - {"basement", "plumbing"}
    today = EXPIRED if damage == "expired" else CHECKED
    builder.build(out, ORIGIN, today=today)
    for directory in (out, unpack(out, tmp_path / "Second copy")):
        check_discovery(directory, ORIGIN, remaining)
        index = (directory / "index.html").read_text(encoding="utf-8")
        assert all(f'href="{name}.html"' in index for name in remaining)
        content = "".join(f.read_text(encoding="utf-8") for f in directory.glob("*.html"))
        for name in QUESTIONS - remaining:
            assert f"{name}.html" not in content
        assert "toronto-house" not in content and "invalid.test" not in content
        assert "opposite wall" not in content and "floor drain" not in content
        if not remaining:
            assert "2026-12-28.2" not in content and "toronto.ca" not in content
            assert "index.html#research" not in content and "esasafe.com" not in content
        assert COMMANDS[1] in content and "80 ft³ net" in content
    builder.build(out, today=today)
    check_discovery(out, None, remaining)
    with ZipFile(out.with_suffix(".zip")) as archive:
        assert "sitemap.xml" not in archive.namelist()
    assert (out / "unrelated.txt").read_text() == "keep"


def test_origin(builder):
    assert builder.deployment_origin(ORIGIN + "/") == ORIGIN
    for invalid in ("example.org", "https://example.org/?cost=1", "https://u@example.org",
                    "https://example.org/path", "file:///tmp", "https://example.org#tool"):
        with pytest.raises(argparse.ArgumentTypeError):
            builder.deployment_origin(invalid)
