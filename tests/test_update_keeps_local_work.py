# =============================================================================
# HYDRA-UMC-UPDATER - tests/test_update_keeps_local_work.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""What an update must never do: go back to older code, overwrite or lose local work and data, leave the machine without the
project, or call an unhealthy service a success. Also which signature proves a release."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from hydra_umc_updater import install, settings
from hydra_umc_updater.install import PinSpec, install_or_update

from train_helpers import checkout_head, git

NAME = "HYDRA-UMC-DEMO"


def _installed(world, version: str = "0.1.0"):
    repo = world.make(NAME, version)
    entry = world.entries(NAME)[NAME]
    assert all(r.ok for r in install_or_update(entry, world.workspace))
    return repo, entry, world.workspace / NAME


def _messages(results) -> str:
    return " ".join(r.message for r in results)


def test_an_update_never_goes_back_to_an_older_commit_of_the_same_version(world) -> None:
    repo, entry, path = _installed(world)
    release = repo.commits["0.1.0"]
    (repo.seed / "fix.txt").write_text("fix\n", encoding="utf-8")
    git("add", "fix.txt", cwd=repo.seed)
    git("commit", "-m", "fix", cwd=repo.seed)
    git("push", "origin", "HEAD:main", cwd=repo.seed)
    git("pull", "--ff-only", cwd=path)
    head = checkout_head(world.workspace, NAME)
    results = install_or_update(entry, world.workspace, pin=PinSpec(release, "0.1.0"))
    assert all(r.ok for r in results), _messages(results)
    assert "already ahead" in _messages(results)
    assert checkout_head(world.workspace, NAME) == head and (path / "fix.txt").is_file()


@pytest.mark.parametrize("build", [True, False])
def test_a_local_file_that_the_new_version_brings_is_not_overwritten(world, build: bool) -> None:
    repo, entry, path = _installed(world)
    (path / "config.json").write_text("mine\n", encoding="utf-8")
    (repo.seed / "config.json").write_text("factory\n", encoding="utf-8")
    repo.publish("0.2.0")
    head = checkout_head(world.workspace, NAME)
    results = install_or_update(entry, world.workspace, build=build)
    assert not all(r.ok for r in results)
    assert "config.json" in _messages(results)
    assert (path / "config.json").read_text(encoding="utf-8") == "mine\n"
    assert checkout_head(world.workspace, NAME) == head


def test_data_saved_while_the_new_version_builds_is_kept(world, monkeypatch) -> None:
    repo, entry, path = _installed(world)
    (path / "data").mkdir()
    (path / "data" / "settings.json").write_text("v1", encoding="utf-8")
    repo.publish("0.2.0")
    real = install._run_build_script_at

    def build_while_the_program_saves(where: Path, **kwargs):
        (path / "data" / "settings.json").write_text("v2", encoding="utf-8")
        return real(where, **kwargs)

    monkeypatch.setattr(install, "_run_build_script_at", build_while_the_program_saves)
    results = install_or_update(entry, world.workspace)
    assert all(r.ok for r in results), _messages(results)
    assert (path / "data" / "settings.json").read_text(encoding="utf-8") == "v2"


def test_stashes_local_branches_and_local_configuration_survive_an_update(world) -> None:
    repo, entry, path = _installed(world)
    git("config", "user.name", "Local Person", cwd=path)
    git("config", "user.email", "local@example.invalid", cwd=path)
    git("branch", "my-work", cwd=path)
    (path / "pyproject.toml").write_text("x\n", encoding="utf-8")
    git("add", "pyproject.toml", cwd=path)
    git("stash", cwd=path)
    repo.publish("0.2.0")
    results = install_or_update(entry, world.workspace)
    assert all(r.ok for r in results), _messages(results)
    assert git("stash", "list", cwd=path)
    assert "my-work" in git("branch", "--list", "my-work", cwd=path)
    assert git("config", "--local", "user.name", cwd=path) == "Local Person"
    assert checkout_head(world.workspace, NAME) == repo.head()


def test_a_power_cut_between_the_two_renames_is_healed_without_the_sdk(world, monkeypatch) -> None:
    repo, entry, path = _installed(world)
    (path / "data.txt").write_text("keep", encoding="utf-8")
    repo.publish("0.2.0")
    monkeypatch.setattr(install, "_HAS_DURABLE_JOURNAL", False)
    real = Path.rename

    def cut_after_the_first(self: Path, target):
        if ".update-" in self.name:
            raise SystemExit("power cut")
        return real(self, target)

    monkeypatch.setattr(Path, "rename", cut_after_the_first)
    with pytest.raises(SystemExit):
        install.clone_or_pull(entry, world.workspace)
    assert not path.exists()
    monkeypatch.setattr(Path, "rename", real)
    actions = install.recover_interrupted_promotions(world.workspace)
    assert actions and (path / "data.txt").read_text(encoding="utf-8") == "keep"
    assert not list(world.workspace.glob("*.json.tmp")) and not list(world.workspace.glob(".*-promotion-*.json"))


@pytest.mark.parametrize("rollback", [True, False])
def test_an_unhealthy_service_is_not_a_success_without_the_sdk(world, monkeypatch, rollback: bool) -> None:
    repo, entry, path = _installed(world)
    repo.publish("0.2.0")
    monkeypatch.setattr(install, "_HAS_DURABLE_JOURNAL", False)
    monkeypatch.setattr(install, "_health_check_url_for", lambda _entry: "http://127.0.0.1:1/health")
    monkeypatch.setattr(install, "_check_health_with_retries", lambda url: (False, "no answer"))
    monkeypatch.setenv(install.ROLLBACK_ON_UNHEALTHY_ENV, "1" if rollback else "0")
    before = checkout_head(world.workspace, NAME)
    results = install_or_update(entry, world.workspace)
    assert not all(r.ok for r in results)
    assert "health check" in _messages(results)
    assert (checkout_head(world.workspace, NAME) == before) is rollback


def _ssh_key(folder: Path, name: str) -> Path:
    if shutil.which("ssh-keygen") is None:
        pytest.skip("ssh-keygen is not installed")
    key = folder / name
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", name, "-f", str(key)], check=True, capture_output=True)
    return key


def _signed_release(tmp_path: Path, *, tag_key: str | None, tag_name_inside: str = "v1.0.0") -> tuple[Path, str]:
    """A repository whose commit is signed by the key of a hosting service and whose tag is signed (or not) by `tag_key`."""
    keys = tmp_path / "keys"
    keys.mkdir()
    made = {name: _ssh_key(keys, name) for name in ("hosting", "maintainer")}
    signers = tmp_path / "allowed_signers"
    signers.write_text("m@example.invalid " + made["maintainer"].with_suffix(".pub").read_text(encoding="utf-8"), encoding="utf-8")
    settings.save_settings(allowed_signers_file=str(signers))
    repo = tmp_path / "repo"
    git("init", "-b", "main", str(repo), cwd=tmp_path)
    for key, value in (("user.name", "Sim"), ("user.email", "m@example.invalid"), ("gpg.format", "ssh")):
        git("config", key, value, cwd=repo)
    (repo / "a").write_text("a", encoding="utf-8")
    git("add", "a", cwd=repo)
    git("-c", f"user.signingkey={made['hosting']}", "commit", "-S", "-m", "a", cwd=repo)
    if tag_key is None:
        git("tag", "-a", "-m", "v1.0.0", tag_name_inside, cwd=repo)
    else:
        git("-c", f"user.signingkey={made[tag_key]}", "tag", "-s", "-m", "v1.0.0", tag_name_inside, cwd=repo)
    if tag_name_inside != "v1.0.0":
        git("update-ref", "refs/tags/v1.0.0", git("rev-parse", f"refs/tags/{tag_name_inside}", cwd=repo), cwd=repo)
    return repo, git("rev-parse", "HEAD", cwd=repo)


def test_the_signed_tag_of_the_maintainer_proves_the_release(tmp_path: Path) -> None:
    repo, commit = _signed_release(tmp_path, tag_key="maintainer")
    ok, detail = install.verify_candidate_signature(repo, commit, tag="v1.0.0")
    assert ok, detail
    ok, detail = install.verify_candidate_signature(repo)  # no tag named: the signed tag on the commit counts
    assert ok, detail


@pytest.mark.parametrize("tag_key", [None, "hosting"])
def test_a_tag_that_the_maintainer_did_not_sign_is_refused(tmp_path: Path, tag_key: str | None) -> None:
    repo, commit = _signed_release(tmp_path, tag_key=tag_key)
    ok, _ = install.verify_candidate_signature(repo, commit, tag="v1.0.0")
    assert not ok


def test_a_signed_tag_of_another_name_does_not_stand_for_the_release(tmp_path: Path) -> None:
    repo, commit = _signed_release(tmp_path, tag_key="maintainer", tag_name_inside="v0.9.0")
    ok, detail = install.verify_candidate_signature(repo, commit, tag="v1.0.0")
    assert not ok and "another name" in detail


def _package(tmp_path: Path, version: str, files: dict[str, str]):
    """An unsigned package of HYDRA-UMC-DEMO with `files` and its .sha256 file."""
    import hashlib
    import io
    import json
    import tarfile

    target = tmp_path / f"{NAME}-{version}.tgz"
    with tarfile.open(target, "w:gz") as tar:
        for name, text in {"hydra-umc.project.json": json.dumps({"name": NAME, "version": version}), **files}.items():
            data = text.encode("utf-8")
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    target.with_name(target.name + ".sha256").write_text(f"{hashlib.sha256(target.read_bytes()).hexdigest()}  {target.name}\n", encoding="utf-8")
    return target


def _install(package: Path, workspace: Path):
    from hydra_umc_updater import package_release

    return package_release.install_package(package, workspace, require_signature=False)


def test_installing_a_package_keeps_data_and_refuses_to_lose_an_edit(tmp_path: Path) -> None:
    from hydra_umc_updater.package_release import PackageError

    workspace = tmp_path / "ws"
    workspace.mkdir()
    path = workspace / NAME
    _install(_package(tmp_path, "1.0.0", {"app.py": "one", "config.ini": "factory"}), workspace)
    (path / "data").mkdir()
    (path / "data" / "settings.json").write_text("mine", encoding="utf-8")
    _install(_package(tmp_path, "1.1.0", {"app.py": "two", "config.ini": "factory"}), workspace)
    assert (path / "data" / "settings.json").read_text(encoding="utf-8") == "mine"
    assert (path / "app.py").read_text(encoding="utf-8") == "two"
    (path / "config.ini").write_text("edited", encoding="utf-8")
    with pytest.raises(PackageError, match="config.ini"):
        _install(_package(tmp_path, "1.2.0", {"app.py": "three", "config.ini": "factory"}), workspace)
    assert (path / "config.ini").read_text(encoding="utf-8") == "edited"


def test_a_package_that_cannot_be_put_in_place_leaves_the_installation_where_it_was(tmp_path: Path, monkeypatch) -> None:
    from hydra_umc_updater.package_release import PackageError

    workspace = tmp_path / "ws"
    workspace.mkdir()
    _install(_package(tmp_path, "1.0.0", {"app.py": "one"}), workspace)
    package = _package(tmp_path, "1.1.0", {"app.py": "two"})
    real = Path.rename

    def fail_on_the_new_one(self: Path, target):
        if ".package-" in self.name:
            raise PermissionError("in use")
        return real(self, target)

    monkeypatch.setattr(Path, "rename", fail_on_the_new_one)
    with pytest.raises(PackageError):
        _install(package, workspace)
    assert (workspace / NAME / "app.py").read_text(encoding="utf-8") == "one"


def test_a_rollback_accepts_only_the_state_that_this_program_saved(tmp_path: Path) -> None:
    from hydra_umc_updater import train

    previous = train.Train("before", (train.TrainRepo(NAME, "0.1.0", "a" * 40),))
    train._write_atomic(train.state_dir(tmp_path) / train.PREVIOUS_FILE, train.train_to_json(previous))
    assert train.load_previous(tmp_path).signed is False
    train._remember_previous(tmp_path)
    assert train.load_previous(tmp_path).signed is True
    with open(train.state_dir(tmp_path) / train.PREVIOUS_FILE, "a", encoding="utf-8") as stream:
        stream.write("\n")
    assert train.load_previous(tmp_path).signed is False
