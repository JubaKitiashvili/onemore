"""The CLI must run on the oldest Python we promise: 3.9 (stock macOS)."""
import shutil
import subprocess
from pathlib import Path

import pytest

CLI = Path(__file__).parent.parent / "scripts" / "search.py"


def _python39_interpreters():
    found = []
    for cand in ("/usr/bin/python3", "python3.9"):
        exe = cand if cand.startswith("/") and Path(cand).exists() else shutil.which(cand)
        if not exe:
            continue
        probe = subprocess.run(
            [exe, "-c", "import sys; print(sys.version_info[0], sys.version_info[1])"],
            capture_output=True, text=True,
        )
        if probe.returncode == 0 and probe.stdout.split() == ["3", "9"]:
            found.append(exe)
    return found


PY39 = _python39_interpreters()


@pytest.mark.skipif(not PY39, reason="no Python 3.9 interpreter available to test against")
@pytest.mark.parametrize("python", PY39)
def test_cli_search_runs_on_python_39(python):
    result = subprocess.run(
        [python, str(CLI), "button", "-n", "1"], capture_output=True, text=True
    )
    assert result.returncode == 0, result.stderr
    assert "Query   : button" in result.stdout
