# OpenBuild Ontario

<!-- mcp-name: io.github.fatherscontracting/openbuild-ontario -->

A free resource by [Fathers Contracting](https://fatherscontracting.com).

> **Use at your own risk. Estimates and information only.** Results can be
> wrong or out of date. Verify measurements, prices, quantities and site
> conditions independently before ordering or starting work. Confirm current
> requirements with the local authority and a qualified professional. Never
> rely on this tool for safety, design, permits or code compliance.

### Responsibility and limits

You are responsible for your inputs, checks, decisions and work. Using
OpenBuild does not hire Fathers Contracting or create a professional
relationship. No output is a bid, quote, inspection, approval or
engineering, legal or other professional advice.

To the fullest extent permitted by law, Fathers Contracting, the authors,
contributors and distributors provide this resource **as is**, without
express or implied warranties or conditions, including accuracy, completeness,
currency or fitness for any purpose. They disclaim liability for claims,
injury, property damage, wasted materials, delays, lost profits and other
direct or indirect losses arising from use, reliance or inability to use
the resource, including claims based on negligence. No support, updates
or continued availability are promised. Nothing here excludes rights or
liabilities that the law does not allow anyone to waive or limit.

### What's included

An offline Python library and command line for construction measurements,
concrete volumes, finish quantities, [room schedules](#commercial-room-schedules),
[carpentry and roof geometry](#carpentry-and-roof-geometry),
[trade calculations](#trade-calculations), costs, quote comparisons, Ontario reference
status, [offline lookup](#find-an-authority-offline) and
[municipal questions and fee arithmetic](docs/fees.md). The
[browser bundle](#offline-browser-calculators) includes ten calculators, a
commercial worksheet, dated research questions and an installation guide.

## Install the package

Use Python 3.11 or later. For a published release, install the CLI with
`uv tool install openbuild-ontario` or the CLI and local MCP server with
`uv tool install 'openbuild-ontario[mcp]'`. For Python imports, install
`openbuild-ontario` into your virtual environment. The following source
installation also works independently of PyPI.

## Try it locally

Use Python 3.11 or later and uv (verified with 0.14.0). Initial provisioning
may download Python, build tools and development dependencies. The core wheel
uses only the standard library and needs no network or account.
For a local agent host, install the [optional MCP extra](docs/mcp.md) with
`uv sync --locked --extra mcp` and point the host at the installed
`openbuild-mcp` executable. It serves read-only tools over stdio.

```sh
uv sync --locked
uv run --locked openbuild --version
uv run --locked python -m openbuild_ontario --version
uv run --locked openbuild convert "5 ft 3 1/2 in" --to mm
uv run --locked openbuild convert --inputs '{"measurement":"5 ft 3 1/2 in","to":"mm"}' --json
uv run --locked openbuild fixture --inputs '{"value":1.23456}' --json
uv run --locked openbuild fixture --inputs '{"value":1.23456}'
```

## Toronto permit research

Run `openbuild permit_report` for an offline synthetic example. Only the
explicit `permit_import` operation contacts Toronto. Real data remains
on hold. See [permit research](docs/permit-research.md) for the review
requirements, exclusions and suppression rules. Neither operation is an
MCP tool.

## Portable agent skills

Choose a folder from [skills](skills) and read its `SKILL.md`. Each stands
alone. For a project-local Codex trial, copy the chosen folder under
`.agents/skills/` in a temporary Git workspace. Make the installed
`openbuild` executable available to the host or configure
[local MCP](docs/mcp.md). No helper script is required. The host may send
inputs and results to its provider and incur charges. Use synthetic data,
check permissions first and keep [rights](docs/rights.md) and
[design limits](docs/safety.md) in effect.

| Workflow | What to bring |
| --- | --- |
| [Estimate materials](skills/estimate-materials/SKILL.md) | Measurements, waste and supplier packaging |
| [Compare bids](skills/compare-bids/SKILL.md) | Required scopes and two itemized prices in one currency |
| [Check Ontario sources](skills/check-ontario-sources/SKILL.md) | Topic or source ID, evaluation and event dates |
| [Prepare a Toronto inquiry](skills/prepare-toronto-permit/SKILL.md) | Building use and proposed work |
| [Plan a basement inquiry](skills/plan-basement/SKILL.md) | Existing use, proposed alterations and service changes |
| [Inventory a commercial fit-out](skills/commercial-fit-out/SKILL.md) | Zone areas, reported counts and finishes |
| [Scope plumbing](skills/plumbing-scope/SKILL.md) | Fixture changes or measured flow, fall or pressure |
| [Scope electrical work](skills/electrical-scope/SKILL.md) | Wiring changes or supplied electrical measurements |

For example, ask `$compare-bids` to compare two CAD bids covering labour
and tile when one omits tile. Expect a question about the missing price
and no ranking. With no local tools, expect facts and questions only.
See the [host check and deterministic replay](docs/skills.md).

## Convert measurements

The first conversion prints `1612.90 mm`. Both CLI forms accept `--json`
and use the same two string fields as Python.

```python
import openbuild_ontario as ob

response = ob.run("convert", {"measurement": "5 ft 3 1/2 in", "to": "mm"})
assert response["result"] == {"value": 1612.9}
assert response["units"] == {"value": "mm"}
```

- Use `mm`, `cm`, `m`, `in`, `ft` or `yd`. Append `2` for area or `3` for
  volume. Superscripts like `ft²` and `m³` are accepted. Volumes also
  include litres (`L`) and board feet (`bf`, each 144 cubic inches).
  One inch is exactly 25.4 mm. Symbols are case-sensitive.
- Each field accepts up to 128 characters. Use unsigned integers including
  zero, decimals (`.25`), simple fractions (`3/8`) or mixed numbers
  (`1 3/8`). Use whole feet followed by less than 12 inches for compound
  lengths. Mark both units, as in `5'3 1/2"` or `5′ 3.5″`.
- Field validation returns `invalid_inputs` for missing or ambiguous units,
  signs, zero denominators and nonfinite measurements. A dimension change like
  `openbuild convert "1 ft" --to ft2 --json` gives `dimension_mismatch`.
  Supply either the complete shorthand or `--inputs`. Combining them
  gives `invalid_arguments`, as does repeating `--to` or `--inputs`.
  Some Python versions also treat a positional value like `-1ft` as an
  option and return `invalid_arguments` before field validation. To get
  `invalid_inputs` consistently, use the JSON form.

  ```sh
  openbuild convert --inputs '{"measurement":"-1ft","to":"mm"}' --json
  ```

The envelope trims the measurement and uses the canonical target symbol
in both `inputs.to` and `units.value`. Calculations use exact fractions.
JSON returns an integer for whole results and the nearest Python float
otherwise. Text shows two decimal places unless that would turn a positive
quantity into zero. In that case it shows the JSON value, which may use
scientific notation. For example, `openbuild convert "1 mm" --to m` prints
`0.001 m`. Zero still prints as `0.00 m`.

For further calculations use `parse_measurement` and `Quantity.to(Unit)`
to retain exact values. Additional units can be local to an operation.
Give each unit a symbol, a dimension and a positive `Fraction` scale in
that dimension's base units (m, m2 and m3 for the built-ins). Built-in
symbols take precedence. Cross-dimension conversions raise `DimensionError`.

```python
from fractions import Fraction
from openbuild_ontario.units import Unit, UNITS, parse_measurement

mil = Unit("mil", "length", Fraction(254, 10_000_000))
thickness = parse_measurement("6 mil", extra_units=(mil,))
assert thickness.to(UNITS["in"]).value == Fraction(6, 1000)
```

## Estimate concrete and finishes

Run any operation below with `openbuild ID --inputs '…' --json` or
`openbuild_ontario.run(ID, inputs)`. Slab also accepts named flags for
each field, with hyphens replacing underscores. Use only one input form.

```sh
uv run --locked openbuild slab --length "20 ft" --width "12 ft" --thickness "4 in" --waste-percent 10 --json
uv run --locked openbuild tile --inputs '{"area":"100 ft2","openings":["20 ft2"],"waste_percent":10,"pack_area":"20 ft2"}'
```

The slab gives 80 ft³ (2.26534772736 m³) net. The allowance adds
0.226534772736 m³ for 2.491882500096 m³ gross. Add
`--purchase-step "0.1 m3"` for 25 increments or 2.5 m³ purchased.
The tile example gives 80 ft² net, 8 ft² allowance and 88 ft² gross.
Five packs cover 100 ft².

```python
import openbuild_ontario as ob

paint = ob.run("paint", {
    "area": "100 ft2", "openings": ["20 ft2"], "coats": 2,
    "coverage_per_litre": "100 ft2", "can_size": "1 L",
})
assert paint["result"] == {
    "net_area": 80, "net": 1.6, "allowance": 0, "gross": 1.6,
    "cans": 2, "purchase": 2,
}
```

Use positive measurement strings as for `convert`. Mixed units of the
same dimension work. Lists accept up to 100 entries. All operations
accept optional `waste_percent`, a nonnegative JSON number (default 0).
Supply 10 for 10%. Missing required fields, extra fields, contradictory
choices and nonpositive measurements give `invalid_inputs`. A wrong
dimension gives `dimension_mismatch`.

| Operation | Required fields | Purchase option or count |
| --- | --- | --- |
| `slab` | `length`, `width`, `thickness` | Optional step or bags |
| `footing` | `length`, `width`, `depth` | Optional step or bags |
| `cylinder` | `height` and exactly one of `radius` or `diameter` | Optional step or bags |
| `combined_pour` | `volumes`, a nonempty list of compatible net volumes | Optional step or bags |
| `bags` | Net `volume` and `bag_yield` | `bags` |
| `wall_area` | `area` | No packaging |
| `drywall` | `area`, `sheet_area` | `sheets` |
| `tile`, `flooring` | `area`, `pack_area` | `packs` |
| `paint` | `area`, positive integer `coats`, `coverage_per_litre` (area per coat for 1 L) | Optional `can_size` volume gives `cans` |
| `trim` | `length` | Optional `piece_length` gives `pieces` |

**Concrete** uses uniform rectangular dimensions or π × radius² × height.
Results use m³ and include `net_ft3` in ft³. Sum compatible volumes before
applying waste. Specify either `purchase_step` (volume per increment,
count `increments`) or `bag_yield` (volume per bag, count `bags`).
Volume only. No order minimum, strength, reinforcement or design sizing.

**Finishes** take measured areas or a trim length. For any operation
taking `area`, optionally list the areas of `openings` to subtract once.
Openings may equal the supplied area (zero purchase) but cannot exceed it.
Use the input area or length unit for results, with compound feet and
inches expressed in inches. Paint reports `net_area` in the input area
unit, then multiplies by coats and divides by coverage to get net litres.
Supply your own coverage, waste and packaging. Estimates exclude layout,
cuts, prices and inferred site conditions.

**Formula v1** identifies the operation in `provenance.source` and uses
version `"1"`. Inputs retain trimmed measurements and explicit waste.
Each estimate reports `net`, `allowance` (net × waste percent / 100) and
`gross` (net + allowance). Only when a purchase size is supplied, divide
gross by size and round up once to a whole count (unit `1`). Multiply
count by size for `purchase` in the gross unit. Assumptions record waste,
rounding and exclusions. Text uses the same precision as conversions and
shows whole counts. For example, a four-litre purchase displays as
`0.004 m3`. Use JSON for downstream calculations.

Calculations use exact fractions through purchase rounding, with π fixed
at 3.141592653589793238462643383279502884. Float percentages use their
shortest round-trip decimal. The CLI rejects percentages that lose decimal
value on JSON round trip. Results use the same integer and float convention
as conversions. Fractional results outside the finite nonzero float range
give `invalid_inputs`.

## Commercial room schedules

Use `room_schedule` to list measured areas, reported counts and floor finish
orders. Repeat `--zone` for each room, or send `{"zones": [...]}` through
`--inputs`, Python or [local MCP](docs/mcp.md). Add `--json` for the envelope.

```sh
uv run --locked openbuild room_schedule \
  --zone '{"id":"A","use":"office","area":"10 m2","plumbing_fixtures":0,"finish":{"id":"oak","pack_area":"9 m2"}}' \
  --zone '{"id":"B","use":"retail","area":"15 m2","fixed_seats":3,"finish":{"id":"oak","pack_area":"9 m2"}}'
```

The two rooms total 25 m². Only B reports seats. Only A confirms zero
plumbing fixtures. Each overall count stays unknown until all rooms
report it. Separate oak orders would need two packs each. The grouped
order needs three packs (27 m²).

- Supply 1–20 zones. Each needs a unique `id`, a `use` label and a positive
  `area` measurement. Use trimmed, case-sensitive labels of 1–32 printable
  characters. Mixed units such as ft² and m² convert to m². Rooms appear
  in ID order. Labels such as `mixed` and `unknown` remain as supplied.
- Optional `fixed_seats` must be a positive integer. Optional
  `plumbing_fixtures` counts all reported fixtures in a room and accepts
  zero. Use JSON integers through 10²⁰. Omit missing counts. They appear
  as `null` in the result. An invalid zone prevents the entire schedule.
- Optional `finish` covers the whole room. Supply a product `id`, positive
  `pack_area` and optional numeric `waste_percent` (0–10²⁰, default 0).
  Only rooms with a finish contribute to `finish_groups`. Matching IDs,
  exact converted pack areas and equal waste rates share one order.
  Sum exact areas before applying the [flooring calculation](#estimate-concrete-and-finishes)
  and rounding up once per group. Use grouped packs for a shared order.
  Per-room packs show how much to buy if you order separately.
  JSON and text use the same numeric precision.

Have the proposed uses reviewed by a qualified professional. This inventory
cannot establish legal use, occupant load, exits or approval. An explicit
design `request` (CLI `--request`) returns `invalid_inputs` with
`unsupported_design` and a [safe fallback](docs/regulated-design.md#two-commercial-zones).

## Carpentry and roof geometry

These four operations use the [measurement syntax](#convert-measurements)
above. Use named flags or pass the same fields to `--inputs` or Python
`run`. Use underscores for multiword JSON keys. Supply positive measurements
except where zero is allowed below. These are quantities only. They do
not select members, spacing or slopes.

```sh
openbuild board_feet --thickness "2 in" --width "6 in" --length "10 ft"
openbuild member_count --span "96 in" --spacing "16 in"
openbuild roof_area --projection "100 ft2" --rise "3 in" --run "4 in"
openbuild cut_list --inputs '{"stock_length":"96 in","kerf":"1/8 in","pieces":["60 in","24 in"]}'
```

- **Board feet** uses one board's actual rectangular dimensions. The first
  example gives 1,440 in³ or 10 bf. Supply measured sizes even when lumber
  is sold by a nominal size. No size adjustment is inferred.
- **Member count** includes both ends. Round span divided by spacing up to
  whole intervals, then add one position. The example gives 7 positions.
  A span of 97 in adds a short final interval and gives 8.
- **Roof area** uses horizontal plan area and a uniform slope. Supply rise
  and horizontal run as lengths. Zero rise is flat. Add the optional
  `overhang` as total additional horizontal **area** across all edges once,
  omitting it if already in the projection. Multiply that sum by
  √(1 + (rise/run)²). The example gives 125 ft². Including an extra
  20 ft² gives 150 ft². Both areas use the projection unit.
- **Cut list** takes one stock length, a kerf (zero allowed) and 1–100
  finished lengths. Repeat `--piece` for each entry of `pieces`, including
  duplicates. Each cut list measurement is limited to 32 characters.
  Place the longest piece first, using the first board with room and opening
  identical boards as needed. This heuristic does not guarantee minimum waste.
  A piece that consumes the exact remainder needs no cut. Otherwise allow
  one full saw kerf, even for the last piece. Reject the entire list if a
  piece cannot fit a fresh board under this rule. In the example, 84 in of
  pieces plus 1/4 in of kerf loss leave 11 3/4 in of offcut on one board.

Formula v1 uses exact fractions for fit, counts, volume and rational slope
multipliers. Other multipliers use floating-point `hypot`. JSON uses the
same numeric convention as conversions. Text uses conversion precision for
areas and board feet, and shows integer counts and the multiplier directly.
In both formats the lengths inside each board are exact integer or fraction
strings in the stock unit (`units.boards`, inches for compound feet and inches).
See the [shared examples](tests/fixtures/materials.json) for output fields,
`invalid_inputs` and `dimension_mismatch` cases.

## Trade calculations

Use supplied measurements only. No pipe or conductor selection, pressure
limits, circuit decisions, required insulation, equipment sizing or code
checks. A design question belongs with a qualified designer. See the
[safety boundary](docs/safety.md). Adding a `request` field to a trade
calculation refuses the entire call with `invalid_inputs` and the message
`Refused: unsupported_design.` followed by a safe next step. No input
or partial result is returned. Ask for arithmetic separately.

```sh
uv run --locked openbuild flow --flow "10 L/min" --time "6 min"
uv run --locked openbuild slope --fall "20 mm" --run "2 m"
uv run --locked openbuild pressure "1 kPa" --to Pa
uv run --locked openbuild power --system DC --voltage "12 V" --current "2 A"
uv run --locked openbuild energy --power "24 W" --time "2 h"
uv run --locked openbuild energy_cost --energy "48 Wh" --rate "0.25 CAD/kWh"
uv run --locked openbuild voltage_drop --system DC --current "2 A" --loop-resistance "0.5 Ω"
uv run --locked openbuild thermal_resistance "10 R" --to RSI
uv run --locked openbuild airflow "1 m³/s" --to L/s
uv run --locked openbuild conduction --area "10 m²" --delta="-20 K" --total-rsi "2 m²·K/W"
uv run --locked openbuild insulation --area "10 m²" --pack-area "25000 cm²"
```

For Python, MCP and `--inputs`, use the option names with underscores.
The three conversions use `measurement` and `to`. Repeat `--opening` for
each insulation opening or pass an `openings` array.

```python
from openbuild_ontario import run

assert run("flow", {"volume": "60 L", "time": "6 min"})["result"] == {"flow": 10}
assert run("voltage_drop", {
    "current": "2 A", "system": "DC", "loop_resistance": "0.5 ohm",
})["result"] == {"drop": 1}
assert run("conduction", {
    "area": "10 m2", "delta": "20 K", "total_rsi": "2 RSI",
})["result"] == {"heat_flow": 100}
```

| Operation | Inputs and output |
| --- | --- |
| `flow` | Give any two of flow, volume and time. Volume (L) = constant flow (L/min) × time (min). Divide to find either missing factor. |
| `slope` | 100 × measured fall / horizontal run in consistent length units. The example gives 1%. |
| `pressure` | Convert Pa, kPa or psi, retaining the same pressure reference. |
| `power` | V × A gives W. Supply system `DC` or `resistive_AC` (purely resistive single-phase, both readings RMS). Current may also use mA. |
| `energy` | Constant real power (W or kW) × elapsed time gives Wh. |
| `energy_cost` | Supplied energy (Wh or kWh) in kWh × flat CAD/kWh rate. The example gives 0.012 CAD before taxes or other charges. |
| `voltage_drop` | DC only. Current × total two-wire loop resistance (Ω or ohm) gives V. Include both wires once. |
| `thermal_resistance` | Convert R (ft²·h·°F/Btu IT) and RSI (m²·K/W). Use `R`, `RSI` or `m2·K/W`. |
| `airflow` | Convert volumetric flow. Both flow operations accept L/min, L/s, m³/s, m³/h and ft³/min. |
| `conduction` | Steady outward W = assembly area in m² × signed temperature difference in K / total RSI. Supply RSI or m²·K/W directly. Delta is inside minus outside. Negative means inward. Excludes infiltration, thermal bridges, solar and latent loads. One assembly only. |
| `insulation` | Use the finish pack calculation with area, pack_area and optional openings and waste_percent. Subtract openings, apply waste and round up once. The example buys four packs. |

Use the [measurement syntax](#convert-measurements) and case-sensitive
symbols above. Time in s, min or h must be positive. Supply positive
divisors, resistances and covered areas. Only delta accepts a leading
`+` or `-`. Use K for this difference. Absolute temperatures and bare
degrees are ambiguous. Trade units stay local to these operations.
Text prints assumptions and the JSON numbers without further rounding.

### Conversion precision

The trade formulas and synthetic cases are original work (`original-code`,
`original-docs`). For independent checks see the US National Institute
of Standards and Technology,
[SP 811 (2008), Appendix B.8](https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8)
(checked 2026-12-28, [link only](data/rights.json), `nist-sp811`).
Use exact fractions through the calculation, then JSON integer or Python
float. SI prefixes are powers of ten. L = 0.001 m³, min = 60 s, h = 3600 s.
A foot is 0.3048 m. Divide its cube by 60 to convert ft³/min to m³/s.
For psi, divide 0.45359237 kg × 9.80665 m/s² by (0.0254 m)².
For one International Table Btu use 0.45359237 × 4186.8 × 5/9 joules.
Multiply R by 0.3048² × 3600 × (5/9) divided by that joule count for RSI.

The [trade](tests/fixtures/trades.json) and [envelope](tests/fixtures/envelope.json)
cases use independent seven-significant-digit reference factors, including
0.1761102 for R to RSI and 5.678263 for the reverse direction. Allow half
a last-place unit scaled by the input magnitude. Exact cases declare zero
tolerance. The pressure, airflow and resistance round-trip tests allow
an absolute error of 10⁻¹² in the starting unit at 17.25.

## Offline browser calculators

Build from the checkout after `uv sync --locked`.

```sh
uv run --locked python scripts/build_web.py --out dist/web
unzip dist/web.zip -d "$HOME/OpenBuild Ontario"
```

Use a dedicated output directory and a fresh extraction folder. Open **index.html** there directly in a
modern browser with BigInt support. Keep the extracted files together.
The same files are also built under `dist/web/`. The index links to ten
calculators and one worksheet.

- Concrete and finishes · `slab.html`, `cylinder.html`, `drywall.html`,
  `paint.html`, `flooring.html`, `tile.html` and `trim.html`
- Lumber and roofing · `board_feet.html` and `roof_area.html`
- Pricing · `markup_margin.html`
- Commercial inventory · `room_schedule.html`
- Checkout and post-release installation options · `install.html`

The builder evaluates the packaged sources on the local build date for
examples dated 2026-12-31. It includes original questions and dated links
for Ontario, ESA, Toronto and Mississauga only while their source checks
allow them. Snapshot 2026-12-28.2 lacks signed review. Its checks expire
at the start of 2026-12-29. Rebuilding withdraws affected pages from the
output directory and replaces the ZIP. Older copies cannot update themselves.
Check the dates and follow the publisher links online to verify currency.

To rehearse an export with absolute canonical links and a sitemap, run
`uv run --locked python scripts/build_web.py --out dist/site --origin https://example.org`.
Use an HTTP or HTTPS origin without a path. Question pages carry `noindex`
and stay out of the sitemap and canonical links. Omit `--origin` for the
portable build without discovery files. Neither command publishes anything.

The tools need no server, connection, Python or account. JavaScript runs the
calculations locally. With scripts off, use the links, formulas, worked
examples, assumptions and source code.

Each tool opens with an example. Replace the values, including units.
Use the [measurement syntax](#convert-measurements) above and separate
opening areas with commas. Coats take a positive integer. Waste takes a
plain unsigned decimal percentage, blank for zero. The browser uses the
entered decimal exactly. Use percentages that round-trip through JSON
when comparing with the CLI. Clear optional purchase fields to omit
packaging. For concrete, clear the purchase step before entering a bag
yield. Use either radius or diameter for a cylinder. For pricing, enter a
cost without thousands separators and clear one of the two rates.

In the [room worksheet](#commercial-room-schedules), add or remove zones
to match your inventory. Leave unknown counts blank. Use zero only for
confirmed zero fixtures. Choose grouped orders for shared stock or separate
orders for individual purchases. Don't add the two together.

Tab through labelled fields and press Enter to calculate. Focus moves
to the result or the invalid field. Editing clears the result.
**Load example** restores the starting values.

The builder exports exact factors from `units.UNITS` and packages only
the named local assets and generated files. Formula v1 implements the
[estimate rules](#estimate-concrete-and-finishes) in [estimate.js](web/estimate.js)
and [room grouping](web/schedule.js).
Original software and templates use [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0).
Original prose, instructions, diagrams and synthetic examples use
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Credit OpenBuild Ontario contributors and indicate changes.
See [scope and exclusions](https://github.com/fatherscontracting/openbuild-ontario/blob/main/NOTICE).
These terms exclude third-party material and marks.

### Verify the browser bundle

Provision Chromium separately before running the test suite. Playwright
1.66.1 is a locked development tool. Its installer selects revision 1260
(Chromium 161.0.8219.4 on macOS arm64). Neither ships with the ZIP or wheel.

```sh
uv sync --locked
uv run --locked python -m playwright install chromium
UV_OFFLINE=1 uv run --locked pytest -q -n 0 -s tests/test_web.py tests/test_web_more.py tests/test_pages.py
```

The [runner](tests/web_runner.py) extracts a fresh ZIP outside the checkout
under a path with spaces. At 390 and 1280 pixels, it denies networking in
Chromium, checks for requests outside the bundle, replays shared JSON cases
against Python and visible values, tests keyboard edits and follows local
links with scripts off. `UV_OFFLINE` covers uv only. For manual checks, open
the extracted files offline, change a slab length to zero, check
that the result disappears and press Enter for the error. Disable JavaScript,
reload and navigate between examples.

## Price work and compare bids

These three operations use caller-supplied figures. They supply no market
rates, taxes, currency conversion or contractor ranking. Use the same
objects with Python `run` and CLI `--inputs`. Add `--json` for the envelope.

### Build a cost and set a price

```sh
uv run --locked openbuild cost_estimate --inputs '{"currency":"CAD","hours":"2 h","hourly_rate":50,"allowance":20,"contingency_base":"subtotal","contingency_percent":10}'
uv run --locked openbuild markup_margin --inputs '{"currency":"CAD","cost":"15000.00","markup_percent":25}'
uv run --locked openbuild markup_margin --inputs '{"currency":"CAD","cost":15000,"margin_percent":20}'
```

- `cost_estimate` requires all six fields. Use an unsigned measurement
  in hours (`h`, including fractions like `1 1/2 h`) and a rate in currency
  per hour. Round their product to cents for `labour`. Add the fixed
  monetary `allowance` for `subtotal`. Choose `labour`, `allowance` or
  `subtotal` as the contingency base. Multiply that base by
  `contingency_percent / 100`, round to cents and add once to subtotal.
  The example gives CAD 100.00 + 20.00 + 12.00 = 132.00 before markup.
  Use explicit zeros for unused amounts or percentages.
- `markup_margin` takes `currency`, a positive `cost` (such as the
  `cost` string from the estimate) and exactly one percentage. For markup
  on cost, price = cost × (1 + markup / 100). For margin on selling
  price, price = cost / (1 − margin / 100). Both examples give CAD
  18,750.00 and CAD 3,750.00 profit. The two percentages describe the
  unrounded price. Profit uses the cent-rounded price minus cost.
  Rounding can affect realized percentages, so retain the original input
  for replay. A zero cost would give zero price and undefined ratios.
  Reject it, margins at or above 100% and markups whose displayed margin
  would round to 100%.

### Compare two quotes

```python
import openbuild_ontario as ob

bids = {
    "scopes": ["labour", "fixtures"],
    "a": {"currency": "CAD", "lines": [
        {"scope": "labour", "status": "included", "amount": 540},
        {"scope": "fixtures", "status": "allowance", "amount": "80.20"},
    ]},
    "b": {"currency": "CAD", "lines": [
        {"scope": "labour", "status": "included", "amount": 515},
    ]},
}
result = ob.run("compare_quotes", bids)["result"]
assert result["b"]["known_total"] == "515.00"
assert result["gaps"] == ["b.fixtures"] and result["difference"] is None
bids["b"]["lines"].append({"scope": "fixtures", "status": "allowance", "amount": "90.10"})
assert ob.run("compare_quotes", bids)["result"]["difference"] == "-15.10"
```

Supply 1–100 unique required `scopes`, even for work missing from both
bids. IDs start with a lowercase ASCII letter and contain only lowercase
ASCII letters, digits and underscores (64 characters maximum). Match work
on the same basis yourself. Each bid requires a matching `currency` and a
`lines` list, with at most one line per listed scope. Use separate amounts
for each scope to avoid counting a bundled price twice.

| Line status | Price input | Effect on comparison |
| --- | --- | --- |
| `included` | Required `amount` | Include the stated line price |
| `allowance` | Required `amount` | Include the provisional amount once |
| `excluded` | Optional `plug` | Add this explicit replacement cost once or leave a gap |
| `unknown` or missing line | None | Leave a gap |

Each bid reports `lines` by scope, preserving status. The effective
`amount` includes a plug where supplied. An unresolved amount is null.
Zero is known. Sum known cents for each `known_total`. Only an empty
`gaps` list permits a `difference` (b minus a), otherwise it is null.
The currency units apply to every occurrence of the named amount fields.

### Money and precision

Formula version `"1"` uses the operation ID as provenance source. Inputs
retain the supplied values. Use three uppercase ASCII letters for
`currency` and only currencies accounted for in hundredths. The code
checks the label and agreement between bids, without a currency catalogue.
Use nonnegative JSON numbers or unsigned plain decimal strings with
1–16 whole digits and up to two decimal places for money, six for hourly
rates and percentages. Supply 10 for 10%. Prefer strings for exact input.
Floats use their shortest round-trip decimal value. The CLI rejects
decimals that lose value through JSON number parsing.

Arithmetic uses exact fractions and integer cents. Computed lines round
half up before summing. Return money as two-place decimal strings and
percentages as six-place decimal strings rounded half up. Extra fields,
missing required fields, duplicate scopes and invalid values give
`invalid_inputs`. A different measurement dimension gives
`dimension_mismatch`.

## Check Ontario reference status

Use `snapshot_status` to inspect the [bundled Ontario sources](data/sources/ontario.json).
It reads local metadata only. It cannot select a code for your project.

```sh
uv run --locked openbuild snapshot_status --inputs '{"as_of":"2026-12-28"}'
uv run --locked openbuild snapshot_status --inputs '{"as_of":"2026-12-28","event_date":"2026-07-06","source_id":"esa-order"}' --json
```

```python
import openbuild_ontario as ob

inputs = {"as_of": "2026-12-28", "event_date": "2026-07-06", "source_id": "esa-order"}
record = ob.run("snapshot_status", inputs)["result"]["sources"]["esa-order"]
assert record["status"] == "link-only"
```

- Supply `as_of` as the evaluation clock. The optional `event_date` is the
  date of the work or other event being checked. Use YYYY-MM-DD for both.
  Omission leaves applicability open. No system clock or publication date
  fills a gap. For the order above, July 5 is `future` and July 6 reaches
  the start of the recorded interval.
- Omit `source_id` for all records or use one exact key. Building keys are
  `building-adoption`, `building-history`, `building-transition`, `building-amendment`,
  `building-updates` and `compendium`. Electrical keys are
  `electrical-adoption`, `esa-notification`, `oesc`, `esa-order` and `csa`.
  For [lookup-table-01](docs/regulated-design.md#missing-search-rights),
  map the Ontario CSA intent to `{"as_of":"2026-12-28","source_id":"csa"}`.
  The status request succeeds with an explicit `restricted_lookup`
  refusal, the dated publisher link and questions. Never pass a query,
  private copy or permissions. Standards search remains unavailable.
- Each source reports a status and outstanding questions. Read all gaps.
  The first problem sets the status. Checks outside their interval are
  `future` or `stale`. Missing context or access is `unknown`. Disagreement
  on building amendment coverage is `conflicting` even when requesting
  just one of those records. Event dates and reviews are checked separately.
  `link-only` flags missing review, ownership or use evidence. Even
  `verified` describes metadata only. No status unlocks design or retrieval.
- Intervals include the start and exclude the end. Compare `event_date`
  to `effective_from` and `effective_until` (null end means open), and
  `as_of` to `checked_on` and `check_until`, then `reviewed_on` and
  `expires_on`. Without an assigned owner or review schedule, this snapshot
  counts source checks only on the recorded day. All are stale from
  2026-12-29. A later check requires fresh review.

### Maintaining the snapshot

The [schema](data/source.schema.json) has its own compatibility number.
Bump the snapshot `version` on edits. Preserve historical cases separately
in tests. The source key identifies a record and `rights_id` selects the
[link decision](data/rights.json). Keep the ID allowlist in
`references.py` and the separate city inventories in `routing.py` synchronized.
Follow the [review checklist](docs/contributing.md).
A review must identify signed evidence covering that record and exact
version. Software cannot authenticate a signature or grant release clearance.
No real owner or review is recorded. A missing or unauthorized bundle gives
`invalid_snapshot`, an unsupported schema gives `incompatible_snapshot`.
The [fee check](docs/fees.md) uses the Toronto snapshot for evidence only.
Ordinary arithmetic remains independent.

On 2026-12-28 we checked the linked pages by content. [Adoption and
transition](https://www.ontario.ca/laws/regulation/240163), the
[amendment](https://www.ontario.ca/laws/regulation/r26325) and
[updates](https://www.ontario.ca/page/building-code-updates) identify
325/26. The [compendium](https://www.ontario.ca/document/2024-building-code-compendium)
still identifies 242/26. Dates describe the instrument or page only.
The [historical 332/12 locator](https://www.ontario.ca/laws/regulation/120332)
identifies the 2012 edition. The 332/12 transition and individual provisions
remain unresolved.
We checked [electrical adoption](https://www.ontario.ca/laws/regulation/990164),
[ESA notification](https://esasafe.com/municipal-resources/),
[OESC](https://esasafe.com/role/oesc/), the
[order](https://esasafe.com/assets/files/esasafe/pdf/About_ESA/Directors-Order-OESC-29thEdition-Final.pdf)
and the [CSA listing](https://store.csastandards.org/store/product/CSA%20C22.1%20ON%3A24/).
Edition and locator checks establish neither project applicability nor
rights to any technical content.

Build from a checkout with symlink support. The sixteen file links under
`src/openbuild_ontario/data/` select the thirteen snapshots, schema, rights
matrix and original lookup terms for uv_build. Check the wheel for ordinary files
matching those originals. Keep test and regulated refusal fixtures out.

## Find an authority offline

```sh
uv run --locked openbuild lookup "pluming permit" --municipality Toronto --json
uv run --locked openbuild lookup "Richmond Hill contact" --municipality "Richmond Hill" --json
uv run --locked openbuild lookup --inputs '{"query":"moving fixtures","municipality":"Mississauga","building_use":"house","as_of":"2026-12-28","event_date":"2026-12-28"}'
uv run --locked openbuild lookup "2012 Ontario Building Code"
```

In Python, call `run("lookup", {"query": "pluming permit", "municipality": "Toronto"})`.
The first example returns the Toronto contact page and asks for building
use and dates. Supply these through `--inputs` to narrow the search.
The same two clocks and start-inclusive, end-exclusive intervals apply
as for [reference status](#check-ontario-reference-status).

- Use short phrases (up to 256 printable characters). The [original
  terms](data/terms.json) cover permit questions, alterations, fees,
  inspections, code editions and electrical authorities. Use the exact
  [municipality](docs/fees.md#find-the-right-questions) for local links.
  Choose `Toronto`, `Mississauga`, `Brampton`, `Vaughan`, `Markham`,
  `Richmond Hill`, `Oakville`, `Burlington`, `Pickering`, `Ajax`, `Whitby`
  or `Oshawa`. A city in the query must
  agree with the municipality field and cannot supply it. Only explicit
  `building_use` values `house` and `commercial` select use-specific guides.
- Read `status`, `questions` and up to three ordered `matches`. A `matched`
  topic identifies links only. Each citation has its own evidence status.
  Future evidence and known event mismatches are excluded. Verified metadata
  ranks first and stale checks or reviews last, with ties in topic order.
  Missing dates stay unknown. Check all questions with the authority.
- `clarify` and `unknown` return no matches. Separate national publication
  dates from Ontario adoption and historical identity from project eligibility.
  A recognized CSA request returns `restricted_lookup`, no matches, a dated
  publisher locator when available and questions. It omits the input echo.
  Never supply documents or standards text. There is no standards search,
  document index, network request or compliance assessment.

## JSON contract

The test-only `fixture` operation echoes one finite, dimensionless JSON number.
In Python, use the same ID and inputs.

```python
import openbuild_ontario as ob

response = ob.run("fixture", {"value": 1.23456})
assert response["error"] is None
assert response["result"] == {"value": 1.23456}
```

With `--json`, stdout contains one deterministic JSON object. The schema
version is independent of the package version. For the example above, the
response (formatted here for readability) is

```json
{
  "schema_version": 1,
  "operation": "fixture",
  "inputs": {"value": 1.23456},
  "result": {"value": 1.23456},
  "units": {"value": "1"},
  "assumptions": ["Dimensionless test value."],
  "provenance": {"source": "fixture", "version": "1"},
  "warnings": [],
  "error": null
}
```

Use `inputs` to replay a calculation. Each operation defines its result precision.
`units` maps quantity names to labels (`1` means dimensionless). Numeric
precision for this probe is Python's JSON integer and float precision. Only
the text display rounds to two places (`1.23`). JSON keys must be unique.
NaN and infinities are invalid.

Success exits 0. Try `openbuild unknown --json` for an exit of 1. Failures
keep the same keys, set `result` to null, clear input and metadata fields,
and supply `error.code` and `error.message`. Branch on the code. The initial
codes are `unknown_operation`, `invalid_inputs`, `invalid_arguments` (empty
operation ID if argument parsing failed) and `invalid_result`. Without
`--json`, errors go to stderr.

## Build and verify

From the repository root, use `uv lock` and commit `uv.lock` when changing
dependencies. [Provision Chromium](#verify-the-browser-bundle) once before
the full suite. To verify a checkout and build both an sdist and a wheel, run

```sh
uv lock --check
uv sync --locked --extra mcp
uv run --locked --extra mcp pytest -q
uv build
```

The MCP extra enables the installed stdio tests. The suite uses up to six
local pytest-xdist workers to run independent tests concurrently. Add
`-n 0` for a single process, especially for focused runs or live output
with `-s`. Each CLI invocation still starts the installed executable.
Pytest reports the ten slowest phases by default. Use `--durations=20`
for a longer list or `-n 0 --durations=0 --durations-min=0` to profile
every setup, call and teardown without contention between workers.

After provisioning, repeat with `UV_OFFLINE=1`. With a single wheel in
`dist/`, check the installed package outside the checkout on a POSIX shell.

```sh
tmp=$(mktemp -d)
uv venv --offline "$tmp/venv"
uv pip install --offline --python "$tmp/venv/bin/python" dist/*.whl
(
  cd "$tmp" || exit 1
  unset PYTHONPATH
  . venv/bin/activate
  python -c 'import openbuild_ontario as ob; print(ob.__file__)'
  openbuild --version
  python -m openbuild_ontario --version
  openbuild unknown --json
)
```

Expect an import under the temporary environment, matching versions and
a final `unknown_operation` response with exit 1.

For a fresh [locator diagnostic](benchmarks/locator_lab/README.md#reproduce),
use a separate clean checkout at `80d408c574a83914448fe55eb8f26e62e1915056`.
The run checks the original README and lock file. Archived evidence still
replays on the current checkout.

## Adding operations and tests

1. Implement a handler taking the stable ID and an inputs object. Validate
   fields, normalize units and return a versioned `results.Envelope` or
   `results.failure`. Record assumptions, source or formula version and
   warnings. Register it once in `_OPERATIONS` in
   `src/openbuild_ontario/__init__.py`. All interfaces dispatch through `run`.
2. Map named CLI arguments to the same inputs in `cli.py` and add a text
   renderer for the result. Keep `--inputs` available for JSON fixture replay.
   See [lookup](#find-an-authority-offline) for an example.

3. Keep test operations private with `public=False`. The public list is
   `operations()`. Local MCP tools use `operations(mcp_only=True)`.
   Set `mcp=True` only after reviewing a public, bounded, read-only operation
   with input and output limits, no network, shell or arbitrary file access.
   Add a closed input schema and description in `mcp_schemas.py`, then
   include success and domain-error fixtures in `tests/test_mcp.py`. Check
   the installed server with `uv run --locked --extra mcp pytest -q`.
4. Add a JSON array in `tests/fixtures/<group>.json` following
   [contract.json](tests/fixtures/contract.json). Each case has `operation`,
   `inputs`, expected `units`, absolute numeric `tolerance` (0 for exact)
   and either an independently derived `expected` result object or an `error`
   code. Include successes and failures. Keep invalid JSON outside fixture files.
5. Add `tests/test_<group>.py` and replay each case twice through Python and
   the `installed_cli` pytest fixture from `tests/conftest.py`. Pass individual
   arguments, e.g. `installed_cli("unknown", "--json")`. Check exit status,
   streams, full envelope parity and display precision. Run the new file with
   `uv run --locked --extra mcp pytest -q -n 0 tests/test_<group>.py`, then
   the [full suite](#build-and-verify).
