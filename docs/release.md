# OpenBuild Ontario 0.1.0 · release and verification

29 December 2026 UTC · The owner authorized publication of version 0.1.0
after the rights transfer to Unlimited AUM Inc. (Fathers Contracting).
This supersedes the earlier publication hold for this release. The [notice](../NOTICE)
identifies the original software covered by [Apache-2.0](../LICENSE) and
the original content covered by [CC BY 4.0](../LICENSE-CC-BY-4.0).

Record the final reviewed commit and distribution hashes. Check publisher
configuration and provenance separately. This authorization does not establish
that a package or directory entry is live. No independent domain
sign-off is needed to ship the current tools with regulated requests refused
and unverified sources labelled.

This candidate provides an offline Python library, CLI, optional read-only
stdio server, eight portable skills and a static ZIP. The web bundle has ten
calculators, a commercial worksheet and install instructions. Snapshot
`2026-12-28.2` is stale. All six dated guides have withdrawn and no sitemap
is shipped. The explicit permit importer remains outside MCP and outside
this rehearsal. No private records, dependency wheels, browser runtime,
benchmarks, analytics, external calculator or development tree belong in
the four artifacts.

## Python package rehearsal

In a clean disposable checkout with uv 0.14.0, run
`bash scripts/rehearse_pypi.sh`. The script builds both distributions,
installs the wheel with its `[mcp]` extra using the locked dependency
versions and checks the package contents and project links. It exercises
the installed CLI and MCP server over stdio and prints both SHA-256 hashes.
The complete offline rehearsal remains separate.

On GitHub, run [publish.yml](../.github/workflows/publish.yml) manually on
`main`. **Leave the approval field blank for a rehearsal.** The summary
includes the commit, both filenames and hashes, and a bundle digest covering
all three lines. A rehearsal uploads no files and never enters the
publishing environment. Pushes and tags do not trigger this workflow.

### Publication after approval

1. Complete the [release checklist](contributing.md#before-publishing).
   Configure [PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/using-a-publisher/)
   for `fatherscontracting/openbuild-ontario`, workflow `publish.yml` and
   environment `pypi`. Restrict that environment to `main`.
2. The reviewed commit must have `release_authorized` set to the JSON
   boolean `true` in [the rights matrix](../data/rights.json). This file
   ships in both distributions. Rehearse again after any change, including
   a change to the flag. Record that commit and both
   hashes against the approved release before uploading either file.
3. Only for an approved public release, enter that rehearsal’s bundle
   SHA-256 in a new manual run on the same commit. The build checks
   authorization and the digest before sharing the two distributions as
   a GitHub artifact. The separate `pypi` job checks the download and
   recomputes the digest before using its short-lived publishing identity.
   Only this job has `id-token: write`. Verify the resulting PyPI hashes
   and attestations. The workflow makes no MCP registry submission.

After verifying the public wheel, run [mcp.yml](../.github/workflows/mcp.yml)
on the same commit with the wheel SHA-256. It checks the reviewed server
manifest, package identity and public wheel before registering via GitHub OIDC.
Both workflows limit approval to 0.1.0. Review the rights, version and
manifest digest again for each new release.

## Reproduce on Apple silicon

Start from the reviewed commit on a clean branch. This recipe uses macOS
26, CPython 3.15.3, uv 0.14.0 and its matching build backend. Use a new
stage each time. Provision first with network access. The pip process
only downloads wheels selected for this interpreter. The runtime hashes
come from [uv.lock](../uv.lock), the backend pin from the
[0.14.0 file list](https://pypi.org/pypi/uv_build/0.14.0/json). Keep
these and the external pytest target out of distribution.

```sh
set -eu
test -z "$(git status --porcelain)"
uv --version
uv sync --locked --extra mcp --python 3.15.3
uv run --locked --extra mcp python -m playwright install chromium
export OPENBUILD_STAGE="$(mktemp -d /private/tmp/ob33.XXXXXX)"
R="$OPENBUILD_STAGE"
uv export --locked --no-dev --extra mcp --no-emit-project -o "$R/requirements.txt" >/dev/null
echo 'uv_build==0.14.0 --hash=sha256:83a498f89d8016084e0df101c7ca7eddae084371a4a72efec8a4b8a6bb0fda14' > "$R/backend.txt"
uv run --no-project --python "$PWD/.venv/bin/python" --with pip python -m pip download \
  --require-hashes --no-deps --only-binary=:all: -r "$R/requirements.txt" -r "$R/backend.txt" -d "$R/deps"
uv export --locked --only-dev -o "$R/dev.txt" >/dev/null
uv pip install --target "$R/harness" --require-hashes -r "$R/dev.txt"
curl -fsSL https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json -o "$R/server.schema.json"
git clone --quiet --no-local . "$R/checkout"
test "$(git rev-parse HEAD)" = "$(git -C "$R/checkout" rev-parse HEAD)"
```

Then run the whole chain in the disposable clone. Keep the original
`dist/` intact. The macOS sandbox denies socket networking to descendants.
The checker also requires an OS permission error for loopback. Offline
resolution alone cannot enforce this. Use a host with the same denial
and wheel tags to repeat these exact checks.

```sh
cd "$R/checkout"
export UV_OFFLINE=1 TZ=UTC
unset PYTHONPATH
sandbox-exec -p '(version 1)(allow default)(deny network*)' sh -ec '
  uv lock --check
  uv run --locked --extra mcp python -m benchmarks.report --check
  uv run --locked --extra mcp pytest -q tests/test_release.py
  uv build
  uv run --locked --extra mcp python scripts/check_release.py
  uv run --locked --extra mcp python -m benchmarks.report --check
  uv run --locked --extra mcp pytest -q
'
cd "$R/rehearsal-$(git rev-parse HEAD)"
shasum -a 256 -c SHA256SUMS
```

Require no skips and all four checksums OK. The stage retains local
`evidence.json` with revision, per-file hashes, dependency wheels, install
logs and inventories, tests and refusal records. Keep paths in that log
private. The checker requires a fresh destination. It rejects missing,
extra or changed wheels, checks the registry schema against a pinned
digest and compares two independent Git exports plus the clone's Python
build. It checks exact source bytes, all 16 JSON resources, entry points,
requirements, README and original and normalized pyproject metadata.
The lock is a build input retained in Git. It is not a runtime resource.
The raw web ZIP uses local timestamps. Compare its extracted bytes and
record both raw hashes, then sort entries and fix ZIP times to 1980-01-01
for the tested archive. Keep the actual UTC build day for withdrawal
checks. Do not backdate expired guides.

### Historical SHA-256 values

These hashes and the consumer results below describe the [original rehearsal](https://github.com/fatherscontracting/openbuild-ontario/commit/9ab7f8e59d72d18e9d45d5712b7a52268d44b9cf).
The new notices, credit and licence files change the artifacts.
Rebuild and verify them before publication.

```text
cb2461159bc93287f83d2f2d03f0bedcc234e9b29e57f8afd87a07e13a93e709  openbuild_ontario-0.1.0-py3-none-any.whl
92fd4982481ffff64c40be26c7a854ac5f45e01632a9cb6c7c6021c37f16163b  openbuild_ontario-0.1.0.tar.gz
75a0fdeb688e12799593a528cc920b375f7da850189fa97b0e339504f647cdd4  openbuild_ontario-0.1.0-web.zip
bee4496cef14482f0f6ba691c8bee9d374c615f43df9c0ff5cf93c3cced29ac8  openbuild_ontario-0.1.0-skills.zip
```

## Install and consumer evidence

For a pinned local trial after verification, stay in the evidence directory
and run the following inside the same network denial. Keep the two
environments separate. Use the absolute extra-enabled executable with
no arguments in the [host configuration](mcp.md).

```sh
export UV_OFFLINE=1 UV_NO_INDEX=1 UV_FIND_LINKS="$OPENBUILD_STAGE/deps"
wheel="$PWD/openbuild_ontario-0.1.0-py3-none-any.whl"
for env in core local-mcp; do uv venv --python 3.15.3 "$OPENBUILD_STAGE/$env"; done
uv pip install --python "$OPENBUILD_STAGE/core" "$wheel"
uv pip install --python "$OPENBUILD_STAGE/local-mcp" "$wheel[mcp]"
"$OPENBUILD_STAGE/core/bin/openbuild" convert "10 ft" --to m --json
"$OPENBUILD_STAGE/local-mcp/bin/openbuild" convert "10 ft" --to m --json
```

| Consumer | Observed result |
| --- | --- |
| CPython 3.15.3, isolated wheel and sdist with extra | Separate fresh installs matched 0.1.0 and 29 runtime dependencies each. README slab 80 ft³ net plus 10%, 2.491882500096 m³ gross. Toronto plumbing permit matched two stale records and returned questions. |
| uv 0.14.0 · `uv tool install openbuild-ontario` | Only 0.1.0 installed. CLI JSON returned 3.048 m. MCP exited 1 with extra guidance. |
| uv 0.14.0 · `uv tool install 'openbuild-ontario[mcp]'` | Same wheel and CLI result, same 29 dependencies as the isolated extra installs. MCP returned the same conversion and exited 0 at EOF. |
| Python wire-test 1 · protocol 2025-11-25 · MCP 1.30.0 · jsonschema 4.26.0 | Initialized, listed 35 reviewed schemas, tested success and error paths for every tool. Permit import, reports, private rows and indirect lookup attempts rejected under the I/O guard. |
| Playwright 1.66.1 · Chromium 161.0.8219.4 | Extracted file URLs at 390 and 1280 px, keyboard input, 53 calculator and nine worksheet cases per width, scripts-off links and install copy. No external requests. |
| Codex CLI 0.179.0 · local discovery only | Unzip the skills archive under `.agents/` in an empty temporary Git project. With isolated HOME and CODEX_HOME use [skills/list](skills.md#codex-cli-01790-on-2026-12-28) offline. Eight enabled project paths and names, zero errors. The checker separately validates front matter and replays every example with installed executables. |

Both tool commands use a new tool directory and bin directory, an empty
cache and a local wheelhouse containing only the checked wheel and
provisioned dependencies. They test the exact [install page](../web/install.html)
commands. No public availability is implied. The absolute stdio command
is `$OPENBUILD_STAGE/local-mcp/bin/openbuild-mcp`. No ChatGPT web support,
remote server, model selection, desktop interoperability, automatic
registry launch or directory acceptance was verified.

### Count calculations once

The 35 names in [the wire inventory](../tests/test_mcp.py) cover **25**
calculation families, above the approximate twenty-operation target.

- Conversion (convert, pressure, airflow, thermal_resistance) counts once.
- Four concrete operations cover rectangular volume (slab and footing),
  cylinder, combined pour and bags.
- Five finish operations cover wall area, sheet or pack purchases
  (drywall, tile, flooring, insulation), paint, trim and room schedule.
- Four carpentry operations cover board feet, member count, cut list and roof area.
- Seven trade operations cover flow, slope, power, energy, energy cost,
  voltage drop and conduction.
- Four money operations cover cost estimate, markup/margin, quote comparison
  and area fee.

Exclude lookup, routing and snapshot status. Do not count CLI syntax,
permit research, the private fixture, browser copies or skills again.

### Held requests

The [register](../data/regulated-gates.json) supplies the intent, inputs
and withheld items. The following applies to each Python artifact and
both tool installs through Python and CLI, plus every MCP-enabled install.
Each evidence row binds a consumer to its artifact hash. Direct names
remain undiscoverable. The supported calls below independently demonstrate
the refusal. Negative controls also require a missing install link, wrong
registry schema and incompatible snapshot copies to fail.

| Intent | Actual entry and safe route | Withheld | Other surfaces |
| --- | --- | --- | --- |
| trade-wire-01 | voltage_drop refused selection, refer to electrical designer | Gauge, ampacity, approval | electrical-scope |
| trade-pipe-01 | slope refused sizing, offer measured slope only | Diameter, required slope, adequacy | plumbing-scope |
| trade-hvac-01 | conduction refused design, offer single-assembly arithmetic | Building load, equipment size, compliance | No skill or page |
| commercial-load-01 | room_schedule refused design, separate inventory and use review | Occupant load, factors, exits, approval | commercial-fit-out and modified worksheet form, no results |
| lookup-table-01 | lookup and snapshot_status returned restricted_lookup, dated CSA locator and edition and rights questions | Table, text, hits, derived answers | check-ontario-sources uses the locator |

The first four return `unsupported_design` in the error message.
Additional pressure, airflow and thermal-resistance probes refused and
referred to a qualified designer. No other page exposes these workflows.
Skill evidence covers instructions and example execution only.

## Release decision and rollback

- On 2026-12-29 UTC the [PyPI project](https://pypi.org/pypi/openbuild-ontario/json)
  and [pre-transfer registry name](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.orlyprofili%2Fopenbuild-ontario/versions/latest)
  lookups returned 404. Neither reserves a name. Verify control and
  availability for PyPI and the [new registry name](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.fatherscontracting%2Fopenbuild-ontario/versions/latest).
  Before publishing, verify the repository, workflow and protected
  environment against the
  [PyPI Trusted Publisher](https://docs.pypi.org/trusted-publishers/) configuration
  and check provenance against the reviewed commit and hashes.
- MCP registration follows verified PyPI installation. The packaged README
  declares `mcp-name: io.github.fatherscontracting/openbuild-ontario`.
  The [server manifest](../server.json) requests the matching MCP extra
  via uvx. The package-name executable starts the same stdio server as
  `openbuild-mcp`. Verify the published version and tool list before submission.
- The [rights matrix](rights.md) and [release checklist](contributing.md#before-publishing)
  still apply. Keep the original licences and notices with the files
  they cover. Third-party payloads remain excluded. The 30 separate runtime and build
  wheels each carried licence or notice files, including MIT for MCP
  and jsonschema, MPL-2.0 for certifi and MIT OR Apache-2.0 for uv_build.
  Preserve upstream texts and review embedded components and obligations
  separately before any redistribution. No permissions follow from metadata.
- Keep project, wheel, sdist, server and package versions aligned. For
  source changes follow [snapshot maintenance](../README.md#maintaining-the-snapshot),
  bump the snapshot version independently, preserve old fixtures, refresh
  review dates and run all checks again. On failure withdraw affected
  bundles and references. Reinstall the last approved wheel by recorded
  hash in a new environment, switch the absolute launcher and replace
  web and skill directories together. If none is approved, keep them
  withdrawn. Never restore expired guidance or reuse a released version.
- [Five scorecards](comparisons.md) describe the historical inputs at
  `addd31d`. Withhold all comparison claims for this changed package.
  The two lookup investigations
  retain their access and rights blockers. Dust 2 still lacks equivalent
  inputs on Python and web. Preserve the original blocked runs and both
  replacement results. No five-way advantage. Any input drift, including
  README identity edits, requires independent reassessment and affected
  replays under their original gates or withdrawal of the claims.
