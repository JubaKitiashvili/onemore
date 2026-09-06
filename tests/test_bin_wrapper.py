"""Tests for bin/onemore.js — the npm entry point.

These run the real Node wrapper as a subprocess, the way an `npm i -g` user
would, and need `node` on PATH.
"""
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).parent.parent
WRAPPER = REPO / "bin" / "onemore.js"
NODE = shutil.which("node")

pytestmark = pytest.mark.skipif(NODE is None, reason="node not on PATH")


def run_wrapper(*args, cwd=None, env=None):
    """Run `node bin/onemore.js <args>`. Returns CompletedProcess."""
    return subprocess.run(
        [NODE, str(WRAPPER), *args],
        capture_output=True,
        text=True,
        cwd=cwd,
        env=env,
    )


def fake_bin(tmp_path, python_version=None):
    """Build an env whose PATH holds only node — plus, optionally, a fake
    python3 that answers `--version` with the given version string."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "node").symlink_to(NODE)
    if python_version:
        fake = bin_dir / "python3"
        fake.write_text(f'#!/bin/sh\necho "Python {python_version}"\n')
        fake.chmod(0o755)
    return {"PATH": str(bin_dir), "HOME": str(tmp_path)}


class TestArgumentForwarding:
    def test_multiword_query_is_forwarded_as_one_argument(self):
        result = run_wrapper("button hover", "-n", "1")
        assert result.returncode == 0, result.stderr
        assert "Query   : button hover" in result.stdout

    def test_shell_metacharacters_are_not_evaluated(self):
        payload = "$(echo INJECTED_MARKER >&2)"
        result = run_wrapper(payload, "-n", "1")
        assert "INJECTED_MARKER" not in result.stderr
        assert payload in result.stdout


class TestWorkingDirectory:
    @pytest.fixture(autouse=True)
    def _no_stray_export_in_repo(self):
        stray = REPO / "apple-tokens.json"
        stray.unlink(missing_ok=True)
        yield
        stray.unlink(missing_ok=True)

    def test_relative_output_resolves_against_callers_cwd(self, tmp_path):
        result = run_wrapper("export", "--format", "json", cwd=tmp_path)
        assert result.returncode == 0, result.stderr
        assert (tmp_path / "apple-tokens.json").exists()
        assert not (REPO / "apple-tokens.json").exists()


class TestExitCodes:
    def test_python_error_exit_code_propagates(self):
        result = run_wrapper("--definitely-not-a-flag")
        assert result.returncode != 0


class TestPythonResolution:
    def test_missing_python_gives_actionable_error(self, tmp_path):
        result = run_wrapper("button", env=fake_bin(tmp_path))
        assert result.returncode != 0
        assert "Python 3.9" in result.stderr

    def test_too_old_python_gives_actionable_error(self, tmp_path):
        result = run_wrapper("button", env=fake_bin(tmp_path, python_version="3.8.2"))
        assert result.returncode != 0
        assert "Python 3.9" in result.stderr
        assert "3.8" in result.stderr
