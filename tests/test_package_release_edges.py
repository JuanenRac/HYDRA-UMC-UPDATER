# =============================================================================
# HYDRA-UMC-UPDATER - tests/test_package_release_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Failure paths of the package of a release: a missing crypto library, a download that is cut or too large, a folder that is not an installation, a manifest
that lies about its version and the files that come out executable. The keys are made by the test; no network."""
from __future__ import annotations

import io
import json
import os
import sys
import tarfile
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("cryptography")

from hydra_umc_updater import package_release  # noqa: E402
from hydra_umc_updater.package_release import PackageError, fetch_release_package, install_package  # noqa: E402
from test_package_release import PUBLIC, make_package  # noqa: E402


def info(**assets: str) -> SimpleNamespace:
    return SimpleNamespace(repo="DEMO", version="1.2.0", tag="v1.2.0", assets=assets)


def code_of(call) -> str:
    with pytest.raises(PackageError) as caught:
        call()
    return caught.value.code


def test_a_missing_crypto_library_is_named_and_never_treated_as_unsigned(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    package = make_package(tmp_path)
    monkeypatch.setitem(sys.modules, "cryptography.exceptions", None)
    assert code_of(lambda: package_release.verify_package(package, public_key_hex=PUBLIC, require_signature=False)) == "no_crypto"


def test_a_package_without_a_signature_passes_only_when_the_switch_allows_it(tmp_path: Path) -> None:
    package = make_package(tmp_path, key=None)
    assert code_of(lambda: package_release.verify_package(package, public_key_hex=PUBLIC, require_signature=True)) == "sig_missing"
    result = package_release.verify_package(package, public_key_hex=PUBLIC, require_signature=False)
    assert result.signed is False


def test_a_signature_that_is_not_hexadecimal_is_refused(tmp_path: Path) -> None:
    package = make_package(tmp_path)
    package.with_name(package.name + ".sig").write_text("zz" * 64, encoding="ascii")
    assert code_of(lambda: package_release.verify_package(package, public_key_hex=PUBLIC)) == "sig_bad"
    package.with_name(package.name + ".sig").write_bytes(b"\xff\xfe\x00 not ascii")
    assert code_of(lambda: package_release.verify_package(package, public_key_hex=PUBLIC)) == "sig_missing"


def test_a_pinned_key_that_is_not_a_raw_key_is_refused(tmp_path: Path) -> None:
    package = make_package(tmp_path)
    for key in ("", "abc", "g" * 64, PUBLIC[:-2]):
        assert code_of(lambda key=key: package_release.verify_package(package, public_key_hex=key)) in {"sig_bad"}


def test_a_name_that_is_not_project_dash_version_is_refused(tmp_path: Path) -> None:
    for name in ("DEMO.tgz", "DEMO-1.tgz", "DEMO-1.2.0.zip", "-1.2.0.tgz"):
        path = tmp_path / name
        path.write_bytes(b"x")
        assert code_of(lambda path=path: package_release.verify_package(path, public_key_hex=PUBLIC)) == "name_bad"


def test_a_package_that_is_gone_is_unreadable(tmp_path: Path) -> None:
    assert code_of(lambda: package_release.verify_package(tmp_path / "DEMO-1.2.0.tgz", public_key_hex=PUBLIC)) == "unreadable"


def test_a_folder_in_the_archive_is_created_and_a_file_in_it_is_written(tmp_path: Path) -> None:
    def add_folder(tar: tarfile.TarFile) -> None:
        folder = tarfile.TarInfo("docs")
        folder.type = tarfile.DIRTYPE
        tar.addfile(folder)

    package = make_package(tmp_path / "dl", extra=add_folder)
    workspace = tmp_path / "ws"
    workspace.mkdir()
    install_package(package, workspace, public_key_hex=PUBLIC)
    assert (workspace / "DEMO" / "docs").is_dir()
    assert (workspace / "DEMO" / "src" / "app.py").read_bytes() == b"print(1)\n"
    assert not [p for p in workspace.iterdir() if p.name.startswith(".DEMO.package-")]


@pytest.mark.skipif(os.name == "nt", reason="the executable bit is a POSIX mode")
def test_an_executable_member_stays_executable_and_a_plain_one_does_not(tmp_path: Path) -> None:
    def add_scripts(tar: tarfile.TarFile) -> None:
        for name, mode in (("run.sh", 0o750), ("notes.txt", 0o640)):
            item = tarfile.TarInfo(name)
            item.size = 2
            item.mode = mode
            tar.addfile(item, io.BytesIO(b"x\n"))

    workspace = tmp_path / "ws"
    workspace.mkdir()
    install_package(make_package(tmp_path / "dl", extra=add_scripts), workspace, public_key_hex=PUBLIC)
    assert os.access(workspace / "DEMO" / "run.sh", os.X_OK)
    assert not os.access(workspace / "DEMO" / "notes.txt", os.X_OK)


def test_a_manifest_that_says_another_version_is_refused_and_nothing_is_left_behind(tmp_path: Path) -> None:
    package = make_package(tmp_path / "dl", members={"hydra-umc.project.json": json.dumps({"name": "DEMO", "version": "9.9.9"}).encode()})
    workspace = tmp_path / "ws"
    workspace.mkdir()
    assert code_of(lambda: install_package(package, workspace, public_key_hex=PUBLIC)) == "manifest_bad"
    assert list(workspace.iterdir()) == []


@pytest.mark.parametrize("manifest", [b"", b"not json", b"[]", b'{"version": 3}', b'{"version": "1.2"}', b'{"version": "1.2.0-rc1"}'])
def test_a_manifest_without_a_usable_version_is_refused(tmp_path: Path, manifest: bytes) -> None:
    package = make_package(tmp_path / "dl", members={"hydra-umc.project.json": manifest})
    workspace = tmp_path / "ws"
    workspace.mkdir()
    assert code_of(lambda: install_package(package, workspace, public_key_hex=PUBLIC)) == "manifest_bad"
    assert list(workspace.iterdir()) == []


def test_a_folder_that_is_not_an_installation_is_never_replaced(tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    (workspace / "DEMO").mkdir(parents=True)
    (workspace / "DEMO" / "mine.txt").write_text("keep", encoding="utf-8")
    assert code_of(lambda: install_package(make_package(tmp_path / "dl"), workspace, public_key_hex=PUBLIC)) == "install_failed"
    assert (workspace / "DEMO" / "mine.txt").read_text(encoding="utf-8") == "keep"
    assert sorted(p.name for p in workspace.iterdir()) == ["DEMO"]


def test_a_newer_package_keeps_the_previous_folder_as_a_backup(tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    workspace.mkdir()
    install_package(make_package(tmp_path / "a", version="1.2.0"), workspace, public_key_hex=PUBLIC)
    install_package(make_package(tmp_path / "b", version="1.2.0.1"), workspace, public_key_hex=PUBLIC)
    names = sorted(p.name for p in workspace.iterdir())
    assert names[0] == "DEMO" and names[1].startswith("DEMO.backup-") and len(names) == 2
    assert json.loads((workspace / "DEMO" / "hydra-umc.project.json").read_text(encoding="utf-8"))["version"] == "1.2.0.1"
    # four components against three: the same value is not newer
    assert code_of(lambda: install_package(make_package(tmp_path / "c", version="1.2.0.1"), workspace, public_key_hex=PUBLIC)) == "not_newer"


def test_a_rename_that_fails_puts_nothing_half_done_in_the_workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    workspace = tmp_path / "ws"
    workspace.mkdir()
    package = make_package(tmp_path / "dl")
    original = Path.rename

    def refuse(self: Path, target):
        if self.name.startswith(".DEMO.package-"):
            raise PermissionError("denied")
        return original(self, target)

    monkeypatch.setattr(Path, "rename", refuse)
    assert code_of(lambda: install_package(package, workspace, public_key_hex=PUBLIC)) == "install_failed"
    assert list(workspace.iterdir()) == []


def test_only_https_addresses_are_downloaded(tmp_path: Path) -> None:
    for url in ("http://github.com/x", "ftp://github.com/x", "file:///etc/passwd", ""):
        with pytest.raises(OSError, match="https"):
            package_release.download_to_file(url, tmp_path / "out", 10)
    assert not (tmp_path / "out").exists()


class FakeResponse:
    def __init__(self, data: bytes) -> None:
        self.stream = io.BytesIO(data)

    def read(self, size: int = -1) -> bytes:
        return self.stream.read(size)

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *exc: object) -> None:
        return None


def test_a_download_is_written_and_one_over_the_limit_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[str] = []

    def fake_open(request, timeout):
        seen.append(request.full_url)
        return FakeResponse(b"x" * 100)

    monkeypatch.setattr(package_release.urllib.request, "urlopen", fake_open)
    package_release.download_to_file("https://github.com/a/b", tmp_path / "ok", 100)
    assert (tmp_path / "ok").read_bytes() == b"x" * 100 and seen == ["https://github.com/a/b"]
    with pytest.raises(OSError, match="larger"):
        package_release.download_to_file("https://github.com/a/b", tmp_path / "big", 99)


def test_the_release_without_its_package_asset_is_refused(tmp_path: Path) -> None:
    assert code_of(lambda: fetch_release_package(info(**{"DEMO-9.9.9.tgz": "https://github.com/x"}), tmp_path)) == "no_asset"


def test_an_asset_that_is_not_served_from_github_is_never_downloaded(tmp_path: Path) -> None:
    calls: list[str] = []
    asset = info(**{"DEMO-1.2.0.tgz": "https://evil.example/DEMO-1.2.0.tgz"})
    assert code_of(lambda: fetch_release_package(asset, tmp_path, download=lambda url, dest, limit: calls.append(url))) == "download_failed"
    assert calls == []
    # the hash may not come from elsewhere either
    mixed = info(**{"DEMO-1.2.0.tgz": "https://github.com/p", "DEMO-1.2.0.tgz.sha256": "http://github.com/h"})
    assert code_of(lambda: fetch_release_package(mixed, tmp_path, download=lambda url, dest, limit: calls.append(url))) == "download_failed"
    assert calls == ["https://github.com/p"]


def test_a_missing_hash_or_signature_asset_is_left_to_the_verifier(tmp_path: Path) -> None:
    got: list[tuple[str, int]] = []
    only = info(**{"DEMO-1.2.0.tgz": "https://github.com/p"})
    path = fetch_release_package(only, tmp_path, download=lambda url, dest, limit: got.append((dest.name, limit)))
    assert path == tmp_path / "DEMO-1.2.0.tgz"
    assert got == [("DEMO-1.2.0.tgz", package_release.MAX_PACKAGE_BYTES)]


@pytest.mark.parametrize("error", [OSError("cut"), ValueError("odd"), __import__("http.client").client.IncompleteRead(b"x")])
def test_a_cut_download_is_a_named_failure_not_a_crash(tmp_path: Path, error: Exception) -> None:
    def broken(url, dest, limit):
        raise error

    asset = info(**{"DEMO-1.2.0.tgz": "https://github.com/p"})
    assert code_of(lambda: fetch_release_package(asset, tmp_path, download=broken)) == "download_failed"
