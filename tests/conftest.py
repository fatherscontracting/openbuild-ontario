"""Shared runner for the console script installed in the test environment."""

import os
from pathlib import Path
import subprocess
import sysconfig

import pytest


@pytest.fixture
def installed_cli(tmp_path):
    executable = Path(sysconfig.get_path("scripts")) / (
        "openbuild.exe" if os.name == "nt" else "openbuild"
    )
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)

    def invoke(*args):
        return subprocess.run(
            [executable, *args], cwd=tmp_path, env=env, capture_output=True,
            text=True, timeout=10,
        )

    return invoke
