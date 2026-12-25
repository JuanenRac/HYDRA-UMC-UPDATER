# =============================================================================
# HYDRA-UMC-UPDATER - tests/test_version_parse_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
# =============================================================================
"""Limits of the version reader: where the fourth component starts to count, patterns that do not match and equality."""
from __future__ import annotations

from hydra_umc_updater.version_parse import Version, parse_version

FIELDS = {
    "major": r"^major=(\d+)",
    "minor": r"^minor=(\d+)",
    "patch": r"^patch=(\d+)",
    "build": r"^build=(\d+)",
}


def text(major: int, minor: int, patch: int, build: int) -> str:
    return f"major={major}\nminor={minor}\npatch={patch}\nbuild={build}\n"


def test_the_build_field_counts_from_exactly_zero_point_eight_point_zero() -> None:
    assert str(parse_version(text(0, 7, 99, 5), FIELDS)) == "0.7.99"
    assert str(parse_version(text(0, 8, 0, 5), FIELDS)) == "0.8.0.5"
    assert str(parse_version(text(1, 0, 0, 5), FIELDS)) == "1.0.0.5"
    assert str(parse_version(text(0, 8, 0, 0), FIELDS)) == "0.8.0.0"


def test_a_build_field_that_does_not_match_leaves_a_three_part_version() -> None:
    assert str(parse_version("major=0\nminor=8\npatch=1\n", FIELDS)) == "0.8.1"


def test_one_missing_field_gives_none_for_each_of_the_three() -> None:
    full = {"major": "major=0", "minor": "minor=8", "patch": "patch=1"}
    body = "major=0\nminor=8\npatch=1\n"
    patterns = {key: rf"^{key}=(\d+)" for key in full}
    assert str(parse_version(body, patterns)) == "0.8.1"
    for missing in full:
        assert parse_version("".join(line for line in body.splitlines(True) if not line.startswith(missing)), patterns) is None


def test_a_pattern_with_fewer_than_three_groups_gives_none() -> None:
    assert parse_version("version = 1.2", r"version = (\d+)\.(\d+)") is None
    assert parse_version("version = 1", r"version = (\d+)") is None
    assert parse_version("version = 1.2.3", r"version = \d+\.\d+\.\d+") is None


def test_text_that_does_not_match_gives_none_and_does_not_raise() -> None:
    assert parse_version("", r"(\d+)\.(\d+)\.(\d+)") is None
    assert parse_version("no version here", r"^v(\d+)\.(\d+)\.(\d+)$") is None


def test_the_line_anchors_work_on_any_line_of_the_text() -> None:
    body = "# header\nname = x\nversion = 3.4.5\n"
    assert str(parse_version(body, r'^version = (\d+)\.(\d+)\.(\d+)$')) == "3.4.5"


def test_a_fourth_group_that_did_not_take_part_is_a_three_part_version() -> None:
    result = parse_version("v1.2.3", r"v(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?")
    assert result is not None and result.has_build is False and str(result) == "1.2.3"


def test_a_four_part_version_that_ends_in_zero_prints_the_zero() -> None:
    result = parse_version("v1.2.3.0", r"v(\d+)\.(\d+)\.(\d+)(?:\.(\d+))?")
    assert result is not None and str(result) == "1.2.3.0" and result.build == 0


def test_the_first_match_of_the_text_is_the_one_that_counts() -> None:
    assert str(parse_version("v1.0.0 v2.0.0", r"v(\d+)\.(\d+)\.(\d+)")) == "1.0.0"


def test_equal_versions_are_equal_hash_alike_and_neither_is_smaller() -> None:
    a, b = Version.from_string("0.8.0"), Version.from_string("0.8.0.0")
    assert a == b and hash(a) == hash(b)
    assert not a < b and not b < a and a <= b and b <= a
    assert len({a, b}) == 1


def test_a_larger_number_in_an_earlier_component_beats_all_the_later_ones() -> None:
    assert Version.from_string("1.0.0") > Version.from_string("0.99.99.99")
    assert Version.from_string("0.10.0") > Version.from_string("0.9.99")
    assert Version.from_string("0.0.0") <= Version.from_string("0.0.0.1")


def test_from_string_accepts_leading_zeros_and_large_numbers() -> None:
    assert Version.from_string("00.08.00.01").build == 1
    assert Version.from_string("1000000.0.0").major == 1000000
