# =============================================================================
# HYDRA-UMC-UPDATER - tests/test_rollback_windows_and_commands.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The rollback command, the question before a change, the broken manifests in `status --json`, a `.venv` that fails and what the window says."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pytest

from hydra_umc_updater import install, main as main_module, qt_gui, release_channel, settings
from hydra_umc_updater.detect import LocalDiscovery, LocalStatus
from hydra_umc_updater.install import InstallResult, clone_or_pull
from test_install import _promotable_update, entry as install_entry
from test_main_install_edges import args, entry, local, remote, stubs  # noqa: F401  (stubs is a fixture used by name)
from test_qt_bridge_headless import _bridge, _wait_until, qt_app  # noqa: F401  (qt_app is a fixture used by name)


def _installed(root: Path, name: str, text: str) -> Path:
    (root / name).mkdir()
    (root / name / "version.txt").write_text(text, encoding="utf-8")
    return root / name


def _rollback(root: Path, *, yes: bool = True) -> int:
    return main_module.cmd_rollback(argparse.Namespace(project="DEMO", workspace=str(root), yes=yes))


def test_the_rollback_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    monkeypatch.setattr(install, "_carry_over_local_data", lambda old, new: None)
    assert _rollback(tmp_path) == 1
    assert "no backup" in capsys.readouterr().out
    _installed(tmp_path, "DEMO", "2")
    _installed(tmp_path, "DEMO.backup-aaaaaaaa", "1")
    monkeypatch.setattr("builtins.input", lambda question: "n")
    assert _rollback(tmp_path, yes=False) == 1
    assert (tmp_path / "DEMO" / "version.txt").read_text(encoding="utf-8") == "2"
    assert _rollback(tmp_path) == 0
    assert (tmp_path / "DEMO" / "version.txt").read_text(encoding="utf-8") == "1"


def test_the_rollback_command_waits_for_no_other_operation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    class Busy:
        def __init__(self, root: Path) -> None:
            pass

        def acquire(self) -> None:
            raise main_module.WorkspaceBusyError("another install or update is already running")

    monkeypatch.setattr(main_module, "WorkspaceLock", Busy)
    assert _rollback(tmp_path) == 1
    assert "already running" in capsys.readouterr().err


def test_a_carry_over_failure_stops_a_rollback(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def fail(old: Path, new: Path) -> None:
        raise install.CarryOverError("cannot copy data.db")

    monkeypatch.setattr(install, "_carry_over_local_data", fail)
    _installed(tmp_path, "DEMO", "2")
    _installed(tmp_path, "DEMO.backup-aaaaaaaa", "1")
    result = install.rollback_project(tmp_path, "DEMO")
    assert not result.ok and "nothing was changed" in result.message
    assert (tmp_path / "DEMO" / "version.txt").read_text(encoding="utf-8") == "2"


def test_a_no_to_the_question_installs_nothing(stubs, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    asked: list[str] = []
    monkeypatch.setattr("builtins.input", lambda question: asked.append(question) or "n")
    stubs["local"] = local(tmp_path, entry())
    stubs["remote"] = remote(entry())
    (tmp_path / "HYDRA-UMC-DEMO").mkdir()
    question = args("HYDRA-UMC-DEMO", tmp_path)
    question.yes = False
    assert main_module.cmd_update(question) == 1
    assert stubs["calls"] == [] and "Update HYDRA-UMC-DEMO 0.1.0" in asked[0]


def test_status_json_names_the_broken_manifests(stubs, capsys: pytest.CaptureFixture) -> None:  # noqa: F811
    stubs["local"] = LocalDiscovery(projects=(), errors=("HYDRA-UMC-BROKEN: invalid manifest",))
    main_module.cmd_status(argparse.Namespace(workspace=None, json=True, offline=True))
    assert json.loads(capsys.readouterr().out)["errors"] == ["HYDRA-UMC-BROKEN: invalid manifest"]


def test_a_failed_venv_puts_the_previous_installation_back(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(install.RECREATE_VENV_ENV, raising=False)
    monkeypatch.setenv(install.ROLLBACK_ON_UNHEALTHY_ENV, "1")
    monkeypatch.setattr(install, "_python_for_venv", lambda: None)
    checkout = _promotable_update(tmp_path, venv_marker=True)
    result = clone_or_pull(install_entry(), tmp_path)
    assert not result.ok and "was put back" in result.message
    assert (checkout / ".venv" / "old-marker.txt").is_file()
    assert install.list_unhealthy(tmp_path)


def test_the_window_says_what_it_could_not_do(qt_app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    bridge = _bridge(qt_app, tmp_path, monkeypatch)
    bridge.noteCloseRefused()
    monkeypatch.setattr(settings, "save_workspace_root", lambda root: False)
    bridge.setWorkspaceUrl(tmp_path.as_uri())
    bridge.refresh(True)
    bridge._start_operation(False)
    bridge._finish_operation(False, [InstallResult(False, "A: no network"), InstallResult(False, "B: build failed")])
    shown = "\n".join(bridge._activity)
    assert "A: no network" in shown and "B: build failed" in shown
    assert str(settings.SETTINGS_PATH) in shown


def test_the_release_query_keeps_the_token_out_of_a_redirect(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list = []
    monkeypatch.setenv("GITHUB_TOKEN", "t0ken")
    monkeypatch.setattr(release_channel.github_client, "_urlopen_with_retries", lambda request, **kwargs: seen.append(request) or b"[]")
    assert release_channel.fetch_json("https://api.github.com/repos/o/r/releases") == []
    assert seen[0].unredirected_hdrs["Authorization"] == "Bearer t0ken" and "Authorization" not in seen[0].headers


def test_a_settings_write_that_fails_leaves_no_temporary_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def full(source: object, target: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(settings, "SETTINGS_PATH", tmp_path / "settings.json")
    monkeypatch.setattr(settings.os, "replace", full)
    assert settings.save_workspace_root(tmp_path) is False
    assert list(tmp_path.glob("*.tmp")) == [] and not (tmp_path / "settings.json").exists()


def test_prune_reports_backups_and_rolled_back_versions(tmp_path: Path, capsys: pytest.CaptureFixture) -> None:
    _installed(tmp_path, "DEMO.backup-aaaaaaaa", "1")
    _installed(tmp_path, "DEMO.unhealthy-bbbbbbbb", "2")
    assert main_module.cmd_prune_backups(argparse.Namespace(workspace=str(tmp_path), keep=0, dry_run=False)) == 0
    assert "2" in capsys.readouterr().out and list(tmp_path.glob("DEMO.*")) == []


def test_a_batch_names_each_project_that_failed(qt_app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    bridge = _bridge(qt_app, tmp_path, monkeypatch)
    names = ("HYDRA-UMC-A", "HYDRA-UMC-B", "HYDRA-UMC-C")
    bridge._locals = [LocalStatus(entry=entry(name), path=tmp_path / name, installed=False, version=None) for name in names]
    monkeypatch.setattr(bridge, "refresh", lambda offline: None)

    def fake(chosen, root, build=True, progress=None):
        progress("preflight", "checking")
        if chosen.name.endswith("C"):
            raise OSError("disk gone")
        return [InstallResult(chosen.name.endswith("A"), "done" if chosen.name.endswith("A") else "build failed", "line one\nline two")]

    monkeypatch.setattr(qt_gui, "install_or_update", fake)
    assert bridge.batchNames("install") == list(names) and "HYDRA-UMC-B" in bridge.batchPreview("install")
    assert bridge.batchNames("something") == []
    bridge.performBatch("install", True, list(names))
    assert _wait_until(qt_app, lambda: not bridge.busy)
    shown = "\n".join(bridge._activity)
    assert "HYDRA-UMC-B: build failed" in shown and "HYDRA-UMC-C: OSError: disk gone" in shown


def test_one_action_hands_back_a_result_even_when_it_breaks(qt_app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    bridge = _bridge(qt_app, tmp_path, monkeypatch)
    bridge._locals = [LocalStatus(entry=entry("HYDRA-UMC-A"), path=tmp_path / "HYDRA-UMC-A", installed=False, version=None)]
    bridge._selected = "HYDRA-UMC-A"
    monkeypatch.setattr(bridge, "refresh", lambda offline: None)

    def broken(chosen, root, build=True, progress=None):
        progress("preflight", "checking")
        raise OSError("disk gone")

    monkeypatch.setattr(qt_gui, "install_or_update", broken)
    bridge.performSelected("install", True)
    assert _wait_until(qt_app, lambda: not bridge.busy)
    assert "OSError: disk gone" in "\n".join(bridge._activity)
