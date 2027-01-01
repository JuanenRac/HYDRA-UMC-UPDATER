# =============================================================================
# HYDRA-UMC-UPDATER - What the window runs, and small edges of the tools
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
from __future__ import annotations

import re
import subprocess
import sys
import urllib.error
from email.message import Message
from pathlib import Path

import pytest

from hydra_umc_updater import evidence, github_client

ROOT = Path(__file__).resolve().parents[1]


def test_the_confirmation_keeps_the_list_it_showed_and_the_notes_follow_the_selection() -> None:
    qml = (ROOT / "src/hydra_umc_updater/qml/Main.qml").read_text(encoding="utf-8")
    window = (ROOT / "src/hydra_umc_updater/qt_gui.py").read_text(encoding="utf-8")
    assert "performBatch(confirmDialog.action, skipBuild.checked, confirmDialog.names)" in qml
    assert "onAboutToShow" in qml and "backend.selectedNotes()" not in qml
    assert re.search(r"@Property\(str, notify=selectionChanged\)\s+def selectedNotes", window)


def test_a_very_long_retry_after_is_not_slept_on() -> None:
    def error(seconds: str) -> urllib.error.HTTPError:
        headers = Message()
        headers["Retry-After"] = seconds
        return urllib.error.HTTPError("https://example.invalid", 429, "slow down", headers, None)

    assert github_client._retry_after_seconds(error("5")) == 5
    assert github_client._retry_after_seconds(error("36000")) is None


def test_git_is_run_without_a_console_window(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[dict] = []

    def fake(cmd, **kwargs):
        seen.append(kwargs)
        return subprocess.CompletedProcess(cmd, 1, "", "")

    monkeypatch.setattr(evidence.subprocess, "run", fake)
    evidence.installed_state(tmp_path)
    assert seen and seen[0]["creationflags"] == getattr(subprocess, "CREATE_NO_WINDOW", 0)


def test_the_validator_compares_three_numbers_of_a_package_json() -> None:
    sys.path.insert(0, str(ROOT / "tools"))
    try:
        import validate_project_manifests as validator
    finally:
        sys.path.remove(str(ROOT / "tools"))
    assert validator._same_version("0.8.4", "0.8.4.0", "package.json")
    assert not validator._same_version("0.8.4", "0.8.5.0", "package.json")
    assert not validator._same_version("0.8.4", "0.8.4.0", "pyproject.toml")
