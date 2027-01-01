# =============================================================================
# HYDRA-UMC-UPDATER - src/hydra_umc_updater/evidence.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
# =============================================================================
"""One line of evidence for every install or update attempt: which project,
what was installed before, what is installed now, at which commit, and
whether the attempt succeeded. Appended to a JSON-lines file in the
workspace, so a failed or interrupted attempt leaves a trace and a
successful one can be checked later. Recording never raises: a problem
writing the record must not turn a good update into a failed one."""
from __future__ import annotations

import json
import logging
import subprocess
import time
from pathlib import Path
from typing import Any

from .updater_core import HYDRA_PROFILE

EVIDENCE_DIRECTORY = HYDRA_PROFILE.state_directory
EVIDENCE_FILE = "evidence.jsonl"


def installed_state(project_path: Path) -> dict[str, str | None]:
    """The version and commit of what is installed at `project_path`, or None for each when unknown."""
    version = commit = None
    manifest = project_path / "hydra-umc.project.json"
    try:
        data = json.loads(manifest.read_text(encoding="utf-8-sig"))
        version = data.get("version") if isinstance(data, dict) else None
    except (OSError, ValueError):
        pass
    try:
        completed = subprocess.run(
            ["git", "-C", str(project_path), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=15, check=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if completed.returncode == 0:
            commit = completed.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        pass
    return {"version": version, "commit": commit}


def record_attempt(
    workspace_root: Path,
    *,
    project: str,
    before: dict[str, Any],
    after: dict[str, Any],
    ok: bool,
    message: str,
) -> Path | None:
    """Append one attempt to the evidence file; returns its path, or None if it could not be written."""
    line = {
        "at": int(time.time() * 1000),
        "project": project,
        "ok": ok,
        "versionBefore": before.get("version"),
        "commitBefore": before.get("commit"),
        "versionAfter": after.get("version"),
        "commitAfter": after.get("commit"),
        "message": message[:500],
    }
    try:
        directory = workspace_root / EVIDENCE_DIRECTORY
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / EVIDENCE_FILE
        cut = path.is_file() and path.stat().st_size > 0 and not path.read_bytes().endswith(b"\n")
        with path.open("a", encoding="utf-8") as stream:
            stream.write(("\n" if cut else "") + json.dumps(line, sort_keys=True) + "\n")  # never glued to a line that a power loss cut
        return path
    except OSError as error:
        # The attempt is still reported to the person; only the evidence file could not be written, and that is said instead of passing unnoticed.
        logging.getLogger(__name__).warning("the evidence of the attempt on %s could not be written: %s", project, error)
        return None


def read_attempts(workspace_root: Path) -> list[dict[str, Any]]:
    path = workspace_root / EVIDENCE_DIRECTORY / EVIDENCE_FILE
    try:
        lines = path.read_text(encoding="utf-8").split("\n")
    except (OSError, ValueError):
        return []
    attempts: list[dict[str, Any]] = []
    for line in lines:
        try:
            attempts.append(json.loads(line))
        except ValueError:
            continue  # a line cut by a power loss (or the empty end): the others are still true
    return attempts
