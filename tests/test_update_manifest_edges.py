# =============================================================================
# HYDRA-UMC-UPDATER - Edge cases of the manifest signature: update_manifest.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The Ed25519 code of the updater on its own: a round trip with a test seed, every way a public key or a signature can be malformed, every fault that makes a
list of keys unusable and the verdicts of a manifest that is half signed. The seeds are test values, never a real key."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

from hydra_umc_updater import update_manifest as um

SEED = bytes(range(32))
NOW = datetime(2030, 3, 1, tzinfo=timezone.utc)


def key_list(*entries: dict) -> str:
    return json.dumps({"schema": 1, "keys": list(entries)})


def entry(seed: bytes = SEED, **extra: object) -> dict:
    public = um.public_key_from_seed(seed)
    return {"key_id": um.key_id_of(public), "public": public.hex(), "state": "current", **extra}


def test_a_signature_made_with_a_seed_verifies_and_any_change_breaks_it() -> None:
    public = um.public_key_from_seed(SEED)
    signature = um.sign(SEED, b"message")
    assert len(public) == 32 and len(signature) == 64
    assert um.verify(public, b"message", signature)
    assert not um.verify(public, b"messagE", signature)
    flipped = bytes([signature[0] ^ 1]) + signature[1:]
    assert not um.verify(public, b"message", flipped)
    assert not um.verify(um.public_key_from_seed(bytes(32)), b"message", signature)


def test_the_cross_check_with_a_reference_implementation() -> None:
    ed = pytest.importorskip("cryptography.hazmat.primitives.asymmetric.ed25519")
    private = ed.Ed25519PrivateKey.from_private_bytes(SEED)
    raw = private.public_key().public_bytes_raw()
    assert um.public_key_from_seed(SEED) == raw
    assert um.sign(SEED, b"abc") == private.sign(b"abc")
    assert um.verify(raw, b"abc", private.sign(b"abc"))


def test_a_seed_of_the_wrong_length_is_refused() -> None:
    for seed in (b"", bytes(31), bytes(33)):
        with pytest.raises(ValueError, match="32 bytes"):
            um.public_key_from_seed(seed)


def test_wrong_lengths_are_never_valid() -> None:
    public = um.public_key_from_seed(SEED)
    signature = um.sign(SEED, b"m")
    assert not um.verify(public[:31], b"m", signature)
    assert not um.verify(public + b"\x00", b"m", signature)
    assert not um.verify(public, b"m", signature[:63])
    assert not um.verify(public, b"m", signature + b"\x00")
    assert not um.verify(b"", b"m", b"")


def test_a_non_canonical_or_off_curve_value_is_refused() -> None:
    public = um.public_key_from_seed(SEED)
    signature = um.sign(SEED, b"m")
    # y equal to the prime: not a canonical encoding of any point
    too_big = (um._P).to_bytes(32, "little")
    assert um._decompress(too_big) is None
    assert not um.verify(too_big, b"m", signature)
    assert not um.verify(public, b"m", too_big + signature[32:])
    # a y that is not on the curve: scan a few values until one has no square root
    off_curve = next(y for y in range(2, 200) if um._decompress(y.to_bytes(32, "little")) is None)
    assert not um.verify(off_curve.to_bytes(32, "little"), b"m", signature)
    assert not um.verify(public, b"m", off_curve.to_bytes(32, "little") + signature[32:])
    # x = 0 with the sign bit set cannot be a point (y = 1 is the identity)
    assert um._decompress((1 | (1 << 255)).to_bytes(32, "little")) is None
    assert um._decompress((1).to_bytes(32, "little")) is not None
    assert um._decompress(b"short") is None


def test_a_scalar_at_or_above_the_group_order_is_refused() -> None:
    public = um.public_key_from_seed(SEED)
    signature = um.sign(SEED, b"m")
    s = int.from_bytes(signature[32:], "little")
    malleable = signature[:32] + (s + um._Q).to_bytes(32, "little")
    assert int.from_bytes(malleable[32:], "little") >= um._Q
    assert not um.verify(public, b"m", malleable)
    assert not um.verify(public, b"m", signature[:32] + um._Q.to_bytes(32, "little"))


def test_the_signed_message_ignores_only_the_signature_field_and_is_canonical() -> None:
    a = {"b": 1, "a": "é", "signature": "x"}
    b = {"a": "é", "b": 1}
    assert um.canonical_message(a) == um.canonical_message(b) == '{"a":"é","b":1}'.encode("utf-8")
    assert um.canonical_message({"key_id": "k", "x": 1}) != um.canonical_message({"key_id": "j", "x": 1})


def test_sign_manifest_replaces_an_old_signature_and_verifies() -> None:
    keys = um.keys_from_json(key_list(entry()))
    first = um.sign_manifest({"version": "1", "signature": "stale"}, SEED)
    assert first["signature_alg"] == "ed25519" and first["signature"] != "stale"
    verdict = um.verify_manifest(first, keys, NOW)
    assert (verdict.accepted, verdict.code, verdict.key_id) == (True, "ok", keys[0].key_id)
    assert not verdict.legacy
    # a field changed after signing, and one added, both break it
    assert um.verify_manifest({**first, "version": "2"}, keys, NOW).code == "bad_signature"
    assert um.verify_manifest({**first, "extra": 1}, keys, NOW).code == "bad_signature"
    # the algorithm and the key id are inside what is signed
    assert um.verify_manifest({**first, "signature_alg": "rsa"}, keys, NOW).code == "malformed"


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        "[]",
        json.dumps({"schema": 2, "keys": []}),
        json.dumps({"schema": 1}),
        json.dumps({"schema": 1, "keys": "no"}),
        key_list("a string"),
        key_list({**entry(), "unknown_field": 1}),
        key_list({**entry(), "public": "ab"}),
        key_list({**entry(), "public": entry()["public"].upper()}),
        key_list({**entry(), "public": 5}),
        key_list({**entry(), "key_id": "0" * 16}),
        key_list({**entry(), "key_id": 7}),
        key_list({**entry(), "state": "trusted"}),
        key_list({**entry(), "state": None}),
        key_list(entry(), entry()),
        key_list({**entry(), "not_before": "2030-01-01"}),
        key_list({**entry(), "not_after": 5}),
        key_list({**entry(), "not_before": "2030-01-01T00:00:00+00:00"}),
    ],
)
def test_every_fault_refuses_the_whole_list(text: str) -> None:
    with pytest.raises(um.KeyListError):
        um.keys_from_json(text)


def test_one_bad_key_next_to_good_ones_refuses_the_list_whole() -> None:
    good = entry()
    bad = {**entry(bytes([9]) * 32), "state": "bogus"}
    with pytest.raises(um.KeyListError):
        um.keys_from_json(key_list(good, bad))


def test_a_valid_list_keeps_states_windows_and_the_label() -> None:
    other = entry(bytes([5]) * 32, state="next", not_before="2031-01-01T00:00:00Z", not_after=None, label="spare")
    keys = um.keys_from_json(key_list(entry(state="retired", not_after="2030-06-01T00:00:00Z"), other))
    assert [k.state for k in keys] == ["retired", "next"]
    assert keys[0].not_after == datetime(2030, 6, 1, tzinfo=timezone.utc) and keys[0].not_before is None
    assert keys[1].not_before == datetime(2031, 1, 1, tzinfo=timezone.utc)
    assert um.keys_from_json(key_list()) == ()


def test_the_time_window_is_open_at_the_start_and_closed_at_the_end() -> None:
    signed = um.sign_manifest({"v": 1}, SEED)
    window = key_list(entry(not_before="2030-03-01T00:00:00Z", not_after="2030-03-02T00:00:00Z"))
    keys = um.keys_from_json(window)
    assert um.verify_manifest(signed, keys, datetime(2030, 2, 28, 23, 59, 59, tzinfo=timezone.utc)).code == "key_not_yet_valid"
    assert um.verify_manifest(signed, keys, NOW).code == "ok"
    assert um.verify_manifest(signed, keys, datetime(2030, 3, 1, 23, 59, 59, tzinfo=timezone.utc)).code == "ok"
    assert um.verify_manifest(signed, keys, datetime(2030, 3, 2, tzinfo=timezone.utc)).code == "key_expired"


def test_a_revoked_key_never_counts_even_with_a_good_signature() -> None:
    signed = um.sign_manifest({"v": 1}, SEED)
    keys = um.keys_from_json(key_list(entry(state="revoked")))
    verdict = um.verify_manifest(signed, keys, NOW)
    assert (verdict.accepted, verdict.code) == (False, "key_revoked")
    assert um.verify_manifest(signed, (), NOW).code == "unknown_key"


def test_a_naive_clock_is_a_programming_error() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        um.verify_manifest({}, (), datetime(2030, 3, 1))


@pytest.mark.parametrize(
    "manifest, code",
    [
        ({"signature_alg": "ed25519"}, "malformed"),
        ({"key_id": "0" * 16}, "malformed"),
        ({"signature": "0" * 128}, "malformed"),
        ({"signature": "0" * 127, "signature_alg": "ed25519", "key_id": "0" * 16}, "malformed"),
        ({"signature": "G" * 128, "signature_alg": "ed25519", "key_id": "0" * 16}, "malformed"),
        ({"signature": 5, "signature_alg": "ed25519", "key_id": "0" * 16}, "malformed"),
        ({"signature": "0" * 128, "signature_alg": "ed25519", "key_id": "xyz"}, "malformed"),
        ({"signature": "0" * 128, "signature_alg": "ed25519", "key_id": None}, "malformed"),
        ({"signature": "0" * 128, "signature_alg": "ed25519", "key_id": "0" * 16}, "unknown_key"),
    ],
)
def test_a_half_signed_manifest_is_never_taken_for_a_legacy_one(manifest: dict, code: str) -> None:
    for switch in (False, True):
        assert um.verify_manifest(manifest, (), NOW, require_asymmetric_signature=switch).code == code


def test_a_legacy_manifest_with_an_empty_key_id_is_still_legacy() -> None:
    assert um.verify_manifest({"key_id": None, "x": 1}, (), NOW).code == "legacy"
    assert um.verify_manifest({"key_id": None}, (), NOW, require_asymmetric_signature=True).code == "downgrade_refused"
    assert um.verify_manifest({"x": 1}, (), NOW).legacy
