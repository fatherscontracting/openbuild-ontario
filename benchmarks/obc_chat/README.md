# Ontario Building Code Chat

**Blocked · 0/6 pairs** on 2026-12-29 UTC. OpenAI is on the query path
even with password login. No verified keyless, zero-model equivalent.
[Follow-up #38](https://github.com/fatherscontracting/openbuild-ontario/issues/38)
requires that path plus lawful corpus and vector access. Keep this pin
blocked pending a reviewed amendment. [Canadian](../canadian/README.md)
has an independent verdict.

## Source evidence

At [b18f876](https://github.com/kmaurinjones/Ontario-Building-Code-Chat/tree/b18f87604e3b8798958916d18f3d4f461067fdf1)
the MIT software licence credits Kai Maurin-Jones (2025). No separate
corpus or vector permission was established. README lines 62–88 and
app.py lines 176–184 identify a static [historical 332/12 v25 link](https://www.ontario.ca/laws/regulation/120332/v25).
This cannot establish current coverage or a per-answer citation.

* README specifies Python ≥3.8. requirements.txt includes unpinned
  openai and streamlit, chromadb 0.3.29 and pydantic ≥1.10,<2.
  No reproducible offline model is specified.
* app.py:28–100 gates the app. The password path uses the configured
  key. The custom key path calls the model listing service. The UI
  accepts a prompt at line 396, expands at 287, can display retrieved
  sections at 323 and streams an answer at 349–360.
* src/query_expander.py:71 and src/chat.py:158 request chat completions
  (gpt-4o-mini). src/database.py:112 calls the embedding generator
  (src/embeddings.py:35). Local storage does not eliminate these calls.
  No app launch, credentials, corpus retrieval or model request.
  Response citations, payloads and retrieval quality remain unmeasured.

## Run record

Clean adapter commit `0ee96265a6d5f1aebc13d00ef84351f6c37d212e`,
02:40 UTC, macOS 26.7.3 arm64, Git 2.98.0 (system Git 2.54.0 in
the verifier), uv 0.14.0, CPython 3.15.3. The [four planned prompts](runs/2026-12-29-0ee9626/plan.jsonl)
cover archive, paraphrase, collision and fiction. All IDs in
`peers.obc_chat.cases` are blocked, including two unopened reserved
cases. No setup or case budget consumed by subject runs. No scores,
losses or gains. The [report](runs/2026-12-29-0ee9626/report.json) replayed
with zero pairs. A changed copy failed.

Start with [shared preparation and review rules](../discovery.md).
Provision just the reviewed files in a partial checkout.

```sh
PIN=b18f87604e3b8798958916d18f3d4f461067fdf1
git clone --filter=blob:none --no-checkout --depth 1 --revision="$PIN" https://github.com/kmaurinjones/Ontario-Building-Code-Chat.git "$WORK/chat"
git -C "$WORK/chat" restore --source=HEAD --worktree -- LICENSE README.md app.py requirements.txt src/chat.py src/database.py src/embeddings.py src/query_expander.py
git -C "$WORK/chat" rev-parse HEAD 'HEAD^{tree}'
```

Require the pin above and tree `eead1d316da030697c95c430ad320524da16a303`.
Inspect the cited files. The adapter checks each file against its Git blob.

```sh
export UV_OFFLINE=1
offline -m benchmarks.obc_chat --plan > "$WORK/plan.jsonl"
offline -m benchmarks.obc_chat --report --inputs "$WORK/chat" > "$WORK/report.json"
REPORT=benchmarks/obc_chat/runs/2026-12-29-0ee9626/report.json
RECORDED_SHA256=997f6f16016cfd09e392949c4600e42071c33fbd6c9d8537a9bd3114b281d450
cmp "$WORK/plan.jsonl" "$(dirname "$REPORT")/plan.jsonl"
cmp "$WORK/report.json" "$REPORT"
offline -m benchmarks.ob2.score --report "$REPORT" --sha256 "$RECORDED_SHA256"
```

For any future authorized evaluation use a clean session per original
`chat_input` and inspect only visible per-answer citations and status.
Preserve questions and contradictions. Keep the sidebar separate.
Do not substitute a model, supply a key or simulate an answer.
