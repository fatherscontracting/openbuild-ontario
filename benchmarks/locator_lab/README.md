# Which Ontario sources can a reader find offline?

This is a public diagnostic for #41. It cannot establish a competitive
win. Keep both [#29 holds](../discovery.md), all prior evidence and
the [review gates](../../docs/contributing.md). No reserved material,
paid calls, credentials, real projects, Chat execution, upstream maps,
vectors, PDF, hosted service or publication.

## Method fixed before engine calls

* Inspect Markdown destinations in the introductory documents at the
  three pins. Check the two e-Laws regulation URLs, historical v25 and
  the Ontario compendium explicitly. Count each edition once. Record
  plain identifiers separately. These destinations were already known.
  A document link says nothing about an answer, current law or live URL
  availability.
* Use all four public development questions from each #29 group in
  manifest order. The group names identify prompt origins only.
  Give each function the untouched query. Inspect the installed
  OpenBuild Python lookup and the actual Canadian 1.3.2 Python
  `BuildingCodeMCP.search_code` with limit 3. No network after setup.
  Run once per query and configuration with a 60 s timeout. Preserve
  all rows, ranks, contrary hits and questions. Never infer a rejection
  from an empty list. Fail on incomplete calls. No tuning or retries.
* To isolate search behaviour, use the peer's `maps_dir` constructor
  with **our own diagnostic index**. Use every provincial source ID
  assigned a topic in OpenBuild's terms file. Give each record all its
  topic names, scope and edition as title and all assigned terms plus
  their words as keywords. Ten IDs including electrical distractors.
  No oracle labels, legal text or per-query changes. Run in ascending
  and descending ID order to expose order-sensitive results. OpenBuild
  uses its normal editorial priorities. Its topic rules already saw
  these prompts. The algorithms have different contracts and indexes.
  These observations cannot measure shipped Canadian map quality.
* Report exact source IDs for edition queries and whether the two
  engines offered hits on contradictory or fictitious labels. Retain
  status and questions only where present. Response byte counts use
  each function's own JSON convention. No transport or size ranking.

The published [wheel](https://pypi.org/project/building-code-mcp/1.3.2/)
declares MIT. The [publisher's explanation](https://github.com/DavidCho1999/Canada_building_code_mcp/blob/5f100594587dbf2d0cdba70c17ca4b34f1a46646/website/src/components/Legal.tsx)
describes coordinates. It supplies no separate Ontario map clearance.
Extract only the verified Python module and MIT notice to temporary
storage. The module is unchanged. No bundled maps are available to
its interpreter. The [Chat pin](../obc_chat/README.md) still needs a
model service. Only check its source identity and README. Codex authored
the fixture and harness using original-code, original-docs and public
identifiers under the [rights matrix](../../docs/rights.md). No third-party
software or dataset is included here.

## Reproduce

On macOS arm64, use a clean lab checkout with uv 0.14.0 and CPython
3.15.3. Set WORK to a fresh absolute temporary directory. Provision
`$WORK/chat` as in [Chat](../obc_chat/README.md) and the release JSON and
wheel in WORK as in [Canadian](../canadian/README.md). Keep the same
WORK for both. From the root, allow 900 seconds per side for setup.

```sh
set -eu
uv sync --locked --extra mcp
PY="$PWD/.venv/bin/python"
uv export --locked --extra mcp --no-dev --no-emit-project --output-file "$WORK/deps.txt" > /dev/null
uv build --wheel --out-dir "$WORK/build"
uv venv --python "$PY" "$WORK/openbuild"
uv venv --python "$PY" "$WORK/engine"
uv pip install --python "$WORK/openbuild/bin/python" --no-deps "$WORK"/build/*.whl
echo 'rapidfuzz==4.0.1 --hash=sha256:e1fcb0b033be6cc25426b9a2d5fe75f917cae18bad3a3f34ea74afbdcbc2cc3b' > "$WORK/fuzzy.txt"
uv pip install --python "$WORK/engine/bin/python" --only-binary :all: --require-hashes -r "$WORK/deps.txt" -r "$WORK/fuzzy.txt"
export UV_OFFLINE=1
/usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' .venv/bin/python -m benchmarks.locator_lab run "$WORK" "$WORK/calls.jsonl"
```

Keep the journal outside Git. The command also creates a self-contained
`calls.jsonl.json` with the same events, inputs, package fingerprint,
document checks and run metadata. Preserve the printed SHA-256 separately.
Use `replay FILE --sha256 DIGEST` to inspect the ordered evidence.
