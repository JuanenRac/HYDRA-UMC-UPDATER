# =============================================================================
# HYDRA-UMC-UPDATER - tests/test_signature_default.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""With nothing configured, nothing a repository brings is run unless the maintainer signed it: the commit itself, or a signed
version train that names it. Switching the check off has to be said in so many words."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from hydra_umc_updater import install, settings, train, train_signing
from hydra_umc_updater.install import install_or_update

NAME = "HYDRA-UMC-DEMO"


@pytest.fixture
def untouched(monkeypatch: pytest.MonkeyPatch) -> None:
    """A machine where nobody configured the check."""
    monkeypatch.delenv(install.REQUIRE_SIGNED_ENV, raising=False)


def test_the_check_is_on_with_nothing_configured(untouched) -> None:
    assert settings.get_require_signed_commits() is True
    assert install.signature_required() is True


@pytest.mark.parametrize("word", ["0", "false", "no", "off", " OFF "])
def test_only_an_explicit_word_or_a_saved_false_switches_it_off(untouched, monkeypatch, word: str) -> None:
    monkeypatch.setenv(install.REQUIRE_SIGNED_ENV, word)
    assert install.signature_required() is False


def test_a_saved_false_switches_it_off_and_a_saved_true_is_not_undone_by_the_environment(untouched, monkeypatch) -> None:
    settings.save_require_signed_commits(False)
    assert install.signature_required() is False
    monkeypatch.setenv(install.REQUIRE_SIGNED_ENV, "1")
    assert install.signature_required() is True
    settings.save_require_signed_commits(True)
    monkeypatch.setenv(install.REQUIRE_SIGNED_ENV, "0")
    assert install.signature_required() is True


def test_a_word_nobody_knows_keeps_it_on(untouched, monkeypatch) -> None:
    monkeypatch.setenv(install.REQUIRE_SIGNED_ENV, "disabled")
    assert install.signature_required() is True


def test_an_unsigned_first_install_runs_nothing_by_default(untouched, world) -> None:
    world.make(NAME, "0.1.0")
    results = install_or_update(world.entries(NAME)[NAME], world.workspace)
    assert [r.ok for r in results] == [False]
    assert "no valid signature" in results[0].message
    assert not (world.workspace / NAME).exists()
    assert not list(world.workspace.rglob("built.txt"))


@pytest.mark.parametrize("build", [True, False])
def test_an_unsigned_update_leaves_the_installation_alone_by_default(world, monkeypatch, build: bool) -> None:
    repo = world.make(NAME, "0.1.0")
    entry = world.entries(NAME)[NAME]
    assert all(r.ok for r in install_or_update(entry, world.workspace))  # installed while the check was off
    repo.publish("0.2.0")
    monkeypatch.delenv(install.REQUIRE_SIGNED_ENV)
    results = install_or_update(entry, world.workspace, build=build)
    assert not all(r.ok for r in results)
    assert "no valid signature" in " ".join(r.message for r in results)
    installed = json.loads((world.workspace / NAME / "hydra-umc.project.json").read_text(encoding="utf-8"))
    assert installed["version"] == "0.1.0"


def _train_for(path: Path, version: str, commit: str) -> None:
    path.write_text(json.dumps({"schema_version": "1.0", "ecosystem": "HYDRA-UMC",
                                "repositories": [{"name": NAME, "version": version, "commit": commit}]}), encoding="utf-8")


def test_a_train_that_is_not_signed_does_not_stand_for_the_signature(untouched, world, monkeypatch, tmp_path) -> None:
    repo = world.make(NAME, "0.1.0")
    train_file = tmp_path / "train.json"
    _train_for(train_file, "0.1.0", repo.commits["0.1.0"])
    monkeypatch.setenv(train_signing.REQUIRE_SIGNED_ENV, "0")
    settings.save_install_from_train(True, str(train_file))
    monkeypatch.setattr(install, "resolve_release_pin", install.resolve_train_pin)
    results = install_or_update(world.entries(NAME)[NAME], world.workspace)
    assert "no valid signature" in " ".join(r.message for r in results)
    assert not (world.workspace / NAME).exists()


def test_a_signed_train_stands_for_the_signature_of_the_commits_it_names(untouched, world, monkeypatch, tmp_path) -> None:
    repo = world.make(NAME, "0.1.0")
    train_file = tmp_path / "train.json"
    _train_for(train_file, "0.1.0", repo.commits["0.1.0"])
    # the cryptography of the signature has its own tests: here the file counts as verified
    monkeypatch.setattr(train_signing, "read_verified", lambda path, _key: Path(path).read_text(encoding="utf-8"))
    assert train.load_signed_train(train_file, "00" * 32).signed is True
    assert train.load_train(train_file).signed is False
    settings.save_install_from_train(True, str(train_file))
    monkeypatch.setattr(install, "resolve_release_pin", install.resolve_train_pin)
    results = install_or_update(world.entries(NAME)[NAME], world.workspace)
    assert all(r.ok for r in results), [r.message for r in results]
    assert (world.workspace / NAME / "built.txt").exists()
