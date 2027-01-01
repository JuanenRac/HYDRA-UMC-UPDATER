# =============================================================================
# HYDRA-UMC-UPDATER - Universal repository manifest validation
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
# =============================================================================
"""Validation for the canonical ``hydra-umc.project.json`` repository file.

The manifest is intentionally dependency-free JSON so it can be read on a
developer PC, a CM5, GitHub Actions or directly from GitHub raw content.
It describes public project metadata and the release version only; secrets,
machine-specific paths and credentials never belong in it.
"""

from __future__ import annotations

import difflib
import json
import logging
import re
from dataclasses import dataclass
from typing import Any


MANIFEST_FILE = "hydra-umc.project.json"
SCHEMA_VERSION = "1.0"
ECOSYSTEM_ID = "HYDRA-UMC"
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(?:\.\d+)?\Z")
VALID_ROLES = frozenset({"api", "ui", "cli", "firmware", "library", "service", "tool", "docs", "node"})
VALID_MATURITY = frozenset({"scaffolding", "functional", "established", "production"})
VALID_DEPLOYMENT_TARGETS = frozenset({"cm5", "user-pc", "mobile", "wearable", "dev-server", "mcu"})


class ManifestValidationError(ValueError):
    """A manifest is syntactically valid JSON but violates the v1 contract."""


@dataclass(frozen=True)
class ProjectManifest:
    """Validated public metadata owned by one repository."""

    schema_version: str
    ecosystem: str
    name: str
    version: str
    role: str
    stack: str
    technologies: tuple[str, ...]
    deployment_target: str
    maturity: str
    family: str
    parent: str | None
    native_version_file: str
    native_version_pattern: str | dict[str, str]
    build: str
    notes: str
    # Real, optional live-status probe target - present only for a repo that
    # actually runs as a local network service (an "api"/"service" role
    # listening on a real port), absent for a library/CLI/firmware/UI that
    # never does. `service_port` alone (no `service_health_path`) means "do
    # a real TCP connect check"; `service_health_path` additionally means
    # "do a real HTTP GET against that path and expect a 2xx" instead.
    service_port: int | None = None
    service_health_path: str | None = None
    # Real, optional systemd unit name the service runs as on the CM5 (e.g.
    # "hydra-umc-server.service") - documents which unit `systemctl status`/
    # `journalctl -u` targets for this project, alongside the live-status
    # probe above. Absent for anything not deployed as a systemd service.
    service_systemd_unit: str | None = None
    # Optional: the repositories that must be installed or updated before this
    # one (the order of a batch follows it).
    depends_on: tuple[str, ...] = ()
    # Optional: the oldest version of the shared contracts repository this project works with. Phase 1: the field is accepted and read when it is a
    # version; anything else is ignored (None), never an error, because a manifest that says it must not stop an updater that does not understand it.
    # Nothing is decided by it yet.
    min_common: str | None = None


def _read_min_common(value: object) -> str | None:
    """The version in ``min_common`` when it is one; None when the field is absent or is not a version (ignored, not refused)."""
    return value if isinstance(value, str) and VERSION_RE.fullmatch(value) else None


def _require_string(data: dict[str, Any], field: str) -> str:
    value = data.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ManifestValidationError(f"{field} must be a non-empty string")
    return value


DEPENDENCY_NAME_RE = re.compile(r"^(HYDRA-UMC|URTC)(-[A-Z0-9-]+)?\Z")


def _parse_depends_on(raw: Any, own_name: Any) -> tuple[str, ...]:
    """The optional ``depends_on`` list: unique repository names, never the repository itself."""
    if raw is None:
        return ()
    if (
        not isinstance(raw, list)
        or any(not isinstance(item, str) or not DEPENDENCY_NAME_RE.fullmatch(item) for item in raw)
        or len(set(raw)) != len(raw)
    ):
        raise ManifestValidationError("depends_on must be a list of unique repository names")
    if own_name in raw:
        raise ManifestValidationError("depends_on must not list the repository itself")
    return tuple(raw)


def parse_manifest(text: str, *, expected_name: str | None = None, ecosystem_id: str = ECOSYSTEM_ID, strict: bool = False) -> ProjectManifest:
    """Parse and validate a v1 manifest without a third-party JSON Schema lib.

    `ecosystem_id` is the ecosystem the manifest must name; it defaults to HYDRA-UMC, and a tool that reads the
    manifests of another family passes its own (the rest of the contract is the same)."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ManifestValidationError(f"invalid JSON: {exc.msg}") from exc

    if not isinstance(data, dict):
        raise ManifestValidationError("manifest root must be an object")

    expected_fields = {
        "schema_version", "ecosystem", "name", "version", "role", "stack", "technologies",
        "deployment_target", "maturity", "family", "parent", "native_version", "build", "notes",
    }
    # Recognized but genuinely optional - a repo that never runs as a
    # network service has no reason to declare one. Still an explicit,
    # spelled-out set (not "anything goes") so a typo'd key is still
    # caught below, same reasoning as expected_fields itself.
    # "deployment_target_note" (HYDRA-UMC-DEV-SERVER): a real, human-
    # readable clarification for a deployment_target value whose meaning
    # isn't self-evident from the enum alone (e.g. "dev-server" is not
    # the same physical role as "cm5") - optional because most
    # deployment_target values need no such note.
    # "evidence" (the EH3D projects): what a project has been tried on - a short text such as "host-test", "simulator" or "hardware".
    # "hardware_bound": false for a project that has no hardware at all (it caps no light of the status table).
    # "evidence_record": the free text in which the maintainer records what was tried on real hardware when "evidence" is bench or field.
    optional_fields = {"service", "deployment_target_note", "evidence", "evidence_record", "hardware_bound", "depends_on", "min_common"}
    unknown = sorted(set(data) - expected_fields - optional_fields)
    missing = sorted(expected_fields - set(data))
    if missing:
        raise ManifestValidationError("missing field(s): " + ", ".join(missing))
    # A field this version does not know is ignored when it reads (a family adds fields; refusing the whole manifest hid the project).
    # A near miss of a known field is a typing error and is refused, and `strict` (the validator of the CI) refuses all of them.
    near = [name for name in unknown if difflib.get_close_matches(name, sorted(expected_fields | optional_fields), n=1, cutoff=0.85)]
    if unknown and (strict or near):
        raise ManifestValidationError("unknown field(s): " + ", ".join(unknown))
    if unknown:
        logging.getLogger(__name__).warning("manifest of %s: ignored unknown field(s): %s", data.get("name"), ", ".join(unknown))

    if "evidence" in data and (not isinstance(data["evidence"], str) or not data["evidence"].strip()):
        raise ManifestValidationError("evidence must be a non-empty string")
    if "evidence_record" in data and (not isinstance(data["evidence_record"], str) or not data["evidence_record"].strip()):
        raise ManifestValidationError("evidence_record must be a non-empty string")
    depends_on = _parse_depends_on(data.get("depends_on"), data.get("name"))
    schema_version = _require_string(data, "schema_version")
    if schema_version != SCHEMA_VERSION:
        raise ManifestValidationError(
            f"schema_version must be {SCHEMA_VERSION!r}, got {schema_version!r}"
        )

    ecosystem = _require_string(data, "ecosystem")
    if ecosystem != ecosystem_id:
        raise ManifestValidationError(
            f"ecosystem must be {ecosystem_id!r}, got {ecosystem!r}"
        )

    name = _require_string(data, "name")
    if expected_name is not None and name != expected_name:
        raise ManifestValidationError(
            f"name {name!r} does not match expected repository {expected_name!r}"
        )

    version = _require_string(data, "version")
    if not VERSION_RE.fullmatch(version):
        raise ManifestValidationError("version must use MAJOR.MINOR.PATCH")

    role = _require_string(data, "role")
    if role not in VALID_ROLES:
        raise ManifestValidationError(f"unsupported role: {role!r}")

    stack = _require_string(data, "stack")
    raw_technologies = data.get("technologies")
    if (
        not isinstance(raw_technologies, list)
        or not raw_technologies
        or any(not isinstance(item, str) or not item.strip() for item in raw_technologies)
        or len(set(raw_technologies)) != len(raw_technologies)
    ):
        raise ManifestValidationError("technologies must be a non-empty unique string array")

    deployment_target = _require_string(data, "deployment_target")
    if deployment_target not in VALID_DEPLOYMENT_TARGETS:
        raise ManifestValidationError(
            f"unsupported deployment_target: {deployment_target!r}"
        )

    maturity = _require_string(data, "maturity")
    if maturity not in VALID_MATURITY:
        raise ManifestValidationError(f"unsupported maturity: {maturity!r}")

    family = _require_string(data, "family")
    parent = data.get("parent")
    if parent is not None and (not isinstance(parent, str) or not parent.strip()):
        raise ManifestValidationError("parent must be a non-empty string or null")

    native_version = data.get("native_version")
    if not isinstance(native_version, dict) or set(native_version) != {"file", "pattern"}:
        raise ManifestValidationError("native_version must contain exactly file and pattern")
    native_version_file = _require_string(native_version, "file")
    if native_version_file.startswith(("/", "\\")) or ".." in native_version_file.replace("\\", "/").split("/"):
        raise ManifestValidationError("native_version.file must be a repository-relative path")
    native_version_pattern = native_version.get("pattern")
    if isinstance(native_version_pattern, str):
        if not native_version_pattern:
            raise ManifestValidationError("native_version.pattern cannot be empty")
    elif isinstance(native_version_pattern, dict):
        if not {"major", "minor", "patch"} <= set(native_version_pattern) <= {"major", "minor", "patch", "build"} or any(
            not isinstance(value, str) or not value for value in native_version_pattern.values()
        ):
            raise ManifestValidationError(
                "native_version.pattern mapping must contain non-empty major, minor and patch regexes (and optionally build)"
            )
    else:
        raise ManifestValidationError("native_version.pattern must be a regex string or component mapping")

    build = data.get("build")
    if not isinstance(build, str):
        raise ManifestValidationError("build must be a string")

    service_port, service_health_path, service_systemd_unit = _parse_service(data.get("service"))

    return ProjectManifest(
        schema_version=schema_version,
        ecosystem=ecosystem,
        name=name,
        version=version,
        role=role,
        stack=stack,
        technologies=tuple(raw_technologies),
        deployment_target=deployment_target,
        maturity=maturity,
        family=family,
        parent=parent,
        native_version_file=native_version_file,
        native_version_pattern=native_version_pattern,
        build=build,
        notes=_require_string(data, "notes"),
        service_port=service_port,
        service_health_path=service_health_path,
        service_systemd_unit=service_systemd_unit,
        depends_on=depends_on,
        min_common=_read_min_common(data.get("min_common")),
    )


def _parse_service(raw_service: Any) -> tuple[int | None, str | None, str | None]:
    """Validate the optional `service` object (real live-status probe target).

    Absent entirely (the common case - a library/CLI/firmware/UI never runs
    as a network service): returns (None, None, None). Present: `port`
    (1-65535) and `systemd_unit` (the real unit name the service runs as on
    the CM5, e.g. "hydra-umc-server.service") are each individually
    optional, but at least one of them must be given - a background systemd
    worker with no listening port declares `systemd_unit` alone; a network
    service declares `port` (with an optional `health_path`, an HTTP path
    starting with "/", for an HTTP-level check instead of a bare TCP
    connect - meaningless without a `port` to connect to, so it requires
    one).
    """
    if raw_service is None:
        return None, None, None
    if not isinstance(raw_service, dict):
        raise ManifestValidationError("service must be an object when present")

    allowed = {"port", "health_path", "systemd_unit", "grpc_port", "grpc_service"}
    unknown = sorted(set(raw_service) - allowed)
    if unknown:
        raise ManifestValidationError("unknown field(s) in service: " + ", ".join(unknown))

    # The gRPC health endpoint of a service (declared by the SDK since 0.5.0): checked here so that a manifest that carries it
    # is not refused, but the updater does not probe it - it only needs the HTTP port, the health path and the unit.
    if ("grpc_port" in raw_service) != ("grpc_service" in raw_service):
        raise ManifestValidationError("service.grpc_port and service.grpc_service go together")
    if "grpc_port" in raw_service:
        grpc_port = raw_service["grpc_port"]
        if isinstance(grpc_port, bool) or not isinstance(grpc_port, int) or not (1 <= grpc_port <= 65535):
            raise ManifestValidationError("service.grpc_port must be an integer between 1 and 65535")
        grpc_service = raw_service["grpc_service"]
        if not isinstance(grpc_service, str) or not grpc_service.strip():
            raise ManifestValidationError("service.grpc_service must be a non-empty string")

    port: int | None = None
    if "port" in raw_service:
        port = raw_service["port"]
        if isinstance(port, bool) or not isinstance(port, int) or not (1 <= port <= 65535):
            raise ManifestValidationError("service.port must be an integer between 1 and 65535")

    health_path: str | None = None
    if "health_path" in raw_service:
        if port is None:
            raise ManifestValidationError("service.health_path requires service.port")
        health_path = raw_service["health_path"]
        if not isinstance(health_path, str) or not health_path.startswith("/"):
            raise ManifestValidationError("service.health_path must be a string starting with '/'")

    systemd_unit: str | None = None
    if "systemd_unit" in raw_service:
        systemd_unit = raw_service["systemd_unit"]
        if not isinstance(systemd_unit, str) or not systemd_unit.endswith(".service"):
            raise ManifestValidationError("service.systemd_unit must be a string ending in '.service'")

    if port is None and systemd_unit is None:
        raise ManifestValidationError("service must declare at least one of port or systemd_unit")

    return port, health_path, systemd_unit
