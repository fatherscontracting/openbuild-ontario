#!/usr/bin/env bash
# Run in a disposable clean checkout. No release credentials or uploads.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -e dist || -e .venv ]]; then
  echo "Use a fresh checkout with no dist or .venv directory." >&2
  exit 1
fi
uv sync --locked --python 3.15.3 --no-install-project
uv build --no-create-gitignore --python .venv/bin/python
# Resolve the extra from the wheel's own metadata using the locked runtime versions.
uv export --locked --extra mcp --no-dev --no-emit-project > .venv/mcp-constraints.txt
wheel=(dist/*.whl)
uv pip install --python .venv/bin/python --constraints .venv/mcp-constraints.txt \
  "${wheel[0]}[mcp]"
uv pip check --python .venv/bin/python
.venv/bin/python -B - <<'PY'
import sys
from pathlib import Path
import mcp
import openbuild_ontario
from scripts.check_release import ROOT, inspect_python

assert Path(openbuild_ontario.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())
inspect_python(ROOT / "dist", ROOT)
PY
.venv/bin/python -m benchmarks.report --check
.venv/bin/python -m pytest -q tests/test_release.py tests/test_contract.py tests/test_mcp.py
.venv/bin/python - <<'PY'
from hashlib import sha256
from pathlib import Path
from scripts.check_release import WHEEL, SDIST

for name in (WHEEL, SDIST):
    print(sha256((Path("dist") / name).read_bytes()).hexdigest(), name)
PY
