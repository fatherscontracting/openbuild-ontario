"""Pricing, geometry and room inventories through the extracted offline UI."""

import asyncio

import pytest

from openbuild_ontario import run
from web_runner import (cases_for, check_table, extract_bundle, keyboard_edit, navigation,
                        offline_page, replay)


TOOLS = ("trim", "cylinder", "board_feet", "roof_area", "markup_margin")
WORKSHEET = "room_schedule"
CASES = list(cases_for((*TOOLS, WORKSHEET), "finishes", "concrete", "materials",
                       "estimating", "commercial"))


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    return extract_bundle(tmp_path_factory.mktemp("more"))


def live_case(operation, inputs):
    api = run(operation, inputs)
    outcome = {"error": api["error"]["code"]} if api["error"] else {"expected": api["result"]}
    return dict(operation=operation, inputs=inputs, units=api["units"], tolerance=0, **outcome)


async def calculators(directory, width):
    async with offline_page(directory, width) as page:
        for name in TOOLS:
            await page.goto((directory / f"{name}.html").as_uri())
            await keyboard_edit(page)
            cases = [row for row in CASES if row["operation"] == name]
            assert {bool(row.get("error")) for row in cases} == {True, False}
            for row in cases:
                await replay(page, row)
                assert await page.evaluate("document.body.scrollWidth <= innerWidth")
                if "expected" in row:
                    summary = await page.locator("#results p").inner_text()
                    assert ("Rounded up once" in summary) == ("purchase" in row["expected"])
                    if name == "markup_margin":
                        assert ("Markup" in summary) == ("markup_percent" in row["inputs"])
                        assert ("Margin" in summary) == ("margin_percent" in row["inputs"])
            print(f"{name}: {len(cases)} shared cases")

        for options in ({"margin_percent": "99.999999"}, {"markup_percent": 20000000000},
                        {"markup_percent": 1, "margin_percent": 1}, {},
                        {"currency": "cad", "markup_percent": 0},
                        {"cost": "1.001", "margin_percent": 25}):
            await replay(page, live_case("markup_margin", {"currency": "CAD", "cost": 1, **options}))
        await page.goto((directory / "cylinder.html").as_uri())
        for options in ({"radius": "1/2 m", "waste_percent": 2.5, "bag_yield": "25 L"},
                        {}, {"radius": "1 m", "bag_yield": "25 L", "purchase_step": "1 L"}):
            await replay(page, live_case("cylinder", {"height": "1 m", **options}))


def tables(result):
    def finish(item):
        return {("finish_id" if key == "id" else key): value for key, value in item.items()}

    yield "Inventory", {k: result[k] for k in ("total_area", "fixed_seats", "plumbing_fixtures")}
    for zone in result["zones"]:
        row = zone.copy()
        if "finish" in row:
            row.update(finish(row.pop("finish")))
            yield "Zone · separate order", row
        else:
            yield "Zone", row
    for group in result["finish_groups"]:
        yield "Grouped order", finish(group)


async def replay_rooms(page, case):
    inputs = case["inputs"]
    api = run(WORKSHEET, inputs)
    assert api["units"] == case["units"]
    await page.get_by_role("button", name="Load example").press("Enter")
    if len(inputs["zones"]) == 1:
        await page.get_by_role("button", name="Remove zone 2").press("Enter")
    for index, zone in enumerate(inputs["zones"], 1):
        if index > 2:
            await page.locator("#add").press("Enter")
        group = page.get_by_role("group", name=f"Zone {index}", exact=True)
        values = zone.copy()
        if "finish" in values:
            finish = values.pop("finish").copy()
            values["finish_id"] = finish.pop("id")
            values.update(finish)
        for label in await group.locator("label").all():
            control = group.get_by_label(await label.inner_text(), exact=True)
            await control.fill(str(values.pop(await control.get_attribute("name"), "")))
        assert not values
    assert await page.locator("#zones fieldset").count() == len(inputs["zones"])
    assert not await page.locator("[name=request], [name=factor], dd").count()
    if "request" in inputs:
        # No design control. Exercise the refusal even for a modified form.
        await page.locator("form").evaluate("""(form, request) => {
            const field = document.createElement('input');
            field.name = 'request';
            field.value = request;
            form.append(field);
        }""", inputs["request"])
    await page.get_by_role("button", name="Calculate").press("Enter")
    assert await page.evaluate("document.body.scrollWidth <= innerWidth")
    if "error" in case:
        alert = page.get_by_role("alert")
        assert await alert.is_visible() and await alert.inner_text()
        assert await alert.get_attribute("data-code") == case["error"] == api["error"]["code"]
        assert api["result"] is None and not await page.locator("#results > *").count()
        if "request" in inputs:
            assert await alert.inner_text() == api["error"]["message"]
            await page.locator("[name=request]").evaluate("field => field.remove()")
        else:
            assert await page.locator("input[aria-invalid=true]:focus").count() == 1
        return
    assert api["error"] is None and await page.locator("#estimate:focus").count() == 1
    headings = await page.locator("#estimate h3").all_inner_texts()
    visible = await page.locator("#estimate dl").all()
    for title, table, expected, actual in zip(headings, visible, tables(case["expected"]),
                                              tables(api["result"]), strict=True):
        assert title == expected[0] == actual[0]
        await check_table(table, expected[1], actual[1], case["units"], case["tolerance"])


async def edit_zones(page):
    await page.locator("#example").press("Enter")
    assert await page.locator('[data-result="packs"]').all_inner_texts() == ["2", "2", "3"]
    await page.locator("#add").press("Enter")
    assert not await page.locator("dd").count()
    zone = page.get_by_role("group", name="Zone 3")
    for value in ("C", "mixed", "1/2 m²", "2.5"):
        assert await zone.locator("input:focus").count() == 1
        await page.keyboard.type(value)
        if value != "2.5":
            await page.keyboard.press("Tab")
    await page.keyboard.press("Enter")
    assert await zone.locator("[name=fixed_seats][aria-invalid=true]:focus").count() == 1
    assert not await page.locator("dd").count()
    await page.keyboard.press("Backspace")
    await page.keyboard.press("Backspace")
    assert not await page.locator("[aria-invalid]").count()
    await page.keyboard.press("Enter")
    assert await page.locator('dd[data-result="fixed_seats"]').first.inner_text() == "6"
    await page.get_by_role("button", name="Remove zone 2").press("Enter")
    assert not await page.locator("dd").count()
    assert await page.locator("input:focus").input_value() == "C"
    await page.keyboard.press("Enter")
    assert await page.locator('[data-result="total_area"]').inner_text() == "10.5 m²"
    await page.get_by_role("button", name="Remove zone 2").press("Enter")
    assert await page.get_by_role("button", name="Remove zone 1").is_disabled()
    for _ in range(19):
        await page.locator("#add").press("Enter")
    assert await page.locator("#add").is_disabled() and await page.locator("fieldset").count() == 20


async def worksheet(directory, width):
    async with offline_page(directory, width) as page:
        await page.goto((directory / "room_schedule.html").as_uri())
        cases = [row for row in CASES if row["operation"] == WORKSHEET]
        assert any("request" in case["inputs"] for case in cases)
        for case in cases:
            await replay_rooms(page, case)
        print(f"{WORKSHEET}: {len(cases)} shared cases")
        for seats in (1, 2.5):
            zone = {"id": "A", "use": "seating", "fixed_seats": seats}
            inputs = {"zones": [zone]}
            await replay_rooms(page, live_case(WORKSHEET, inputs))
            assert await page.get_by_role("alert").inner_text() == run(WORKSHEET, inputs)["error"]["message"]
            area = page.locator("[name=area]")
            assert await area.get_attribute("aria-invalid") == "true"
            assert await page.locator("[name=area]:focus").count() == 1
            await area.fill("10 m2")
            await area.press("Enter")
            if seats == 1:
                assert await page.locator('[data-result="fixed_seats"]').all_inner_texts() == ["1", "1"]
            else:
                assert await page.locator("[name=fixed_seats][aria-invalid=true]:focus").count() == 1
                assert not await page.locator("dd").count()
        # Distinct printable labels must stay distinguishable in the visible orders.
        spaced = [{"id": f"Unit{gap}A", "use": f"Open{gap}office", "area": "1 m2",
                   "finish": {"id": f"White{gap}oak", "pack_area": "2 m2"}}
                  for gap in (" ", "  ")]
        await replay_rooms(page, live_case(WORKSHEET, {"zones": spaced}))
        oak = {"id": "oak", "pack_area": "1 m2"}
        zones = [{"id": str(i), "use": "mixed", "area": "1/2 m2", "finish": finish}
                 for i, finish in enumerate([oak, oak, dict(oak, waste_percent=10),
                                             dict(oak, pack_area="2 m2"), dict(oak, id="pine")])]
        zones[0]["area"] = "0.50000000000000000001 m2"
        await replay_rooms(page, live_case(WORKSHEET, {"zones": zones}))
        grouped = page.locator("#results h3 + dl").nth(1 + len(zones))
        assert await grouped.locator('[data-result="packs"]').inner_text() == "2"
        for change in ({"fixed_seats": 0}, {"plumbing_fixtures": 10**20 + 1}, {"use": " "},
                       {"finish": {"id": "oak"}}, {"finish": dict(oak, pack_area="1 m")},
                       {"finish": dict(oak, waste_percent=-1)}):
            await replay_rooms(page, live_case(WORKSHEET, {"zones": [zones[0], {**zones[1], **change}]}))
        await edit_zones(page)


async def links(directory, width):
    await navigation(directory, width, (*TOOLS, WORKSHEET))


@pytest.mark.parametrize("width", [390, 1280])
@pytest.mark.parametrize("check", [calculators, worksheet, links])
def test_more(bundle, width, check):
    asyncio.run(check(bundle, width))
