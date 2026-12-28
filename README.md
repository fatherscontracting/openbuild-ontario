# OpenBuild Ontario

An offline Python library and command line for construction tools. This first
version supports a version check and a test fixture. It has no estimators yet.

## Try it locally

Use Python 3.11 or later and uv (verified with 0.14.0). Initial provisioning
may download Python, build tools and development dependencies. The installed
wheel uses only the standard library and needs no network or account.

```sh
uv sync --locked
uv run --locked openbuild --version
uv run --locked python -m openbuild_ontario --version
uv run --locked openbuild fixture --inputs '{"value":1.23456}' --json
uv run --locked openbuild fixture --inputs '{"value":1.23456}'
```

The test-only `fixture` operation echoes one finite, dimensionless JSON number.
In Python, use the same ID and inputs.

```python
import openbuild_ontario as ob

response = ob.run("fixture", {"value": 1.23456})
assert response["error"] is None
assert response["result"] == {"value": 1.23456}
```

## JSON contract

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

Use normalized `inputs` and unrounded `result` fields for further work.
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
dependencies. To verify an existing checkout and build both an sdist and a
wheel, run

```sh
uv lock --check
uv sync --locked
uv run --locked pytest -q tests/test_contract.py
uv build
```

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

## Adding operations and tests

1. Implement a handler taking the stable ID and an inputs object. Validate
   fields, normalize units and return a versioned `results.Envelope` or
   `results.failure`. Record assumptions, source or formula version and
   warnings. Register it once in `_OPERATIONS` in
   `src/openbuild_ontario/__init__.py`. Both interfaces dispatch through `run`.
2. Map named CLI arguments to the same inputs in `cli.py` and add a text
   renderer for the result. Keep `--inputs` available for JSON fixture replay.
   The following IDs and command spellings are reserved for future work.

   ```sh
   openbuild convert "5 ft 3 1/2 in" --to mm --json
   openbuild slab --length "20 ft" --width "12 ft" --thickness "4 in" --waste-percent 10 --json
   openbuild lookup "pluming permit" --municipality Toronto --json
   ```

3. Keep test operations private with `public=False`. The public list is
   `operations()`. Future local MCP tools must use `operations(mcp_only=True)`.
   Set `mcp=True` only after reviewing a public, bounded, read-only operation
   with input and output limits, no network, shell or arbitrary file access.
   No tools are exposed yet.
4. Add a JSON array in `tests/fixtures/<group>.json` following
   [contract.json](tests/fixtures/contract.json). Each case has `operation`,
   `inputs`, expected `units`, absolute numeric `tolerance` (0 for exact)
   and either an independently derived `expected` result object or an `error`
   code. Include successes and failures. Keep invalid JSON outside fixture files.
5. Add `tests/test_<group>.py` and replay each case twice through Python and
   the `installed_cli` pytest fixture from `tests/conftest.py`. Pass individual
   arguments, e.g. `installed_cli("unknown", "--json")`. Check exit status,
   streams, full envelope parity and display precision. Run the new file with
   `uv run --locked pytest -q tests/test_<group>.py`, then the full suite with
   `uv run --locked pytest -q`.
