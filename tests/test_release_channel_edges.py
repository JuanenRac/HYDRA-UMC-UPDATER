# =============================================================================
# HYDRA-UMC-UPDATER - tests/test_release_channel_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Exact limits of the release choice: names, tags, flags that are not booleans, chains of tags and failures. No network."""
from __future__ import annotations

import http.client

import pytest

from hydra_umc_updater.release_channel import ReleaseError, resolve_latest

SHA = "a" * 40


def release(tag, **flags) -> dict:
    item = {"tag_name": tag, "draft": False, "prerelease": False, "assets": []}
    item.update(flags)
    return item


def serve(releases, refs=None, tags=None):
    refs = refs or {}
    tags = tags or {}

    def fetch(url: str):
        if "/releases?" in url:
            if isinstance(releases, Exception):
                raise releases
            return releases
        if "/git/ref/tags/" in url:
            return refs[url.rsplit("/", 1)[1]]
        if "/git/tags/" in url:
            return tags[url.rsplit("/", 1)[1]]
        raise AssertionError(url)

    return fetch


def commit(sha: str = SHA) -> dict:
    return {"object": {"type": "commit", "sha": sha}}


def test_a_repository_name_of_exactly_one_hundred_characters_is_accepted_and_one_more_is_not() -> None:
    fetch = serve([release("v1.0.0")], {"v1.0.0": commit()})
    assert resolve_latest("R" * 100, fetch=fetch).repo == "R" * 100
    with pytest.raises(ReleaseError) as caught:
        resolve_latest("R" * 101, fetch=fetch)
    assert caught.value.code == "bad_answer"


@pytest.mark.parametrize("name", ["", ".hidden", "-lead", "a b", "a/b", "a?b", "a%2fb", "naïve"])
def test_a_repository_name_that_can_change_the_address_is_refused(name: str) -> None:
    with pytest.raises(ReleaseError) as caught:
        resolve_latest(name, fetch=serve([]))
    assert caught.value.code == "bad_answer"


def test_the_owner_is_checked_like_the_repository() -> None:
    with pytest.raises(ReleaseError) as caught:
        resolve_latest("R", fetch=serve([]), owner="a/b")
    assert caught.value.code == "bad_answer"


@pytest.mark.parametrize("channel", ["", "Stable", "latest", "pruebas "])
def test_an_unknown_channel_is_refused_before_any_request(channel: str) -> None:
    def never(url: str):
        raise AssertionError(url)

    with pytest.raises(ReleaseError) as caught:
        resolve_latest("R", channel, fetch=never)
    assert caught.value.code == "bad_answer"


@pytest.mark.parametrize("flag", ["true", 1, "yes", None])
def test_a_draft_flag_that_is_not_the_boolean_true_does_not_hide_a_release(flag) -> None:
    info = resolve_latest("R", fetch=serve([release("v1.0.0", draft=flag)], {"v1.0.0": commit()}))
    assert info.tag == "v1.0.0"


@pytest.mark.parametrize("flag", ["true", 1, None])
def test_a_prerelease_flag_that_is_not_the_boolean_true_counts_as_a_stable_release(flag) -> None:
    info = resolve_latest("R", fetch=serve([release("v1.0.0", prerelease=flag)], {"v1.0.0": commit()}))
    assert info.prerelease is False


@pytest.mark.parametrize("tag", ["v1.2", "v1.2.3.4.5", "v1.2.3-", "vv1.2.3", "1.2.3 ", " 1.2.3", "v1.2.x", "v1..3", "", None, 3, ["v1.0.0"]])
def test_a_tag_that_is_not_a_version_is_never_chosen(tag) -> None:
    with pytest.raises(ReleaseError) as caught:
        resolve_latest("R", "pruebas", fetch=serve([release(tag, prerelease=True)]))
    assert caught.value.code == "none"


def test_items_that_are_not_objects_are_skipped() -> None:
    fetch = serve(["v9.9.9", None, 7, release("v1.0.0")], {"v1.0.0": commit()})
    assert resolve_latest("R", fetch=fetch).tag == "v1.0.0"


def test_a_suffix_on_a_release_not_marked_as_prerelease_is_skipped_on_both_channels() -> None:
    fetch = serve([release("v2.0.0-rc1"), release("v1.0.0")], {"v1.0.0": commit()})
    assert resolve_latest("R", "stable", fetch=fetch).tag == "v1.0.0"
    assert resolve_latest("R", "pruebas", fetch=fetch).tag == "v1.0.0"


def test_a_three_part_and_a_four_part_tag_with_the_same_value_tie_and_the_first_one_wins() -> None:
    refs = {"v1.0.0": commit(), "v1.0.0.0": commit("b" * 40)}
    first = resolve_latest("R", fetch=serve([release("v1.0.0"), release("v1.0.0.0")], refs))
    assert first.tag == "v1.0.0"
    second = resolve_latest("R", fetch=serve([release("v1.0.0.0"), release("v1.0.0")], refs))
    assert second.tag == "v1.0.0.0"


def test_a_tag_without_the_v_is_read_and_keeps_its_own_spelling() -> None:
    info = resolve_latest("R", fetch=serve([release("1.4.0")], {"1.4.0": commit()}))
    assert (info.tag, info.version) == ("1.4.0", "1.4.0")


def test_a_missing_assets_list_or_one_that_is_null_gives_no_assets() -> None:
    for assets in (None, []):
        item = release("v1.0.0", assets=assets)
        assert resolve_latest("R", fetch=serve([item], {"v1.0.0": commit()})).assets == {}
    item = release("v1.0.0")
    del item["assets"]
    assert resolve_latest("R", fetch=serve([item], {"v1.0.0": commit()})).assets == {}


def test_an_asset_without_an_address_or_with_an_address_that_is_not_text_is_left_out() -> None:
    item = release("v1.0.0", assets=[{"name": "a"}, {"name": "b", "browser_download_url": 5}, {"name": "c", "browser_download_url": "https://x/c"}, "d"])
    assert resolve_latest("R", fetch=serve([item], {"v1.0.0": commit()})).assets == {"c": "https://x/c"}


def test_a_chain_of_two_tag_objects_is_followed_and_a_chain_of_three_is_refused() -> None:
    refs = {"v1.0.0": {"object": {"type": "tag", "sha": "c" * 40}}}
    two = {"c" * 40: {"object": {"type": "tag", "sha": "d" * 40}}, "d" * 40: commit()}
    assert resolve_latest("R", fetch=serve([release("v1.0.0")], refs, two)).commit == SHA
    three = {
        "c" * 40: {"object": {"type": "tag", "sha": "d" * 40}},
        "d" * 40: {"object": {"type": "tag", "sha": "e" * 40}},
        "e" * 40: commit(),
    }
    with pytest.raises(ReleaseError) as caught:
        resolve_latest("R", fetch=serve([release("v1.0.0")], refs, three))
    assert caught.value.code == "bad_answer"


@pytest.mark.parametrize("sha", ["A" * 40, "a" * 39, "a" * 41, "g" * 40, "", "a" * 40 + " "])
def test_a_commit_that_is_not_forty_lower_case_hexadecimal_characters_is_refused(sha: str) -> None:
    with pytest.raises(ReleaseError) as caught:
        resolve_latest("R", fetch=serve([release("v1.0.0")], {"v1.0.0": commit(sha)}))
    assert caught.value.code == "bad_answer"


@pytest.mark.parametrize("ref", [[], None, "v1.0.0", {}, {"object": None}, {"object": {"type": "commit"}}, {"object": {"type": "commit", "sha": 7}}])
def test_a_reference_that_is_not_what_the_api_sends_is_refused(ref) -> None:
    with pytest.raises(ReleaseError) as caught:
        resolve_latest("R", fetch=serve([release("v1.0.0")], {"v1.0.0": ref}))
    assert caught.value.code == "bad_answer"


@pytest.mark.parametrize("error", [ValueError("bad json"), OSError("reset"), http.client.IncompleteRead(b"")])
def test_a_failure_while_reading_the_list_is_unreachable(error) -> None:
    with pytest.raises(ReleaseError) as caught:
        resolve_latest("R", fetch=serve(error))
    assert caught.value.code == "unreachable"
    assert caught.value.params == {"repo": "R"}


def test_a_failure_while_resolving_the_tag_is_unreachable() -> None:
    def fetch(url: str):
        if "/releases?" in url:
            return [release("v1.0.0")]
        raise TimeoutError("slow")

    with pytest.raises(ReleaseError) as caught:
        resolve_latest("R", fetch=fetch)
    assert caught.value.code == "unreachable"


def test_the_error_carries_its_code_and_its_blanks() -> None:
    with pytest.raises(ReleaseError) as caught:
        resolve_latest("R", "pruebas", fetch=serve([]))
    assert (caught.value.code, caught.value.params) == ("none", {"repo": "R", "channel": "pruebas"})
    assert "pruebas" in str(caught.value)
