# =============================================================================
# HYDRA-UMC-UPDATER - Cuts, damaged files and what must survive an update
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
from __future__ import annotations

import json
import locale
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from hydra_umc_updater import deploy_plan, evidence, evidence_export, i18n, install, main, settings, train, update_manifest
from hydra_umc_updater.project_manifest import ManifestValidationError, parse_manifest
from test_deploy_plan import _plan, scene  # noqa: F401
from test_project_manifest import valid_manifest
from test_train import AAA, SDK, item, make_train
from train_helpers import git


def test_a_new_field_of_a_manifest_is_ignored_and_a_misspelled_one_is_not() -> None:
    data = {**valid_manifest(), "colour_of_the_box": "red"}
    assert parse_manifest(json.dumps(data)).name == data["name"]
    with pytest.raises(ManifestValidationError):
        parse_manifest(json.dumps(data), strict=True)
    with pytest.raises(ManifestValidationError):
        parse_manifest(json.dumps({**valid_manifest(), "depend_on": []}))


def test_a_cut_line_of_the_journal_does_not_hide_the_other_attempts(tmp_path: Path) -> None:
    folder = tmp_path / evidence.EVIDENCE_DIRECTORY
    folder.mkdir()
    message = "first\u2028second"
    good = json.dumps({"message": message}, ensure_ascii=False)
    (folder / evidence.EVIDENCE_FILE).write_text(good + "\n{\"mess", encoding="utf-8")
    assert evidence.read_attempts(tmp_path) == [{"message": message}]
    assert evidence_export._read_lines(folder / evidence.EVIDENCE_FILE)[0] == good
    evidence.record_attempt(tmp_path, project="HYDRA-UMC-A", before={}, after={}, ok=True, message="after the cut")
    assert [a["message"] for a in evidence.read_attempts(tmp_path)] == [message, "after the cut"]


def test_the_long_windows_name_of_a_locale_picks_its_language(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "get_saved_lang", lambda: None)
    monkeypatch.setattr(locale, "getlocale", lambda *a: ("Spanish_Spain", "1252"))
    assert i18n.resolve_initial_lang() == "es"
    monkeypatch.setattr(locale, "getlocale", lambda *a: ("German_Germany", "1252"))
    assert i18n.resolve_initial_lang() == "de"


def test_a_failed_git_log_is_not_taken_as_no_local_commits(tmp_path: Path) -> None:
    assert install._local_only_commits(tmp_path) is None


def test_the_time_limit_of_a_build_reaches_its_grandchildren(tmp_path: Path) -> None:
    proof = tmp_path / "proof"
    grandchild = f"import time,pathlib; time.sleep(4); pathlib.Path({str(proof)!r}).write_text('x')"
    child = f"import subprocess,sys,time; subprocess.Popen([sys.executable, '-c', {grandchild!r}]); time.sleep(30)"
    started = time.monotonic()
    result = install._run([sys.executable, "-c", child], cwd=tmp_path, capture_output=True, timeout=1)
    assert result.returncode == 124
    time.sleep(max(0.0, 6 - (time.monotonic() - started)))
    assert not proof.exists()


def test_the_new_venv_gets_the_project_of_its_pyproject(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    old, new = tmp_path / "old", tmp_path / "new"
    (old / ".venv").mkdir(parents=True)
    new.mkdir()
    (new / "pyproject.toml").write_text('[project]\nname = "x"\n', encoding="utf-8")
    commands: list[list[str]] = []

    def fake(cmd, cwd, **kwargs):
        commands.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(install, "_run", fake)
    assert install.recreate_venv(new, old).ok
    assert commands[-1][1:] == ["-m", "pip", "install", "-e", "."]


def test_a_build_does_not_receive_the_access_token(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "not-a-real-token")
    monkeypatch.setenv("GH_TOKEN", "not-a-real-token")
    code = "import os; print(os.environ.get('GITHUB_TOKEN'), os.environ.get('GH_TOKEN'))"
    assert install._run([sys.executable, "-c", code], cwd=tmp_path, capture_output=True).stdout.split() == ["None", "None"]


def test_a_first_installation_cut_before_its_build_ended_is_set_aside(tmp_path: Path) -> None:
    (tmp_path / "HYDRA-UMC-AAA").mkdir()
    (tmp_path / "HYDRA-UMC-AAA" / "half").write_text("x", encoding="utf-8")
    marker = install._first_install_marker(tmp_path, "HYDRA-UMC-AAA")
    marker.write_text("HYDRA-UMC-AAA", encoding="utf-8")
    assert install.recover_interrupted_promotions(tmp_path)
    assert not (tmp_path / "HYDRA-UMC-AAA").exists() and not marker.exists()
    (aside,) = tmp_path.glob(".HYDRA-UMC-AAA.incomplete-*")
    assert (aside / "half").exists()


def _checkout(path: Path) -> None:
    path.mkdir(parents=True)
    git("init", "-q", cwd=path)
    (path / ".gitignore").write_text("dist/\nmodels\n", encoding="utf-8")


def test_local_files_under_dist_are_carried_to_the_new_checkout(tmp_path: Path) -> None:
    old, new = tmp_path / "old", tmp_path / "new"
    _checkout(old)
    new.mkdir()
    (old / "dist").mkdir()
    (old / "dist" / "signed.bin").write_bytes(b"kept")
    install._carry_over_local_data(old, new)
    assert (new / "dist" / "signed.bin").read_bytes() == b"kept"


@pytest.mark.skipif(os.name != "nt", reason="directory junctions are a Windows thing")
def test_a_junction_is_remade_and_its_data_is_not_copied(tmp_path: Path) -> None:
    old, new, data = tmp_path / "old", tmp_path / "new", tmp_path / "data"
    _checkout(old)
    new.mkdir()
    data.mkdir()
    (data / "big").write_bytes(b"1")
    subprocess.run(["cmd", "/c", "mklink", "/J", str(old / "models"), str(data)], check=True, capture_output=True)
    install._carry_over_local_data(old, new)
    assert install._is_junction(new / "models")
    os.rmdir(new / "models")
    os.rmdir(old / "models")


def test_a_deployment_stops_on_a_checkout_with_unsigned_changes(scene, monkeypatch: pytest.MonkeyPatch) -> None:  # noqa: F811
    workspace, _ = scene
    monkeypatch.setenv(install.OS_DEPLOY_ENV, "1")
    plan = _plan(scene)
    (workspace / "HYDRA-UMC-A" / ".git").mkdir()
    monkeypatch.setattr(install, "_tracked_dirty_paths", lambda path: ["main.py"])
    calls: list[str] = []
    outcome = deploy_plan.apply_plan(plan, workspace, confirmed=True, deploy=lambda p: calls.append(p) or install.OsDeployOutcome("deployed", "ok"))
    assert outcome.ok is False and calls == [] and "main.py" in outcome.messages[-1]


def test_a_retried_train_keeps_the_state_of_before_the_first_try(world) -> None:
    sdk, aaa = world.make(SDK, "0.3.0"), world.make(AAA, "1.0.0")
    entries = world.entries(SDK, AAA)
    for entry in entries.values():
        assert all(r.ok for r in install.install_or_update(entry, world.workspace))
    sdk.publish("0.4.0")
    aaa.publish("1.1.0", build_ok=False, depends_on=(SDK,))
    target = make_train([item(sdk, "0.4.0"), item(aaa, "1.1.0", depends_on=[SDK])])
    for _ in range(2):
        outcome = train.apply_train(train.plan_train(target, world.workspace), world.workspace, entries)
        assert not outcome.ok
    previous = train.load_previous(world.workspace)
    assert previous is not None
    assert previous.by_name()[SDK].commit == sdk.commits["0.3.0"]


def test_a_text_that_cannot_be_encoded_is_a_malformed_manifest(monkeypatch: pytest.MonkeyPatch) -> None:
    from test_update_manifest import GOOD, NOW, VECTORS, moment

    keys = update_manifest.keys_from_json(json.dumps(VECTORS["keys"]))

    def surrogate(manifest):
        return "\ud800".encode("utf-8")

    monkeypatch.setattr(update_manifest, "canonical_message", surrogate)
    verdict = update_manifest.verify_manifest(GOOD, keys, moment(NOW), require_asymmetric_signature=True)
    assert (verdict.accepted, verdict.code) == (False, "malformed")


def test_status_says_which_local_manifest_could_not_be_read(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "HYDRA-UMC-BROKEN").mkdir()
    (tmp_path / "HYDRA-UMC-BROKEN" / "hydra-umc.project.json").write_text("{", encoding="utf-8")
    args = main.build_parser().parse_args(["status", "--offline", "--json", "--workspace", str(tmp_path)])
    args.func(args)
    captured = capsys.readouterr()
    assert "HYDRA-UMC-BROKEN" in captured.err
    json.loads(captured.out)


def test_the_launchers_run_the_sources_without_a_virtual_environment() -> None:
    root = Path(__file__).resolve().parents[1]
    assert 'PYTHONPATH="$PWD/src' in (root / "run.sh").read_text(encoding="utf-8")
    assert '"PYTHONPATH=%~dp0src' in (root / "run.bat").read_text(encoding="utf-8")
