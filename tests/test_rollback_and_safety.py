# =============================================================================
# HYDRA-UMC-UPDATER - tests/test_rollback_and_safety.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Going back to a backup, asking before an install, signer fingerprints, disk space, the token and redirects, and the settings that cannot be saved."""
from __future__ import annotations

import os
import time
from collections import namedtuple
from pathlib import Path

import pytest

from hydra_umc_updater import github_client, install, main as main_module, settings

Usage = namedtuple("Usage", "total used free")


def _folder(path: Path, text: str, age_s: float = 0) -> Path:
    path.mkdir()
    (path / "version.txt").write_text(text, encoding="utf-8")
    stamp = time.time() - age_s
    os.utime(path, (stamp, stamp))
    return path


def test_rollback_puts_the_newest_backup_back_and_keeps_the_one_in_use(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    carried: list[tuple[Path, Path]] = []
    monkeypatch.setattr(install, "_carry_over_local_data", lambda old, new: carried.append((old, new)))
    _folder(tmp_path / "DEMO", "3")
    _folder(tmp_path / "DEMO.backup-aaaaaaaa", "1", age_s=200)
    _folder(tmp_path / "DEMO.backup-bbbbbbbb", "2", age_s=100)
    result = install.rollback_project(tmp_path, "DEMO")
    assert result.ok, result.message
    assert (tmp_path / "DEMO" / "version.txt").read_text(encoding="utf-8") == "2"
    backups = install.list_backups(tmp_path)["DEMO"]
    assert (backups[0] / "version.txt").read_text(encoding="utf-8") == "3"  # the one that was in use is now the newest backup
    assert carried == [(tmp_path / "DEMO", tmp_path / "DEMO.backup-bbbbbbbb")]


def test_rollback_without_a_backup_changes_nothing(tmp_path: Path) -> None:
    _folder(tmp_path / "DEMO", "1")
    assert not install.rollback_project(tmp_path, "DEMO").ok
    assert (tmp_path / "DEMO" / "version.txt").exists()


def test_prune_also_removes_the_versions_that_were_rolled_back(tmp_path: Path) -> None:
    _folder(tmp_path / "DEMO.unhealthy-cccccccc", "x")
    assert install.list_unhealthy(tmp_path)
    assert [p.name for p in install.prune_backups(tmp_path, keep=0)] == ["DEMO.unhealthy-cccccccc"]


def test_a_full_disk_stops_an_update_before_it_starts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    project = _folder(tmp_path / "DEMO", "1")
    monkeypatch.setattr(install.shutil, "disk_usage", lambda path: Usage(0, 0, 10 * 1024 * 1024))
    assert "not enough free space" in str(install.disk_shortage(project, tmp_path))
    monkeypatch.setenv(install.MIN_FREE_MB_ENV, "0")
    assert install.disk_shortage(project, tmp_path) is None


def test_only_a_listed_signer_is_accepted_when_fingerprints_are_given(monkeypatch: pytest.MonkeyPatch) -> None:
    ssh = 'Good "git" signature for me with ED25519 key SHA256:abcDEF+/1'
    assert install._signer_allowed(ssh)
    monkeypatch.setenv(install.SIGNER_FINGERPRINTS_ENV, "SHA256:abcDEF+/1, 0123ABCD")
    assert install._signer_allowed(ssh)
    assert install._signer_allowed("[GNUPG:] VALIDSIG 0123ABCD 2026-01-01 0 0 4 0 1 10 00 0123ABCD")
    assert not install._signer_allowed('Good "git" signature for x with ED25519 key SHA256:other')
    assert not install._signer_allowed("")


@pytest.mark.parametrize(("answer", "expected"), [("y", True), ("YES", True), ("", False), ("n", False)])
def test_the_question_before_a_change(monkeypatch: pytest.MonkeyPatch, answer: str, expected: bool) -> None:
    monkeypatch.setattr("builtins.input", lambda question: answer)
    assert main_module._confirmed("Install?") is expected


def test_no_input_is_a_no(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture) -> None:
    def closed(question: str) -> str:
        raise EOFError

    monkeypatch.setattr("builtins.input", closed)
    assert main_module._confirmed("Install?") is False
    assert "--yes" in capsys.readouterr().err


def test_install_update_and_rollback_take_yes() -> None:
    parser = main_module.build_parser()
    for command in ("install", "update", "rollback"):
        assert parser.parse_args([command, "X"]).yes is False
        assert parser.parse_args([command, "X", "--yes"]).yes is True


def test_the_token_is_not_repeated_after_a_redirect() -> None:
    request = github_client.api_request("https://api.github.com/x", {"Authorization": "Bearer t", "Accept": "a"})
    assert "Authorization" not in request.headers
    assert request.unredirected_hdrs["Authorization"] == "Bearer t"


def test_settings_that_cannot_be_saved_say_so(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    damaged = tmp_path / "settings.json"
    damaged.write_text("{broken", encoding="utf-8")
    monkeypatch.setattr(settings, "SETTINGS_PATH", damaged)
    assert settings.save_settings(lang="es") is False
    assert damaged.read_text(encoding="utf-8") == "{broken"
    damaged.unlink()
    assert settings.save_settings(lang="es") is True
    assert [p.name for p in tmp_path.iterdir()] == ["settings.json"]
