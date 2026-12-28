# Use OpenBuild with a local MCP host

From the checkout, run `uv sync --locked --extra mcp` once. Provisioning can
download dependencies. Point your host at the **absolute path** to
`.venv/bin/openbuild-mcp` (Windows uses `.venv\Scripts\openbuild-mcp.exe`).
For example, a host supporting `mcpServers` can use this configuration after
you replace the path.

```json
{
  "mcpServers": {
    "openbuild": {
      "command": "/absolute/path/to/.venv/bin/openbuild-mcp",
      "args": [],
      "env": {"PYTHONDONTWRITEBYTECODE": "1"}
    }
  }
}
```

The process uses stdin and stdout only for MCP. Closing stdin ends the
session. Use the environment setting above to suppress Python bytecode
cache writes. No running service, keys, network or writable project folder
are needed. The host can log or transmit your inputs and the returned
envelopes to its provider. Check its permissions and use synthetic values
before sharing project details.

## Choose a tool

Call `tools/list` after the [initialization exchange](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle).
The server offers revision `2025-11-25` only. It implements ping and tools,
with one request processed at a time. The list comes from
`operations(mcp_only=True)`. Each tool takes the Python [inputs object](../README.md)
directly as its arguments.

| Reviewed tools | What they can do |
| --- | --- |
| `convert` | Convert compatible units from an explicit measurement. |
| `slab`, `footing`, `cylinder`, `combined_pour`, `bags` | Calculate volume, allowance and order rounding from supplied dimensions or yields. |
| `wall_area`, `drywall`, `paint`, `tile`, `flooring`, `trim` | Apply supplied openings, coverage and package sizes. |
| `room_schedule` | List [zone areas, counts and grouped floor finishes](../README.md#commercial-room-schedules). Missing counts stay unknown. |
| `board_feet`, `member_count`, `cut_list`, `roof_area` | Use [actual dimensions, spacing, stock and slope](../README.md#carpentry-and-roof-geometry). No engineering recommendations. |
| `flow`, `slope`, `pressure` | Solve constant flow, measure slope or convert pressure units. |
| `power`, `energy`, `energy_cost`, `voltage_drop` | Use supplied electrical magnitudes, elapsed time, flat rates or total DC loop resistance. |
| `thermal_resistance`, `airflow`, `conduction`, `insulation` | Convert units, calculate signed steady heat flow for one assembly or count packs. |
| `cost_estimate`, `markup_margin`, `compare_quotes` | Use supplied rates, prices and scopes. Keep unpriced gaps visible. |
| `area_fee`, `route_project`, `lookup`, `snapshot_status` | Apply generic fee arithmetic or read fixed packaged metadata for questions, dated links and refusals. |

See [trade calculations](../README.md#trade-calculations) for fields,
units, signs and exclusions. Supply only the measured inputs. Adding
`request` to a valid trade call returns an explicit design refusal with
`isError` and no calculation. Each scalar input is at most 128 characters.
Insulation accepts at most 100 openings and returns a single pack count.

For `room_schedule`, send 1–20 objects in `zones` with `id`, `use` and
`area`. Keep zone and finish labels within 32 characters. Supply optional
`fixed_seats` as positive integers and `plumbing_fixtures` as nonnegative
integers. A fractional count fails the whole schedule with `isError`.
Keep separate and grouped orders distinct. A design `request` returns
an explicit refusal and no schedule. Ask for use review.

The registry excludes the private fixture, imports and standards search.
There is no shell, file or URL tool. Do not send paths, documents or
restricted material. Keep the [rights](rights.md) and [safety](safety.md)
gates in effect. Preserve questions, dates, source status, refusals and
assumptions when displaying results. Estimates never establish approval,
design adequacy or an official invoice.

For example, send this single line after initialization.

```json
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"convert","arguments":{"measurement":"10 ft","to":"m"}}}
```

Read `result.structuredContent` for the full v1 envelope. The same envelope
is JSON in `result.content[0].text`. Here the value is `3.048` m. Asking
for `1 ft` to `ft2` sets `isError` and returns `error.code` of
`dimension_mismatch` inside the envelope. A successful call can still
report stale evidence, a refusal or a withheld value.

## Limits and checks

Each UTF-8 JSON line including its newline may contain up to 64 KiB.
Use unique keys and finite numbers that round-trip through Python JSON.
Use decimal strings for exact money. The advertised schemas bound fields,
including measurements (128 characters), queries (256), scopes for routing
(32 items), bid lines and measurement lists (100 each). For `cut_list`,
limit each length to 32 characters and repeat each requested piece explicitly.
At most 100 boards are returned. Preserve the exact fractions and stock unit
when displaying pieces, kerf losses and offcuts. Numeric fields
are limited to magnitude 10²⁰ before domain checks. The adapter caps the
encoded envelope at 128 KiB and the whole response at 512 KiB. It uses the
[Python SDK](https://github.com/modelcontextprotocol/python-sdk) models
with a bounded reader so it can discard oversized lines before validation.

Invalid JSON (`-32700`), oversized requests or invalid session state
(`-32600`), unknown methods (`-32601`) and unknown tools or invalid
parameters (`-32602`) produce JSON-RPC errors outside the envelope.
Use a client timeout and close stdin on completion.

```sh
UV_OFFLINE=1 uv run --locked --extra mcp pytest -q tests/test_mcp.py
```

The independent line client checks the installed command, list and calls,
error recovery and clean shutdown with a 20-second subprocess timeout.
The core suite runs the registry check without the extra. The four stdio
tests require the extra. When adding tools, extend the schema inventory and
fixture groups and ensure every approval has both successful and failing
wire replays.

A separate Node.js 24.22.3 client using `@modelcontextprotocol/sdk` 1.32.3
negotiated `2025-11-25`, listed 19 tools and reproduced the two conversion
outcomes above with Python MCP 1.30.0. This checks that stdio client only.
It establishes no desktop integration, directory listing or model behaviour.
