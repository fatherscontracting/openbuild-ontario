"""Run each workflow over file:// at phone and desktop widths."""

import asyncio

import pytest

from web_runner import cases_for, extract_bundle, offline_page, replay


TOOLS = ("slab", "drywall", "paint", "flooring", "tile")
CASES = list(cases_for(TOOLS, "concrete", "finishes"))


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    return extract_bundle(tmp_path_factory.mktemp("browser"))


async def keyboard_edit(page):
    fields = await page.get_by_role("textbox").all()
    await fields[0].focus()
    for field in fields:
        assert await field.evaluate("input => input === document.activeElement && input.labels.length")
        await page.keyboard.press("Tab")
    assert await page.locator("button[type=submit]:focus").count() == 1
    await page.keyboard.press("Enter")
    assert await page.locator("#estimate:focus dd").count() > 0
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


async def workflows(directory, width):
    async with offline_page(directory, width) as page:
        for name in TOOLS:
            await page.goto((directory / f"{name}.html").as_uri())
            await keyboard_edit(page)
            cases = [row for row in CASES if row["operation"] == name]
            assert {bool(row.get("error")) for row in cases} == {True, False}
            for row in cases:
                await replay(page, row)
                assert await page.evaluate("document.body.scrollWidth <= innerWidth")
        print(f"Replayed {len(CASES)} shared cases")
        await page.goto((directory / "tile.html").as_uri())
        # Check raw measurement length before stripping outer whitespace.
        for padding in (124, 125):
            inputs = {"area": " " * padding + "1 m2", "pack_area": "1 m2"}
            case = {"operation": "tile", "inputs": inputs, "units": {}, "tolerance": 0}
            if padding == 124:
                case["expected"] = dict(net=1, allowance=0, gross=1, packs=1, purchase=1)
                case["units"] = dict(net="m2", allowance="m2", gross="m2", packs="1", purchase="m2")
            else:
                case["error"] = "invalid_inputs"
            await replay(page, case)

        # Exercise the opening limit and integers beyond binary64 precision.
        area = page.get_by_label("Total area")
        openings = page.get_by_label("Openings", exact=False)
        await area.fill("9007199254741093 m2")
        await openings.fill(", ".join(["1 m2"] * 100))
        await page.get_by_label("Area per pack").fill("1 m2")
        await page.get_by_label("Waste (%)").fill("")
        await area.press("Enter")
        assert await page.locator('[data-result="packs"]').inner_text() == "9007199254740993"
        await openings.fill(", ".join(["1 m2"] * 101))
        await openings.press("Enter")
        assert await page.get_by_role("alert").get_attribute("data-code") == "invalid_inputs"
        assert await page.locator("dd").count() == 0


async def navigation(directory, width):
    async with offline_page(directory, width, scripts=False) as page:
        await page.goto((directory / "index.html").as_uri())
        for name in TOOLS:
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
                assert (directory / await anchor.get_attribute("href")).is_file()
            assert await page.evaluate("document.body.scrollWidth <= innerWidth")
            other = TOOLS[(TOOLS.index(name) + 1) % len(TOOLS)]
            await page.locator(f'nav a[href="{other}.html"]').press("Enter")
            assert page.url == (directory / f"{other}.html").as_uri()
            await page.get_by_role("link", name="OpenBuild Ontario").press("Enter")
            assert page.url == (directory / "index.html").as_uri()


@pytest.mark.parametrize("width", [390, 1280])
@pytest.mark.parametrize("check", [workflows, navigation])
def test_extracted(bundle, width, check):
    asyncio.run(check(bundle, width))
