# =============================================================================
# HYDRA-UMC-UPDATER - tests/test_strict_version_text.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""A version, a tag, a name, a commit or a digest is exactly what its pattern says: a final line break, a sign or a space is refused."""
from __future__ import annotations

import pytest

from hydra_umc_updater import image_release, model_bundle, package_release, project_manifest, release_channel, train, train_signing
from hydra_umc_updater.release_channel import ReleaseError, resolve_latest
from hydra_umc_updater.version_parse import Version

SHA1 = "a" * 40
SHA256 = "a" * 64


@pytest.mark.parametrize("bad", ["1.2.3\n", " 1.2.3", "1.2.3 ", "+1.2.3", "1.-2.3", "1_0.2.3", "1.2.3.", ".1.2.3", "1..3", "\u0661.2.3", "1.2.3.4.5", "1.2.3\n4"])
def test_from_string_refuses_what_int_alone_would_take(bad: str) -> None:
    with pytest.raises(ValueError):
        Version.from_string(bad)


@pytest.mark.parametrize("bad", [None, 3, 1.5, ["1", "2", "3"], b"1.2.3"])
def test_from_string_refuses_what_is_not_text(bad) -> None:
    with pytest.raises(ValueError):
        Version.from_string(bad)


@pytest.mark.parametrize(
    "pattern",
    [
        project_manifest.VERSION_RE,
        model_bundle._VERSION,
        train._VERSION,
        image_release._VERSION,
    ],
)
def test_a_version_pattern_refuses_a_final_line_break(pattern) -> None:
    assert pattern.match("1.2.3") is not None
    assert pattern.match("1.2.3\n") is None


@pytest.mark.parametrize(
    ("pattern", "good"),
    [
        (release_channel._TAG, "v1.2.3"),
        (release_channel._NAME, "HYDRA-UMC-X"),
        (release_channel._SHA1, SHA1),
        (train._COMMIT, SHA1),
        (train._SHA256, SHA256),
        (model_bundle._SHA256, SHA256),
        (image_release._COMMIT, SHA1),
        (image_release._SHA256, SHA256),
        (image_release._HEX_KEY, SHA256),
        (image_release._HEX_SIGNATURE, "b" * 128),
        (image_release._TAG, "v1.2.3"),
        (train_signing._HEX_KEY, SHA256),
        (train_signing._HEX_SIGNATURE, "b" * 128),
        (package_release._HEX_KEY, SHA256),
        (package_release._HEX_SIGNATURE, "b" * 128),
        (package_release.NAME_PATTERN, "HYDRA-UMC-X-1.2.3.tgz"),
        (project_manifest.DEPENDENCY_NAME_RE, "HYDRA-UMC-SDK"),
    ],
)
def test_an_exact_pattern_refuses_a_final_line_break(pattern, good: str) -> None:
    assert pattern.match(good) is not None
    assert pattern.match(good + "\n") is None


def test_a_release_tag_with_a_final_line_break_is_never_chosen() -> None:
    def fetch(url: str):
        if "/releases?" in url:
            return [{"tag_name": "v1.0.0\n", "draft": False, "prerelease": False, "assets": []}]
        raise AssertionError(url)

    with pytest.raises(ReleaseError) as caught:
        resolve_latest("R", fetch=fetch)
    assert caught.value.code == "none"


def test_a_repository_name_with_a_final_line_break_is_refused_before_any_request() -> None:
    def never(url: str):
        raise AssertionError(url)

    with pytest.raises(ReleaseError) as caught:
        resolve_latest("R\n", fetch=never)
    assert caught.value.code == "bad_answer"


def test_a_commit_with_a_final_line_break_is_refused() -> None:
    def fetch(url: str):
        if "/releases?" in url:
            return [{"tag_name": "v1.0.0", "draft": False, "prerelease": False, "assets": []}]
        return {"object": {"type": "commit", "sha": SHA1 + "\n"}}

    with pytest.raises(ReleaseError) as caught:
        resolve_latest("R", fetch=fetch)
    assert caught.value.code == "bad_answer"
