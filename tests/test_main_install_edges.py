# =============================================================================
# HYDRA-UMC-UPDATER - tests/test_main_install_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The command line of `install` and `update` when GitHub cannot be reached, when the project is unknown or in the wrong state, and the choice of the
interface by `main()`. Discovery and the installer are stand-ins: no network, no git."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pytest

from hydra_umc_updater import main as main_module
from hydra_umc_updater.detect import LocalDiscovery, LocalStatus
from hydra_umc_updater.github_client import RemoteDiscovery, RemoteStatus
from hydra_umc_updater.install import InstallResult
from hydra_umc_updater.registry import ProjectEntry
from hydra_umc_updater.version_parse import Version


def entry(name: str = "HYDRA-UMC-DEMO", note: str = "") -> ProjectEntry:
    return ProjectEntry(name=name, stack="python", version_file="pyproject.toml", pattern="", note=note)


def local(root: Path, *entries: ProjectEntry) -> LocalDiscovery:
    return LocalDiscovery(projects=tuple(LocalStatus(entry=e, path=root / e.name, installed=True, version=Version(0, 1, 0)) for e in entries), errors=())


def remote(*entries: ProjectEntry) -> RemoteDiscovery:
    return RemoteDiscovery(projects=tuple(RemoteStatus(entry=e, version=Version(0, 2, 0)) for e in entries), errors=())


@pytest.fixture()
def stubs(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    state = {"local": local(tmp_path), "remote": remote(), "results": [InstallResult(True, "done")], "calls": [], "signed": True}
    monkeypatch.setattr(main_module, "discover_workspace", lambda root: state["local"])

    def discover(**kwargs):
        if isinstance(state["remote"], Exception):
            raise state["remote"]
        return state["remote"]

    monkeypatch.setattr(main_module, "discover_remote_projects", discover)
    monkeypatch.setattr(main_module, "default_etag_cache", lambda: None)
    monkeypatch.setattr(main_module, "signature_required", lambda: state["signed"])

    def fake_install(chosen, root, build=True):
        state["calls"].append((chosen.name, Path(root), build))
        return state["results"]

    monkeypatch.setattr(main_module, "install_or_update", fake_install)
    return state


def args(project: str, tmp_path: Path, *, no_build: bool = False) -> argparse.Namespace:
    return argparse.Namespace(project=project, workspace=str(tmp_path), no_build=no_build)


def test_an_install_when_github_is_unreachable_says_so_and_fails(stubs, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    stubs["remote"] = RuntimeError("offline")
    assert main_module.cmd_install(args("HYDRA-UMC-DEMO", tmp_path)) == 1
    assert "Unable to discover GitHub projects: offline" in capsys.readouterr().err
    assert stubs["calls"] == []


def test_an_unknown_project_is_named_and_nothing_is_installed(stubs, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main_module.cmd_install(args("NOT-A-PROJECT", tmp_path)) == 1
    err = capsys.readouterr().err
    assert "Unknown ecosystem project: 'NOT-A-PROJECT'" in err and "hydra-umc.project.json" in err
    assert stubs["calls"] == []


def test_an_update_of_a_project_that_is_not_installed_asks_for_install(stubs, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    stubs["local"] = local(tmp_path, entry())  # known to the workspace scan but its folder is not there
    assert main_module.cmd_update(args("HYDRA-UMC-DEMO", tmp_path)) == 1
    assert "use `install`, not `update`" in capsys.readouterr().err
    assert stubs["calls"] == []


def test_an_install_over_an_existing_folder_asks_for_update(stubs, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    stubs["remote"] = remote(entry())
    (tmp_path / "HYDRA-UMC-DEMO").mkdir()
    assert main_module.cmd_install(args("HYDRA-UMC-DEMO", tmp_path)) == 1
    assert "use `update`, not `install`" in capsys.readouterr().err
    assert stubs["calls"] == []


def test_an_update_never_asks_github_when_the_workspace_knows_the_project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, stubs) -> None:
    (tmp_path / "HYDRA-UMC-DEMO").mkdir()
    stubs["local"] = local(tmp_path, entry())
    stubs["remote"] = RuntimeError("must not be called")
    assert main_module.cmd_update(args("HYDRA-UMC-DEMO", tmp_path)) == 0
    assert stubs["calls"] == [("HYDRA-UMC-DEMO", tmp_path.resolve(), True)]


def test_the_note_the_missing_signature_warning_and_every_result_are_printed(stubs, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    stubs["remote"] = remote(entry(note="needs the CAN dongle"))
    stubs["signed"] = False
    stubs["results"] = [InstallResult(True, "cloned"), InstallResult(False, "the build failed")]
    assert main_module.cmd_install(args("HYDRA-UMC-DEMO", tmp_path, no_build=True)) == 1
    out, err = capsys.readouterr()
    assert "Note: needs the CAN dongle" in out and "Installing HYDRA-UMC-DEMO" in out
    assert "OK  cloned" in out and "FAIL the build failed" in out
    assert "commit signatures are NOT being checked" in err
    assert stubs["calls"] == [("HYDRA-UMC-DEMO", tmp_path.resolve(), False)]


def test_a_required_signature_prints_no_warning_and_all_ok_returns_zero(stubs, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    stubs["remote"] = remote(entry())
    assert main_module.cmd_install(args("HYDRA-UMC-DEMO", tmp_path)) == 0
    assert capsys.readouterr().err == ""


def test_the_train_entries_prefer_the_local_checkout_and_fill_the_rest_from_github(stubs, tmp_path: Path) -> None:
    mine, theirs = entry("HYDRA-UMC-A", note="local"), entry("HYDRA-UMC-A", note="remote")
    stubs["local"] = local(tmp_path, mine)
    stubs["remote"] = remote(theirs, entry("HYDRA-UMC-B"))
    found = main_module._train_entries(tmp_path, ["HYDRA-UMC-A", "HYDRA-UMC-B", "HYDRA-UMC-GONE"])
    assert sorted(found) == ["HYDRA-UMC-A", "HYDRA-UMC-B"] and found["HYDRA-UMC-A"].note == "local"


def test_a_train_that_needs_only_local_projects_never_asks_github(stubs, tmp_path: Path) -> None:
    stubs["local"] = local(tmp_path, entry("HYDRA-UMC-A"))
    stubs["remote"] = RuntimeError("must not be called")
    assert list(main_module._train_entries(tmp_path, ["HYDRA-UMC-A"])) == ["HYDRA-UMC-A"]


def test_a_train_with_github_down_warns_and_keeps_what_it_has(stubs, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    stubs["local"] = local(tmp_path, entry("HYDRA-UMC-A"))
    stubs["remote"] = RuntimeError("rate limited")
    found = main_module._train_entries(tmp_path, ["HYDRA-UMC-A", "HYDRA-UMC-B"])
    assert list(found) == ["HYDRA-UMC-A"]
    assert "WARNING: GitHub discovery unavailable: rate limited" in capsys.readouterr().err


# --------------------------------------------------------------------------- main(): which interface starts


def test_without_a_command_the_help_is_printed_and_it_succeeds(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(sys, "argv", ["hydra-umc-updater", "--cli"])
    assert main_module.main() == 0
    assert "usage:" in capsys.readouterr().out


def test_the_command_line_runs_the_chosen_command_and_returns_its_code(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[list[str]] = []

    def fake_parser():
        class Parser:
            def parse_args(self, argv):
                seen.append(argv)
                return argparse.Namespace(command="x", func=lambda parsed: 7)

        return Parser()

    monkeypatch.setattr(main_module, "build_parser", fake_parser)
    monkeypatch.setattr(sys, "argv", ["hydra-umc-updater", "--cli", "status", "--json"])
    assert main_module.main() == 7
    assert seen == [["status", "--json"]]


def test_with_no_graphical_interface_the_user_is_told_what_to_do(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    package = main_module.__package__
    # an import of a module that is None in sys.modules raises ImportError, exactly as when the library is missing
    monkeypatch.setitem(sys.modules, f"{package}.qt_gui", None)
    monkeypatch.setitem(sys.modules, f"{package}.gui", None)
    monkeypatch.setattr(sys, "argv", ["hydra-umc-updater", "no-such-command-needs-parser"])
    with pytest.raises(SystemExit):  # the argument parser refuses an unknown command after the message
        main_module.main()
    err = capsys.readouterr().err
    assert "The Qt Quick GUI is not installed and tkinter is unavailable" in err
    assert "--cli" in err


def test_without_qt_the_tkinter_shell_starts_with_a_notice(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    import types

    package = main_module.__package__
    started: list[Path] = []
    fake = types.ModuleType(f"{package}.gui")
    fake.launch_gui = lambda root: started.append(root) or 3  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, f"{package}.qt_gui", None)
    monkeypatch.setitem(sys.modules, f"{package}.gui", fake)
    monkeypatch.setattr(main_module, "_workspace_from_gui_arguments", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["hydra-umc-updater"])
    assert main_module.main() == 3
    assert started == [tmp_path]
    assert "starting the legacy Tkinter fallback" in capsys.readouterr().err


def test_with_qt_available_it_is_launched_with_the_workspace_of_the_arguments(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    import types

    package = main_module.__package__
    started: list[Path] = []
    fake = types.ModuleType(f"{package}.qt_gui")
    fake.launch_qt_gui = lambda root: started.append(root) or 5  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, f"{package}.qt_gui", fake)
    monkeypatch.setattr(main_module, "_workspace_from_gui_arguments", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["hydra-umc-updater"])
    assert main_module.main() == 5 and started == [tmp_path]
