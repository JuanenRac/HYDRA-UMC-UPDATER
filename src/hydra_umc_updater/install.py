# =============================================================================
# HYDRA-UMC-UPDATER - Clone/pull + delegate to each project's own build
# script: install.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
#
# Deliberately does NOT reimplement per-stack build logic (npm/cargo/go/
# gradlew/flutter/pip, 7 different toolchains across the ecosystem). Every
# project carries the common non-versioning build-test.sh/.bat entry point.
# It delegates to its own stack-aware check without incrementing a manifest or
# CHANGELOG, so fleet maintenance cannot manufacture a release merely by
# refreshing a checkout. Versioned build scripts remain an explicit human
# release action and are never selected here. The shared build-test entry point
# already knows its own real
# dependencies, venv/toolchain setup, and quirks (HYDRA-UMC-TELEMETRY-
# COLLECTOR/HYDRA-UMC-TOOL-CLI's module root being src/, not the repo
# root, for instance). Reimplementing that here would mean two places that
# both claim to know how to build a given project, guaranteed to drift.
# This module's own job ends at "clone/pull the source, then run whichever
# build script this specific checkout actually has."
# =============================================================================
from __future__ import annotations

import hashlib
import http.client
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from shutil import copy2, copytree, ignore_patterns, rmtree
from typing import Callable, Iterable, Mapping
from uuid import uuid4

from . import release_channel, settings
from .evidence import installed_state, record_attempt
from .project_manifest import ManifestValidationError, ProjectManifest, parse_manifest
from .updater_core import HYDRA_PROFILE as _PROFILE
from .registry import ProjectEntry, github_repo_url
from .release_channel import ReleaseError

# P01/the durable version of this module's own in-process
# self-heal for the narrow gap between the 2 promotion renames below (see
# clone_or_pull's own docstring) - HYDRA-UMC-SDK's promotion_journal
# module, shared with HYDRA-UMC-OPS-AGENT's own canary_deploy.py, exactly
# as that fix's own comment called for. Optional (see pyproject.toml's
# own "durable-journal" extra) so this project's safety-critical update
# core stays usable with zero external dependencies - the SAME
# stdlib-only-by-default / opt-in-extra shape this module's own PySide6
# GUI dependency already established. Without it installed, promotion
# still works exactly as before (the in-process self-heal already in
# clone_or_pull), just without surviving a full process crash.
#
# P01/the same optional package also carries check_service_health -
# when a project's own manifest declares a real service_port +
# service_health_path, a promotion is not reported as a real success
# until that real endpoint answers healthy (see _health_check_url_for()
# and clone_or_pull's own promotion step below), and a crash between
# promoting and checking is itself recoverable via
# recover_interrupted_promotions() (the pending check runs for real on
# the next call, never repeating the build).
try:
    from hydra_umc_sdk.promotion_journal import PromotionJournal, PromotionPhase
    from hydra_umc_sdk.promotion_journal import check_service_health as _check_service_health
    from hydra_umc_sdk.promotion_journal import recover as _recover_promotions
    _HAS_DURABLE_JOURNAL = True
except ImportError:
    _HAS_DURABLE_JOURNAL = False

    def _check_service_health(url: str) -> tuple[bool, str]:
        """The health check without the optional SDK: any 2xx answer from the local address is healthy."""
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(url, timeout=5) as response:  # noqa: S310 - a 127.0.0.1 address built by _health_check_url_for
                return 200 <= response.status < 300, f"HTTP {response.status}"
        except urllib.error.HTTPError as exc:
            return False, f"HTTP {exc.code}"
        except (OSError, http.client.HTTPException) as exc:
            return False, f"no answer ({type(exc).__name__}: {exc})"

# One journal file per workspace, not per project - a single small JSON
# file covers however many projects this workspace ever promotes,
# consistent with PromotionJournal's own "proportionate for a handful of
# records" design.
_JOURNAL_FILENAME = f"{_PROFILE.file_prefix}_promotion_journal.json"


# Refuse to run a candidate's build-test script unless the commit that would be
# built carries a signature `git verify-commit` accepts. A build-test script is
# code the candidate brings with it, run on this machine before anything has
# proven the commit is the maintainer's, so a signature is the only thing that
# stands between a rewritten upstream and a shell. ON by default: this machine
# needs a keyring that trusts the maintainer's key (gpg, or ssh with
# `allowed_signers_file`), or installs from a signed version train (its Ed25519
# signature, checked against the pinned key, covers the exact commit ids).
# Switching it off is an explicit choice: this environment variable set to 0,
# false, no or off, or `require_signed_commits: false` in the saved settings.
# A saved `true` wins over the environment, and a settings file that exists but
# cannot be read counts as "required" so a damaged file never turns the gate off.
REQUIRE_SIGNED_ENV = _PROFILE.env_name("REQUIRE_SIGNED")
SIGNER_FINGERPRINTS_ENV = "HYDRA_UMC_UPDATER_SIGNER_FINGERPRINTS"
MIN_FREE_MB_ENV = "HYDRA_UMC_UPDATER_MIN_FREE_MB"
#: A release is proven by the signature of its annotated tag. With this set to 1, a signature of the commit itself is accepted as well.
ACCEPT_SIGNED_COMMIT_ENV = _PROFILE.env_name("ACCEPT_SIGNED_COMMIT")

#: How long one git command may run before it is abandoned, and the same for a
#: project's own build-test script. A command waiting for credentials or a hung
#: toolchain must not leave a window "working" forever.
GIT_TIMEOUT_S = 300
BUILD_TIMEOUT_S = 1800

#: Per-workspace lock file; held while a project is being installed or updated.
LOCK_FILENAME = f"{_PROFILE.file_prefix}.lock"


RECREATE_VENV_ENV = _PROFILE.env_name("RECREATE_VENV")


def recreate_venv_enabled() -> bool:
    """A fresh `.venv` after a promotion is the default; HYDRA_UMC_UPDATER_RECREATE_VENV=0 (or the saved setting) turns it off."""
    value = os.environ.get(RECREATE_VENV_ENV, "").strip().lower()
    if value in {"0", "false", "no", "off"}:
        return False
    if value in {"1", "true", "yes", "on"}:
        return True
    return settings.get_recreate_venv()


#: The health check after a promotion. By default it is one attempt, as it always was. A service that needs a few
#: seconds to come up after its checkout is replaced can be given more attempts, with a growing wait between them
#: (`HYDRA_UMC_UPDATER_HEALTH_RETRIES` attempts at most 10, `HYDRA_UMC_UPDATER_HEALTH_RETRY_DELAY` seconds before the
#: second attempt, doubled each time up to 30). The roll back is off by default: with
#: `HYDRA_UMC_UPDATER_ROLLBACK_ON_UNHEALTHY=1` a promotion whose health check still fails after the last attempt puts the
#: previous installation back and reports the update as failed.
HEALTH_RETRIES_ENV = _PROFILE.env_name("HEALTH_RETRIES")
HEALTH_RETRY_DELAY_ENV = _PROFILE.env_name("HEALTH_RETRY_DELAY")
ROLLBACK_ON_UNHEALTHY_ENV = _PROFILE.env_name("ROLLBACK_ON_UNHEALTHY")
HEALTH_RETRIES_MAX = 10
HEALTH_RETRY_DELAY_DEFAULT_S = 2.0
HEALTH_RETRY_DELAY_CAP_S = 30.0


def health_retries() -> int:
    """Attempts of the post-promotion health check: 1 unless the environment asks for more (never more than 10)."""
    raw = os.environ.get(HEALTH_RETRIES_ENV, "").strip()
    if not raw.isdigit():
        return 1
    return max(1, min(int(raw), HEALTH_RETRIES_MAX))


def health_retry_delay() -> float:
    raw = os.environ.get(HEALTH_RETRY_DELAY_ENV, "").strip()
    try:
        value = float(raw)
    except ValueError:
        return HEALTH_RETRY_DELAY_DEFAULT_S
    return value if 0 <= value <= HEALTH_RETRY_DELAY_CAP_S else HEALTH_RETRY_DELAY_DEFAULT_S


def rollback_on_unhealthy_enabled() -> bool:
    return os.environ.get(ROLLBACK_ON_UNHEALTHY_ENV, "").strip().lower() in {"1", "true", "yes", "on"}


#: Deploying on the device after a promotion. Off by default: promoting a checkout never restarted anything, and a restart is something the
#: operator chooses. With `HYDRA_UMC_UPDATER_OS_DEPLOY=1` (or the saved setting `os_deploy`) the updater runs `hydra-umc-os deploy <PROJECT> --apply`
#: (HYDRA-UMC-OS, docs/DEPLOY_CONTRACT.md) after the promotion: the installer of the project keeps the program in use, installs the new one, restarts
#: the unit if it runs and polls its health route, and puts the old program back if it does not come back. `HYDRA_UMC_UPDATER_OS_DEPLOY_COMMAND`
#: names another command (split like a shell line); without it the command is `hydra-umc-os`, run through `sudo -n` when the updater is not root.
OS_DEPLOY_ENV = _PROFILE.env_name("OS_DEPLOY")
OS_DEPLOY_COMMAND_ENV = _PROFILE.env_name("OS_DEPLOY_COMMAND")
OS_DEPLOY_TIMEOUT_S = 1800.0


def os_deploy_enabled() -> bool:
    """The environment wins over the saved setting; off by default."""
    value = os.environ.get(OS_DEPLOY_ENV, "").strip().lower()
    if value in {"0", "false", "no", "off"}:
        return False
    if value in {"1", "true", "yes", "on"}:
        return True
    return settings.get_os_deploy()


@dataclass(frozen=True)
class OsDeployOutcome:
    #: `deployed` (the program runs from the promoted checkout, the unit restarted if it ran), `rolled-back` (the unit did not hold and the earlier program
    #: is back), `failed` (the installer failed), `refused` (the project has no installer that follows the contract: nothing to deploy), `unavailable`
    #: (the command is not there or could not be started)
    status: str
    message: str


def os_deploy_command(
    project: str, *, which: Callable[[str], str | None] = shutil.which, geteuid: Callable[[], int] | None = None
) -> list[str] | None:
    """The command line that deploys `project`, or None when there is no command to run."""
    import shlex

    custom = os.environ.get(OS_DEPLOY_COMMAND_ENV, "").strip()
    if custom:
        return [*shlex.split(custom), "deploy", project, "--apply"]
    if not which("hydra-umc-os"):
        return None
    current_euid: Callable[[], int] = geteuid if geteuid is not None else getattr(os, "geteuid", lambda: 0)
    euid = current_euid()
    prefix = ["sudo", "-n"] if euid != 0 and which("sudo") else []
    return [*prefix, "hydra-umc-os", "deploy", project, "--apply"]


def run_os_deploy(
    project: str, *, runner: Callable[..., subprocess.CompletedProcess] = subprocess.run, which: Callable[[str], str | None] = shutil.which,
    geteuid: Callable[[], int] | None = None,
) -> OsDeployOutcome:
    command = os_deploy_command(project, which=which, geteuid=geteuid)
    if command is None:
        return OsDeployOutcome("unavailable", "the command hydra-umc-os is not installed on this device (HYDRA-UMC-OS: install_cm5_base.sh --apply)")
    try:
        done = runner(command, capture_output=True, encoding="utf-8", errors="replace", timeout=OS_DEPLOY_TIMEOUT_S, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return OsDeployOutcome("unavailable", f"{command[0]} could not finish ({type(exc).__name__}: {exc})")
    report: dict = {}
    for line in reversed((done.stdout or "").strip().splitlines()):
        try:
            candidate = json.loads(line)
        except ValueError:
            continue
        if isinstance(candidate, dict):
            report = candidate
            break
    result = str(report.get("result") or "")
    if done.returncode == 0:
        return OsDeployOutcome("deployed", f"deployed on the device ({result or 'done'})")
    if done.returncode == 2 and result == "refused":
        return OsDeployOutcome("refused", str(report.get("reason") or "nothing to deploy for this project"))
    if done.returncode == 3:
        return OsDeployOutcome("rolled-back", "the unit did not restart or did not pass its health check on the device, and the earlier program was put back")
    detail = (done.stderr or "").strip().splitlines()[-1:] or [""]
    return OsDeployOutcome("failed", f"the installer of the device ended with status {done.returncode} {detail[0]}".strip())


def _check_health_with_retries(url: str, *, sleep: Callable[[float], None] = time.sleep) -> tuple[bool, str]:
    """`check_service_health` up to `health_retries()` times, waiting `health_retry_delay()` and then twice as long between attempts."""
    attempts = health_retries()
    delay = health_retry_delay()
    healthy, reason = _check_service_health(url)
    for _ in range(attempts - 1):
        if healthy:
            break
        sleep(min(delay, HEALTH_RETRY_DELAY_CAP_S))
        delay = min(delay * 2 if delay > 0 else 0, HEALTH_RETRY_DELAY_CAP_S)
        healthy, reason = _check_service_health(url)
    if attempts > 1:
        reason = f"{reason}, {attempts} attempt(s) at most"
    return healthy, reason


def _roll_back_promotion(path: Path, backup_path: Path) -> str | None:
    """Puts the previous installation back at `path`; the promoted one is kept next to it. None when it worked, else why not."""
    unhealthy_path = path.with_name(f"{path.name}.unhealthy-{uuid4().hex[:8]}")
    try:
        path.rename(unhealthy_path)
    except OSError as exc:
        return f"could not move the promoted checkout aside ({type(exc).__name__}: {exc})"
    try:
        backup_path.rename(path)
    except OSError as exc:
        try:
            unhealthy_path.rename(path)
        except OSError:
            return f"could not restore the previous installation ({exc}); it is at {backup_path} and the promoted one at {unhealthy_path}"
        return f"could not restore the previous installation ({type(exc).__name__}: {exc}); the promoted one was put back"
    return None


def _folder_size(root: Path) -> int:
    total = 0
    for folder, _dirs, files in os.walk(root):
        for name in files:
            try:
                total += os.lstat(os.path.join(folder, name)).st_size
            except OSError:
                pass
    return total


def disk_shortage(installation: Path, workspace_root: Path) -> str | None:
    """Why an update should not start for lack of space, or None. An update needs about one more copy of the installation plus a margin
    (`HYDRA_UMC_UPDATER_MIN_FREE_MB`, 500 by default; 0 switches the check off)."""
    try:
        margin = int(os.environ.get(MIN_FREE_MB_ENV, "").strip() or 500)
    except ValueError:
        margin = 500
    if margin <= 0:
        return None
    try:
        free = shutil.disk_usage(workspace_root).free
    except OSError:
        return None
    needed = _folder_size(installation) + margin * 1024 * 1024
    if free >= needed:
        return None
    return (
        f"not enough free space to update: about {needed // (1024 * 1024)} MB are needed and {free // (1024 * 1024)} MB are free - "
        "`prune-backups` removes old backups"
    )


def _stamp(folder: Path) -> None:
    """A backup is dated by when it was set aside, not by the last change of a file in it."""
    try:
        os.utime(folder)
    except OSError:
        pass


def _python_for_venv() -> str | None:
    """The interpreter that creates a virtual environment: the one running this updater, or, when it is a frozen application, one found on the PATH."""
    if not getattr(sys, "frozen", False):
        return sys.executable
    for name in ("python3", "python", "py"):
        found = shutil.which(name)
        if found:
            return found
    return None


def _declares_a_project(pyproject: Path) -> bool:
    try:
        return re.search(r"^\[project\]\s*$", pyproject.read_text(encoding="utf-8"), re.MULTILINE) is not None
    except (OSError, ValueError):
        return False


def recreate_venv(checkout: Path, previous: Path, *, progress: ProgressCallback | None = None) -> InstallResult:
    """Gives a promoted checkout a fresh `.venv` when the installation it replaces had one.

    A virtual environment holds absolute paths and the packages of the old sources, so it is never
    carried over. The old one stays in the backup next to the previous checkout. A project that
    had no `.venv` is left alone. Packages come from `requirements.txt` when the project has one, and
    the project itself is installed (editable) when its `pyproject.toml` declares one.
    """
    if not (previous / ".venv").is_dir():
        return InstallResult(True, "no .venv in the previous installation; nothing to recreate", "")
    python = _python_for_venv()
    if python is None:
        return InstallResult(False, "no Python interpreter was found to create the .venv", "")
    _checkpoint(progress, "validation", "Creating a fresh .venv for the promoted checkout; the previous one stays in the backup.")
    venv = checkout / ".venv"
    if venv.exists():
        _rmtree_best_effort(venv)
    created = _run([python, "-m", "venv", str(venv)], checkout, capture_output=True, timeout=600)
    output = _command_output(created)
    if created.returncode != 0:
        return InstallResult(False, f"could not create the .venv (exit {created.returncode})", output)
    wanted: list[str] = ["-r", "requirements.txt"] if (checkout / "requirements.txt").is_file() else []
    if _declares_a_project(checkout / "pyproject.toml"):
        wanted += ["-e", "."]  # editable: the program runs the sources of the checkout
    if wanted:
        interpreter = venv / ("Scripts" if os.name == "nt" else "bin") / ("python.exe" if os.name == "nt" else "python")
        installed = _run([str(interpreter), "-m", "pip", "install", *wanted], checkout, capture_output=True, timeout=1800)
        output += _command_output(installed)
        if installed.returncode != 0:
            return InstallResult(False, f"the .venv was created but its packages could not be installed (exit {installed.returncode})", output)
    return InstallResult(True, "fresh .venv created", output)


def signature_required() -> bool:
    value = os.environ.get(REQUIRE_SIGNED_ENV, "").strip().lower()
    if value in {"1", "true", "yes", "on"}:
        return True
    if value in {"0", "false", "no", "off"}:
        return settings.signed_commits_saved_on()  # an explicit saved "on" is not undone by the environment
    return settings.get_require_signed_commits()


def _needs_commit_signature(pin: PinSpec | None) -> bool:
    """Whether the commit about to be built has to carry its own signature: not when it was named by a version train whose signature was checked."""
    return signature_required() and not (pin is not None and pin.signed_train)


def allowed_signer_fingerprints() -> set[str]:
    """The key fingerprints a signature must come from (`HYDRA_UMC_UPDATER_SIGNER_FINGERPRINTS`, comma separated). Empty: any key git accepts."""
    return {item.strip() for item in os.environ.get(SIGNER_FINGERPRINTS_ENV, "").split(",") if item.strip()}


def _signer_allowed(raw: str) -> bool:
    """Whether the `--raw` report of git names one of the allowed fingerprints (ssh `SHA256:...`, or the gpg `VALIDSIG` line)."""
    wanted = allowed_signer_fingerprints()
    if not wanted:
        return True
    found = set(re.findall(r"SHA256:[A-Za-z0-9+/=]+", raw))
    for line in raw.splitlines():
        parts = line.split()
        if parts[:2] == ["[GNUPG:]", "VALIDSIG"]:
            found.update(parts[2:])
    return bool(found & wanted)


def verify_candidate_signature(staging_path: Path, ref: str = "HEAD", tag: str | None = None) -> tuple[bool, str]:
    """Asks git whether the candidate `ref` (HEAD by default) is signed by someone this machine trusts. Returns (ok, detail); a
    missing gpg/ssh tool, no signature and a signature by an unknown key all come back as not ok. When an allowed-signers file is
    saved in the settings, ssh signatures are checked against it.

    A published release is proven by the signed annotated tag: the tag must be signed, carry its own name and point at `ref`.
    The commit of a release is often signed by the hosting service (a merge made on its web page), not by the maintainer, so
    with `tag` given the commit signature counts only when ACCEPT_SIGNED_COMMIT_ENV asks for it. Without `tag`, a signed tag
    that points at the commit or a signature of the commit is accepted."""
    cmd = ["git"]
    signers = settings.get_allowed_signers_file()
    if signers:
        cmd += ["-c", f"gpg.ssh.allowedSignersFile={signers}"]
    names = [tag] if tag else []
    if not tag:
        listed = _run(["git", "tag", "--points-at", ref], cwd=staging_path, capture_output=True, timeout=GIT_TIMEOUT_S)
        names = listed.stdout.split() if listed.returncode == 0 else []
    problems: list[str] = []
    for name in names:
        ok, detail = _verify_signed_tag(cmd, staging_path, name, ref)
        if ok:
            return True, detail
        problems.append(detail)
    if tag and os.environ.get(ACCEPT_SIGNED_COMMIT_ENV, "").strip().lower() not in {"1", "true", "yes", "on"}:
        return False, "\n".join(problems)
    raw = ["--raw"] if allowed_signer_fingerprints() else []
    result = _run([*cmd, "verify-commit", *raw, ref], cwd=staging_path, capture_output=True, timeout=GIT_TIMEOUT_S)
    detail = _command_output(result).strip()
    if result.returncode != 0:
        return False, "\n".join([*problems, detail or f"git verify-commit exited {result.returncode}"])
    if not _signer_allowed(detail):
        return False, "\n".join([*problems, f"the commit is signed by a key that is not listed in {SIGNER_FINGERPRINTS_ENV}"])
    return True, detail


def _verify_signed_tag(git: list[str], repo: Path, tag: str, ref: str) -> tuple[bool, str]:
    full = f"refs/tags/{tag}"
    body = _run(["git", "cat-file", "tag", full], cwd=repo, capture_output=True, timeout=GIT_TIMEOUT_S)
    if body.returncode != 0:
        return False, f"{tag} is not an annotated tag of this repository"
    if f"tag {tag}" not in body.stdout.split("\n\n", 1)[0].splitlines():
        return False, f"the tag object under {tag} was signed with another name"
    wanted = _run(["git", "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"], cwd=repo, capture_output=True, timeout=GIT_TIMEOUT_S)
    target = _run(["git", "rev-parse", "--verify", "--quiet", f"{full}^{{commit}}"], cwd=repo, capture_output=True, timeout=GIT_TIMEOUT_S)
    if wanted.returncode != 0 or target.returncode != 0 or wanted.stdout.strip() != target.stdout.strip():
        return False, f"the tag {tag} does not point at the commit to be installed"
    raw = ["--raw"] if allowed_signer_fingerprints() else []
    result = _run([*git, "verify-tag", *raw, full], cwd=repo, capture_output=True, timeout=GIT_TIMEOUT_S)
    detail = _command_output(result).strip()
    if result.returncode != 0:
        return False, detail or f"git verify-tag exited {result.returncode}"
    if not _signer_allowed(detail):
        return False, f"the tag {tag} is signed by a key that is not listed in {SIGNER_FINGERPRINTS_ENV}"
    return True, detail


def _verify_pinned(repo: Path, ref: str, pin: PinSpec | None) -> tuple[bool, str]:
    """`verify_candidate_signature` for what is about to be installed, with the release tag when the pin names one."""
    if pin is not None and pin.tag:
        return verify_candidate_signature(repo, ref, tag=pin.tag)
    return verify_candidate_signature(repo, ref) if ref != "HEAD" else verify_candidate_signature(repo)


def _health_check_url_for(entry: ProjectEntry) -> str | None:
    """this project's own real 'servicio comprobado' target - only ever built when
    the project's own manifest declares BOTH `service_port` and
    `service_health_path` (see ProjectEntry's own field comments); either
    alone declares nothing checkable. Always `127.0.0.1`: this checks
    whatever is listening on THIS host, immediately after THIS host's own
    checkout was just promoted - never a remote address a manifest could
    otherwise smuggle in. A project whose real runtime lives elsewhere
    (e.g. deployed separately to /opt/hydra-umc/<svc> and restarted by
    HYDRA-UMC-OS's own provisioning scripts, not served directly from this
    checkout) simply should not declare `service_health_path` in a context
    where checking it here wouldn't mean anything - that is the project's
    own manifest to author, not a judgment call this function makes."""
    if entry.service_port is None or not entry.service_health_path:
        return None
    return f"http://127.0.0.1:{entry.service_port}{entry.service_health_path}"


def _pending_marker(workspace_root: Path, name: str) -> Path:
    return workspace_root / f".{_PROFILE.file_prefix}-promotion-{name}.json"


def _write_pending_promotion(marker: Path, name: str, backup_path: Path) -> None:
    """Records, on disk before the first rename, where the installation of `name` is about to go."""
    with open(marker, "w", encoding="utf-8") as stream:
        json.dump({"project": name, "backup": backup_path.name}, stream)
        stream.flush()
        os.fsync(stream.fileno())


def _restore_pending_promotions(workspace_root: Path) -> list[str]:
    """Puts back an installation that was moved aside by a promotion that never put the new one in its place."""
    actions: list[str] = []
    for marker in sorted(workspace_root.glob(f".{_PROFILE.file_prefix}-promotion-*.json")):
        try:
            record = json.loads(marker.read_text(encoding="utf-8"))
            name, backup = str(record["project"]), str(record["backup"])
        except (OSError, ValueError, KeyError, TypeError):
            continue  # unreadable: left in place for the operator
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name) or not re.fullmatch(re.escape(name) + r"\.backup-[0-9a-f]{8}", backup):
            continue
        path, saved = workspace_root / name, workspace_root / backup
        if not path.exists() and saved.is_dir():
            saved.rename(path)
            actions.append(f"{name}: the installation was put back from {backup}")
        marker.unlink(missing_ok=True)
    return actions


def recover_interrupted_promotions(workspace_root: Path) -> list[str]:
    """Heals any promotion this updater started and never finished - a crash, `kill -9`, power loss or a reboot between the
    two renames of clone_or_pull. Called at the start of install_or_update(). The SDK journal is used when it is installed;
    the marker this module writes itself works without it. Returns what was done (empty when nothing was pending)."""
    actions: list[str] = []
    if _HAS_DURABLE_JOURNAL:
        actions = list(_recover_promotions(PromotionJournal(workspace_root / _JOURNAL_FILENAME)))
    return actions + _restore_pending_promotions(workspace_root) + _set_aside_cut_installs(workspace_root)


def _first_install_marker(workspace_root: Path, name: str) -> Path:
    return workspace_root / f".{_PROFILE.file_prefix}-first-install-{name}"


def _set_aside_cut_installs(workspace_root: Path) -> list[str]:
    """Renames (never deletes) a checkout whose first build was cut: left in place, it would be listed as installed and up to date."""
    actions: list[str] = []
    prefix = f".{_PROFILE.file_prefix}-first-install-"
    for marker in sorted(workspace_root.glob(prefix + "*")):
        name = marker.name[len(prefix):]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name):
            continue
        path = workspace_root / name
        if path.is_dir():
            aside = workspace_root / f".{name}.incomplete-{uuid4().hex[:8]}"
            path.rename(aside)
            actions.append(f"{name}: its first installation was cut before the build ended; it was set aside as {aside.name}")
        marker.unlink(missing_ok=True)
    return actions


# Checked in this order - the first one that exists in the checkout is the
# one actually run. Covers every real name used across the 44 projects
# (see this module's own header comment) without needing a per-project
# override in registry.py for something this mechanical.
BUILD_TEST_SCRIPT_POSIX = "build-test.sh"
BUILD_TEST_SCRIPT_WINDOWS = "build-test.bat"

# The GUI consumes these events to show the same real work that the CLI does.
# A callback is deliberately optional: command-line users retain normal child
# process output, while the GUI captures it so Windows never needs a second
# terminal window merely to show a project's build output.
ProgressCallback = Callable[[str, str], None]


@dataclass
class InstallResult:
    ok: bool
    message: str
    output: str = ""


def _child_env() -> dict[str, str]:
    """Environment for every git command and build script: never let git or a
    credential helper stop and wait for someone to type, since no one is
    looking at a terminal when the GUI runs this."""
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GCM_INTERACTIVE"] = "never"
    return env


def _text(value: object) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value if isinstance(value, str) else ""


def _run(
    cmd: list[str], cwd: Path, *, capture_output: bool = False, timeout: float | None = None
) -> subprocess.CompletedProcess[str]:
    """Runs one child process and never raises for the usual failures: a
    missing executable comes back as exit 127 and a command that outlives
    `timeout` as exit 124, each with an explanation in stderr, so every caller
    reports it as an ordinary failed step instead of dying with a traceback."""
    env = _child_env()
    if cmd[0] != "git":  # a build or an installer of a repository has no use for the access token of whoever runs this
        env.pop("GITHUB_TOKEN", None)
        env.pop("GH_TOKEN", None)
    kwargs: dict[str, object] = {"cwd": str(cwd), "check": False, "env": env}
    if timeout is not None:
        kwargs["timeout"] = timeout
    if capture_output:
        # A tool may write names the code page of the console cannot hold: a character that cannot be decoded must not turn a finished
        # step into an error. git writes UTF-8 whatever that code page is, and in a list of file names (-z) a byte that is not UTF-8
        # has to come back as it was, so the file is still found.
        kwargs.update({"capture_output": True, "text": True, "errors": "replace"})
        if cmd[0] == "git":
            kwargs["encoding"] = "utf-8"
            if "-z" in cmd:
                kwargs["errors"] = "surrogateescape"
    # The GUI is started with pythonw on Windows. Do not let git or a child
    # build script create a surprise console while its output is captured for
    # the in-window checkpoint log.
    if capture_output and os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW  # type: ignore[attr-defined]
        # Ecosystem .bat files deliberately finish with `pause` when an
        # operator double-clicks them.  In the GUI they run as a child with
        # captured evidence instead, so provide one harmless newline and do
        # not leave a hidden child waiting forever for a keypress.
        kwargs["input"] = "\n"
    try:
        if timeout is not None and cmd[0] != "git":
            return _run_tree(cmd, kwargs)
        return subprocess.run(cmd, **kwargs)  # type: ignore[arg-type,call-overload]
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(
            cmd, 124, _text(exc.stdout), f"{_text(exc.stderr)}\ntimed out after {int(timeout or 0)} s".strip()
        )
    except OSError as exc:
        return subprocess.CompletedProcess(cmd, 127, "", f"could not run {cmd[0]}: {exc}")


def _kill_tree(process: subprocess.Popen) -> None:
    """Ends the child and everything it started: a build tool leaves grandchildren that would go on writing."""
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True, check=False, creationflags=subprocess.CREATE_NO_WINDOW)  # type: ignore[attr-defined]
        else:
            os.killpg(process.pid, signal.SIGKILL)
    except OSError:
        pass
    process.kill()


def _run_tree(cmd: list[str], kwargs: dict) -> subprocess.CompletedProcess[str]:
    """`subprocess.run` with a time limit that reaches the grandchildren (it only kills the direct child and then waits for their pipes)."""
    options = dict(kwargs)
    timeout = options.pop("timeout")
    options.pop("check", None)
    data = options.pop("input", None)
    if options.pop("capture_output", False):
        options["stdout"] = options["stderr"] = subprocess.PIPE
    if data is not None:
        options["stdin"] = subprocess.PIPE
    if os.name != "nt":
        options["start_new_session"] = True
    process = subprocess.Popen(cmd, **options)  # type: ignore[call-overload]
    try:
        out, err = process.communicate(data, timeout=timeout)
    except BaseException as exc:
        _kill_tree(process)
        try:
            out, err = process.communicate(timeout=10)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            out, err = None, None
        if isinstance(exc, subprocess.TimeoutExpired):
            raise subprocess.TimeoutExpired(cmd, timeout, out, err) from None
        raise
    return subprocess.CompletedProcess(cmd, process.returncode, out, err)


def _make_writable_and_retry(function: Callable[[str], object], target: str, *_ignored: object) -> None:
    """rmtree error handler: git leaves its pack and index files read-only on
    Windows, which makes every delete fail with a permission error. Make the
    file and its folder writable and try that one removal again."""
    try:
        os.chmod(target, stat.S_IRWXU)
        os.chmod(os.path.dirname(target) or ".", stat.S_IRWXU)
        function(target)
    except OSError:
        pass


def _rmtree_best_effort(path: Path) -> None:
    """Removes a staging directory this module created and no longer
    needs, tolerating the Windows-specific rough edges: a child process (git,
    or a project's own build-test.sh/.bat) can leave a file handle open
    for a brief moment even after that process has already exited, and git
    marks its pack files read-only. The read-only files are made writable and
    the whole removal is retried a few times with a short pause. This is
    always best-effort cleanup of OUR OWN temporary directory, never
    something that should fail the caller's own real result."""
    for attempt in range(5):
        try:
            if sys.version_info >= (3, 12):
                rmtree(path, onexc=_make_writable_and_retry)
            else:
                rmtree(path, onerror=_make_writable_and_retry)
        except FileNotFoundError:
            return
        except OSError:
            pass
        if not path.exists():
            return
        if attempt < 4:
            time.sleep(0.2)


class WorkspaceBusyError(RuntimeError):
    """Another updater process is working in this workspace right now."""


class WorkspaceLock:
    """Exclusive, non-blocking lock on one file in the workspace. Two windows,
    a window and the command line, or this tool and a canary deploy by another
    tool all go through the same promotion renames and the same journal file;
    only one of them may do that at a time."""

    def __init__(self, workspace_root: Path):
        self._path = workspace_root / LOCK_FILENAME
        self._handle = None

    def acquire(self) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        handle = open(self._path, "a+b")  # noqa: SIM115 - kept open for as long as the lock is held
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)  # type: ignore[attr-defined]
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            handle.close()
            raise WorkspaceBusyError(
                f"another install or update is already running in {self._path.parent}"
            ) from exc
        self._handle = handle  # type: ignore[assignment]

    def release(self) -> None:
        handle, self._handle = self._handle, None
        if handle is None:
            return
        try:
            if os.name == "nt":
                import msvcrt

                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            handle.close()


def _checkpoint(progress: ProgressCallback | None, phase: str, message: str) -> None:
    if progress is not None:
        progress(phase, message)


# well-known
# build-artifact directory names, never carried over by
# _carry_over_local_data() below even though git genuinely considers
# them untracked/ignored - always safe to regenerate, and carrying them
# over would risk a large, slow copy that also contaminates the staging
# clone's own freshly-verified build with stale artifacts. Same real
# convention this ecosystem's own generic tools/build_test.py already
# excludes when walking a checkout.
_NEVER_CARRIED_OVER_DIR_NAMES = {
    ".git", "node_modules", "build", "target", ".venv", "venv",
    "__pycache__", ".next", ".cache", ".pytest_cache", ".mypy_cache",
}


def _real_untracked_paths(path: Path) -> list[str]:
    """Returns every real path (relative to `path`) this checkout's own
    git considers untracked OR ignored (`git status`'s own `??`/`!!`
    codes) - the exact real local-data shape needs carried over
    into a staging clone, which `git clone --local` never copies (it
    only ever copies the committed object database). Deliberately never
    includes a modified TRACKED file - a genuinely dirty working tree on
    a tracked file already fails clone_or_pull's own `git merge
    --ff-only` step separately, a different real problem this is not
    trying to solve."""
    result = _run(
        # "matching" lists an ignored folder as itself (`web/node_modules/`)
        # instead of folding it into its parent (`web/`), so a build
        # directory nested inside a folder with real data is still recognised.
        ["git", "status", "--porcelain", "--ignored=matching", "-z"],
        cwd=path, capture_output=True, timeout=GIT_TIMEOUT_S,
    )
    if result.returncode != 0 or not result.stdout:
        return []
    paths: list[str] = []
    for entry in result.stdout.split("\0"):
        if len(entry) < 4:
            continue
        status_code, rel_path = entry[:2], entry[3:]
        if status_code in ("??", "!!"):
            paths.append(rel_path)
    return paths


class DirtyCheckError(RuntimeError):
    """(shared with HYDRA-UMC-OPS-AGENT's own sibling helper): `git
    status` itself failed to run against a checkout (not a git
    repository, git missing from PATH, a permissions/IO error, ...) -
    see `_tracked_dirty_paths()`'s own docstring for why this must never
    be read as "no dirty files found". Nothing was touched."""


def _tracked_dirty_paths(path: Path) -> list[str]:
    """Returns every real path (relative to `path`) this checkout's own
    git considers a TRACKED file with a real uncommitted change - staged
    or not (`git status --porcelain`'s own status codes other than
    `??`/`!!`, which _real_untracked_paths() already owns).

    this
    module's own docstring used to claim "a real local edit... fails
    loudly with git's own error instead of being silently discarded" -
    true only for the older verify_build=False in-place `git merge
    --ff-only` path. Once moved the default (verify_build=True)
    flow to an isolated staging clone, that claim silently stopped being
    true: `git clone --local` only ever copies the COMMITTED object
    database, so a real uncommitted edit to an already-tracked file
    lives ONLY in `path`'s own working tree and is invisible to the
    fresh, clean staging clone - its own `git merge --ff-only` always
    succeeds (nothing there conflicts), the build succeeds, and
    promotion renames the dirty original aside to `.backup`, so the
    real edit survives only there while this function's own caller
    still reports `ok=True`. Checked explicitly, upfront, so this can
    fail loudly again before any staging work happens at all - matching
    what the docstring already promised.

    (P0, shared with OPS-AGENT's own sibling helper): a `git
    status` that fails to even RUN (returncode != 0) used to be treated
    exactly like "ran fine, found nothing dirty" - the one real
    uncommitted edit this function exists to catch became invisible the
    moment the check itself broke. Raises DirtyCheckError instead: not
    being able to verify clean is not the same as clean."""
    result = _run(
        ["git", "status", "--porcelain", "-z"],
        cwd=path, capture_output=True, timeout=GIT_TIMEOUT_S,
    )
    if result.returncode != 0:
        raise DirtyCheckError(
            f"could not verify {path} has no uncommitted changes - `git status` itself failed "
            f"(exit {result.returncode}): {result.stderr.strip() or '(no stderr)'}"
        )
    if not result.stdout:
        return []
    paths: list[str] = []
    for entry_text in result.stdout.split("\0"):
        if len(entry_text) < 4:
            continue
        status_code, rel_path = entry_text[:2], entry_text[3:]
        if status_code in ("??", "!!"):
            continue  # real untracked/ignored data - _carry_over_local_data()'s own concern, not a rejection reason
        paths.append(rel_path)
    return paths


class CarryOverError(RuntimeError):
    """A local data file could not be copied into the candidate checkout."""


def _is_junction(path: Path) -> bool:
    """A Windows directory junction: `is_symlink()` is False for it, and copying it would take the data off the other disk into a copy."""
    if os.name != "nt":
        return False
    try:
        info = os.lstat(path)
    except OSError:
        return False
    return getattr(info, "st_reparse_tag", 0) == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)


def _remake_junction(source: Path, destination: Path) -> None:
    import _winapi  # noqa: PLC0415

    target = os.readlink(source)
    if target.startswith("\\\\?\\"):
        target = target[4:]
    if destination.exists():
        if _is_junction(destination):
            os.rmdir(destination)  # removes the link only
        else:
            raise OSError(f"{destination} exists and is not a junction")
    _winapi.CreateJunction(target, str(destination))  # type: ignore[attr-defined]


def _ignore_and_remake_junctions(source_root: Path, destination_root: Path) -> Callable[[str, list[str]], set[str]]:
    """The `ignore` of `copytree`: skips the build folders and remakes, instead of following, the junctions found on the way."""
    skip = ignore_patterns(*_NEVER_CARRIED_OVER_DIR_NAMES)

    def ignore(folder: str, names: list[str]) -> set[str]:
        ignored = set(skip(folder, names))
        for name in set(names) - ignored:
            child = Path(folder) / name
            if _is_junction(child):
                target = destination_root / child.relative_to(source_root)
                target.parent.mkdir(parents=True, exist_ok=True)
                _remake_junction(child, target)
                ignored.add(name)
        return ignored

    return ignore


def _carry_over_local_data(old_path: Path, staging_path: Path, *, progress: ProgressCallback | None = None) -> None:
    """Copies every real untracked/ignored file or directory from
    `old_path` into `staging_path` before the candidate is built or
    promoted.

    a real
    project's own operational data living inside its checkout (`data/
    settings.json`, `data/users.json`, a real sqlite file, TLS material a
    project generated for itself, ...) is exactly the shape of file `git
    clone --local` never copies at all - it only ever copies the
    committed object database. Reproduced with a real untracked file
    dropped into a real git checkout before an update: the promoted
    checkout was missing it entirely afterward, while the (kept, never
    deleted) `.backup` checkout still had it - a real, silent data loss
    on every update of a project that keeps any real local state inside
    its own checkout, which describes most services in this ecosystem
    (see this module's own header comment on why relocating that data
    outside every checkout entirely is real, separate, future work this
    fix does not attempt)."""
    carried = 0
    for rel_path in _real_untracked_paths(old_path):
        # Regenerable build output is skipped wherever it sits in the path
        # (`web/node_modules`, `clients/python/.venv`, `src/x/__pycache__`...),
        # not only at the top level.
        if any(part in _NEVER_CARRIED_OVER_DIR_NAMES for part in rel_path.rstrip("/").split("/")):
            continue
        source = old_path / rel_path
        if not source.exists() and not source.is_symlink():
            continue  # a real race (removed between `git status` and now) - nothing left to carry
        destination = staging_path / rel_path
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            if _is_junction(source):
                _remake_junction(source, destination)
            elif source.is_dir() and not source.is_symlink():
                # symlinks=True: a link is recreated as a link, never followed
                # into whatever (possibly huge, possibly outside) it points at.
                copytree(
                    source, destination, symlinks=True, dirs_exist_ok=True,
                    ignore=_ignore_and_remake_junctions(source, destination),
                )
            else:
                copy2(source, destination, follow_symlinks=False)
        except OSError as exc:
            raise CarryOverError(
                f"could not carry the local file {rel_path!r} over to the new checkout "
                f"({type(exc).__name__}: {exc}) - it may belong to another user or be in use"
            ) from exc
        carried += 1
    if carried:
        _checkpoint(
            progress, "validation",
            f"Carried {carried} real local data file(s)/director(y/ies) from the installed checkout into the verified candidate.",
        )


def _validated_manifest_text(text: str, entry: ProjectEntry) -> ProjectManifest:
    """Parse the repository-owned manifest used as an update precondition.

    The updater never treats a Git revision as deployable merely because it
    can be fetched. It must still identify itself as the project selected by
    the operator and retain a valid public manifest.
    """
    return parse_manifest(text, expected_name=entry.name)


def _version_tuple(manifest: ProjectManifest) -> tuple[int, int, int, int]:
    parts = [int(part) for part in manifest.version.split(".")]
    parts += [0] * (4 - len(parts))  # a missing fourth component compares as 0
    return tuple(parts)  # type: ignore[return-value]


def _manifest_from_revision(path: Path, revision: str, entry: ProjectEntry) -> ProjectManifest:
    """Read a manifest from Git without modifying the working tree."""
    result = _run(
        ["git", "show", f"{revision}:{_PROFILE.manifest_file}"],
        cwd=path,
        capture_output=True,
        timeout=GIT_TIMEOUT_S,
    )
    if result.returncode != 0:
        raise ManifestValidationError(f"candidate revision has no readable {_PROFILE.manifest_file}")
    return _validated_manifest_text(result.stdout, entry)


def _local_only_commits(path: Path) -> list[str] | None:
    """One-line summaries of the commits in `path` that the just-fetched
    FETCH_HEAD does not contain. A checkout that carries such a commit can
    never be fast-forwarded, whatever the working tree looks like."""
    result = _run(
        ["git", "log", "--oneline", "-n", "50", "FETCH_HEAD..HEAD"],
        cwd=path, capture_output=True, timeout=GIT_TIMEOUT_S,
    )
    if result.returncode != 0:
        return None
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def _is_ahead_of(path: Path, commit: str) -> bool:
    """True when HEAD holds `commit` and at least one commit more: moving to `commit` would go back to older code."""
    head = _run(["git", "rev-parse", "HEAD"], cwd=path, capture_output=True, timeout=GIT_TIMEOUT_S)
    if head.returncode != 0 or head.stdout.strip() == commit:
        return False
    return _run(["git", "merge-base", "--is-ancestor", commit, "HEAD"], cwd=path, capture_output=True, timeout=GIT_TIMEOUT_S).returncode == 0


def _untracked_clashes(path: Path, revision: str) -> list[str] | None:
    """Files that `revision` adds where the checkout already has something of its own with other content; None when unknown."""
    listed: list[dict[str, str]] = []
    for ref in ("HEAD", revision):
        result = _run(["git", "ls-tree", "-r", "-z", ref], cwd=path, capture_output=True, timeout=GIT_TIMEOUT_S)
        if result.returncode != 0:
            return None
        files = {}
        for item in result.stdout.split("\0"):
            meta, _, name = item.partition("\t")
            if name:
                files[name] = meta.split()[2]
        listed.append(files)
    tracked, incoming = listed
    clashes: set[str] = set()
    for name, blob in incoming.items():
        if name in tracked or any(part in _NEVER_CARRIED_OVER_DIR_NAMES for part in name.split("/")[:-1]):
            continue
        parts = name.split("/")
        for depth in range(1, len(parts)):
            parent = "/".join(parts[:depth])
            if parent not in tracked and os.path.isfile(path / parent):
                clashes.add(parent)
        if os.path.lexists(path / name):
            same = _run(["git", "hash-object", "--", name], cwd=path, capture_output=True, timeout=GIT_TIMEOUT_S)
            if same.returncode != 0 or same.stdout.strip() != blob:
                clashes.add(name)
    return sorted(clashes)


def _is_running_from(path: Path) -> bool:
    """True when this very process was started from inside `path`."""
    try:
        Path(__file__).resolve().relative_to(path.resolve())
    except ValueError:
        return False
    return True


@dataclass(frozen=True)
class PinSpec:
    """A pinned target for one install or update (a version train): install exactly `commit`, not the head.

    The commit must be part of the published history of the remote, the manifest at that commit must name `version`
    when one is given, and its sha256 must be `manifest_sha256` when one is given. `allow_downgrade` lifts the
    anti-rollback rule for this one target (a train going back to the previous train). `signed_train` says the pin comes
    from a train whose signature was checked against the pinned key, which stands for the signature of the commit."""

    commit: str
    version: str | None = None
    manifest_sha256: str | None = None
    allow_downgrade: bool = False
    signed_train: bool = False
    #: The release tag this commit was published under, when the pin comes from a release.
    tag: str | None = None


def _check_pin(path: Path, pin: PinSpec, entry: ProjectEntry, upstream: str) -> tuple[ProjectManifest | None, str | None]:
    """Validate a pin against the fetched repository at `path`. Returns (manifest, None) or (None, the reason)."""
    resolved = _run(["git", "rev-parse", "--verify", "--quiet", f"{pin.commit}^{{commit}}"], cwd=path, capture_output=True, timeout=GIT_TIMEOUT_S)
    if resolved.returncode != 0 or not resolved.stdout.strip():
        return None, f"commit {pin.commit[:12]} of the train is not in the repository"
    if resolved.stdout.strip() != pin.commit:
        return None, f"commit {pin.commit[:12]} of the train is not a full commit id"
    ancestor = _run(["git", "merge-base", "--is-ancestor", pin.commit, upstream], cwd=path, capture_output=True, timeout=GIT_TIMEOUT_S)
    if ancestor.returncode != 0:
        return None, f"commit {pin.commit[:12]} of the train is not part of the published history of {entry.name}"
    try:
        manifest = _manifest_from_revision(path, pin.commit, entry)
    except ManifestValidationError as exc:
        return None, f"the manifest at commit {pin.commit[:12]} failed validation: {exc}"
    if pin.version is not None and manifest.version != pin.version:
        return None, f"the train lists {entry.name} v{pin.version} but commit {pin.commit[:12]} is v{manifest.version}"
    if pin.manifest_sha256 is not None:
        shown = subprocess.run(
            ["git", "show", f"{pin.commit}:{_PROFILE.manifest_file}"], cwd=path, capture_output=True, timeout=GIT_TIMEOUT_S, check=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
        )
        if shown.returncode != 0 or hashlib.sha256(shown.stdout).hexdigest() != pin.manifest_sha256:
            return None, f"the manifest digest at commit {pin.commit[:12]} does not match the one in the train"
    return manifest, None


def resolve_train_pin(entry: ProjectEntry) -> PinSpec:
    """The commit and version that the version train of the settings lists for this repository, as a pin. Raises ReleaseError.

    The train is read on every call and must be well formed (and signed while signatures are required); a repository the
    train does not list is refused, so a train never installs a mix of its own versions and other heads."""
    from . import train, train_signing  # the train module imports this one

    train_file = settings.get_train_file()
    if not train_file:
        raise ReleaseError("train_nofile", "install_from_train is on but no train_file is set in the settings")
    try:
        if not train_signing.signatures_explicitly_off():  # signed unless the operator said otherwise, whatever the trains switch
            wanted = train.load_signed_train(Path(train_file), train_signing.configured_public_key())
        else:
            wanted = train.load_train(Path(train_file))
    except train.TrainError as exc:
        raise ReleaseError("train_unusable", f"the version train cannot be used: {exc}", reason=str(exc)) from exc
    repo = wanted.by_name().get(entry.name)
    if repo is None:
        raise ReleaseError("train_missing", f"{entry.name} is not listed in the version train {wanted.name}", repo=entry.name)
    return PinSpec(commit=repo.commit, version=repo.version, manifest_sha256=repo.manifest_sha256, signed_train=wanted.signed)


def resolve_release_pin(entry: ProjectEntry) -> PinSpec:
    """The commit of the latest release of the channel in the settings ("stable" unless "pruebas" is saved) as a pin. Raises ReleaseError.

    With `install_from_train` on, the pin is the one the version train lists for this repository (see `resolve_train_pin`)."""
    if settings.get_install_from_train():
        return resolve_train_pin(entry)
    info = release_channel.resolve_latest(entry.name, settings.get_release_channel())
    return PinSpec(commit=info.commit, version=info.version if info.plain else None, tag=info.tag)


def clone_or_pull(
    entry: ProjectEntry,
    workspace_root: Path,
    *,
    verify_build: bool = True,
    progress: ProgressCallback | None = None,
    pin: PinSpec | None = None,
) -> InstallResult:
    """git clone if this project isn't checked out yet under
    workspace_root, otherwise `git -C <path> fetch` followed by a real
    `git merge --ff-only FETCH_HEAD` - never a force-push-style reset.
    Before that fast-forward, the updater validates the fetched revision's
    repository-owned manifest and rejects a lower version, so an update
    cannot silently become a rollback. A real local edit a developer made
    (this tool is meant to also run on a dev machine, not only the real
    CM5) fails loudly instead of being silently discarded - explicitly
    checked upfront (see _tracked_dirty_paths()'s own docstring for why
    this can no longer be left to git's own `merge --ff-only` error:
    that used to be true, but stopped being true the moment verify_build
    defaulted to the isolated staging-clone flow below, ).

    (P1):
    updating an EXISTING checkout used to merge the candidate straight
    into `path`, then leave building it to a separate step
    (install_or_update's own run_build_script call) - a build failure
    there left new sources merged into `path` sitting next to the
    PREVIOUS build's artifacts, an inconsistent install with no rollback.
    With verify_build=True (the default), the candidate is instead
    cloned+merged+built in a fully independent staging clone FIRST -
    `path` is never touched at all until that build actually succeeds -
    then promoted into place via two back-to-back directory renames
    (each individually atomic on the same filesystem; the previous
    installation is kept, not deleted, at `<name>.backup`, so an
    operator can restore it by hand if the new version misbehaves
    despite building fine). A build failure - or a crash, full disk, or
    diverged/dirty checkout at any point before that final promotion -
    leaves `path` completely untouched and still the operative
    installation. verify_build=False skips all of this and restores the
    exact old in-place-merge behavior, for a caller that intentionally
    doesn't want a build (matching install_or_update's own `build=False`
    path)."""
    path = workspace_root / entry.name
    _checkpoint(progress, "preflight", "Validating the selected workspace and project manifest.")
    if not path.exists():
        # Clone to a sibling staging path first.  A failed network transfer or
        # malformed remote must not leave a partial directory that the next
        # operator run mistakes for a real installation.  rename() is atomic
        # inside workspace_root and we never remove a path we did not create.
        staging_path = workspace_root / f".{entry.name}.clone-{uuid4().hex}"
        _checkpoint(progress, "source", "Cloning the selected repository into a safe staging directory.")
        result = _run(
            ["git", "clone", github_repo_url(entry), str(staging_path)],
            cwd=workspace_root,
            capture_output=progress is not None,
            timeout=GIT_TIMEOUT_S,
        )
        if result.returncode != 0:
            _rmtree_best_effort(staging_path)
            return InstallResult(False, f"git clone failed (exit {result.returncode})", _command_output(result))
        try:
            _checkpoint(progress, "validation", "Validating the fetched repository manifest before deployment.")
            _manifest_from_revision(staging_path, "HEAD", entry)
        except ManifestValidationError as exc:
            _rmtree_best_effort(staging_path)
            return InstallResult(False, f"cloned checkout failed manifest validation: {exc}")
        if pin is not None:
            # A train installs its own commit, not the head: check it against the cloned history, then put the
            # staged checkout on it (the branch stays where it is named, so a later plain update still works).
            _checkpoint(progress, "validation", "Checking the commit of the train against the cloned history.")
            _, problem = _check_pin(staging_path, pin, entry, "HEAD")
            if problem is None:
                moved = _run(["git", "reset", "--hard", "--quiet", pin.commit], cwd=staging_path, capture_output=True, timeout=GIT_TIMEOUT_S)
                if moved.returncode != 0:
                    problem = f"could not check out commit {pin.commit[:12]} (exit {moved.returncode})"
            if problem is not None:
                _rmtree_best_effort(staging_path)
                return InstallResult(False, f"{problem} - nothing was installed")
        if _needs_commit_signature(pin):
            # The first install runs the project's own build-test script just
            # like an update does, so it goes through the same gate: nothing
            # unsigned is moved into place, let alone built.
            _checkpoint(progress, "signature", "Verifying the signature of the cloned commit before running anything it brings.")
            signed, signature_detail = _verify_pinned(staging_path, "HEAD", pin)
            if not signed:
                _rmtree_best_effort(staging_path)
                return InstallResult(
                    False,
                    f"the cloned commit has no valid signature (one is required unless {REQUIRE_SIGNED_ENV}=0 or the saved setting says otherwise) - "
                    "nothing was built or run, and nothing was installed",
                    signature_detail,
                )
        if path.exists():
            _rmtree_best_effort(staging_path)
            return InstallResult(False, f"{path} appeared while cloning - not replacing it")
        try:
            staging_path.replace(path)
        except OSError as exc:
            _rmtree_best_effort(staging_path)
            return InstallResult(False, f"could not move the cloned checkout into place: {type(exc).__name__}: {exc}")
        _checkpoint(progress, "validation", "Manifest accepted; staged checkout promoted without replacing other files.")
        return InstallResult(True, f"Cloned into {path}")

    if not (path / ".git").is_dir():
        return InstallResult(False, f"{path} exists but isn't a git checkout - not touching it")

    try:
        _checkpoint(progress, "preflight", "Validating the installed repository manifest.")
        installed = _manifest_from_revision(path, "HEAD", entry)
    except ManifestValidationError as exc:
        return InstallResult(False, f"installed checkout failed manifest validation: {exc}")

    # refuse upfront, before any fetch/staging work, if a real
    # tracked file has a genuine uncommitted edit - see
    # _tracked_dirty_paths()'s own docstring for exactly why the
    # staging-clone flow below can no longer be trusted to catch this
    # itself. Applies to both verify_build values - a caller intending
    # the older in-place-merge path (verify_build=False) never wanted
    # a real local edit silently discarded either.
    try:
        dirty = _tracked_dirty_paths(path)
    except DirtyCheckError as exc:
        return InstallResult(False, str(exc))
    if dirty:
        preview = ", ".join(dirty[:5]) + (f" (+{len(dirty) - 5} more)" if len(dirty) > 5 else "")
        return InstallResult(
            False,
            f"{path} has uncommitted change(s) to real tracked file(s): {preview} - refusing to update; "
            "commit, stash, or discard them first so an update can never silently discard real local work",
        )

    # Fetch first and inspect FETCH_HEAD before changing the operator's
    # working tree. This prevents a malformed or older remote manifest from
    # becoming an installed downgrade merely because Git can fast-forward it.
    if pin is not None and pin.tag:
        # An update that fetches a branch does not bring every tag; a failure here is reported by the signature check.
        # Before the branch fetch: the last fetch is what FETCH_HEAD names.
        _run(["git", "fetch", "--quiet", "origin", f"+refs/tags/{pin.tag}:refs/tags/{pin.tag}"], cwd=path, capture_output=True, timeout=GIT_TIMEOUT_S)
    _checkpoint(progress, "source", "Fetching the remote candidate without changing the local checkout.")
    result = _run(
        ["git", "fetch", "--quiet", "origin", "HEAD"],
        cwd=path,
        capture_output=progress is not None,
        timeout=GIT_TIMEOUT_S,
    )
    if result.returncode != 0:
        return InstallResult(
            False,
            f"git fetch failed (exit {result.returncode}) - remote unavailable or authentication failed?",
            _command_output(result),
        )
    try:
        _checkpoint(progress, "validation", "Checking the candidate manifest and anti-rollback rule.")
        candidate = _manifest_from_revision(path, "FETCH_HEAD", entry)
    except ManifestValidationError as exc:
        return InstallResult(False, f"remote candidate failed manifest validation: {exc}")
    if pin is not None:
        pinned, problem = _check_pin(path, pin, entry, "FETCH_HEAD")
        if pinned is None:
            return InstallResult(False, f"{problem}; {path} was not modified")
        candidate = pinned
    if _version_tuple(candidate) < _version_tuple(installed) and not (pin is not None and pin.allow_downgrade):
        return InstallResult(
            False,
            f"remote candidate v{candidate.version} is older than installed v{installed.version}; anti-rollback refused update",
        )

    local_only = _local_only_commits(path)
    if local_only is None:
        return InstallResult(False, f"could not tell whether {path} has local commits (`git log` failed); {path} was not modified")
    if local_only:
        listing = "; ".join(local_only[:5]) + (f" (+{len(local_only) - 5} more)" if len(local_only) > 5 else "")
        return InstallResult(
            False,
            f"git merge --ff-only failed: {path} has {len(local_only)} local commit(s) that the upstream does not have "
            f"({listing}), so the update cannot be a fast-forward - move those commits to a branch of their own or "
            f"discard them; {path} was not modified",
        )
    if pin is not None and not pin.allow_downgrade and _is_ahead_of(path, pin.commit):
        return InstallResult(
            True,
            f"{path} is already ahead of v{candidate.version} (commit {pin.commit[:12]}): it holds that commit and newer ones, so nothing was changed",
        )
    clashes = _untracked_clashes(path, pin.commit if pin is not None else "FETCH_HEAD")
    if clashes is None:
        return InstallResult(False, f"could not compare the files of {path} with the new version; {path} was not modified")
    if clashes:
        preview = ", ".join(clashes[:5]) + (f" (+{len(clashes) - 5} more)" if len(clashes) > 5 else "")
        return InstallResult(
            False,
            f"the new version brings file(s) that already exist in {path} and are not tracked there: {preview} - move them "
            "elsewhere first; an update never overwrites a local file",
        )
    if _is_running_from(path) and sys.platform == "win32":
        return InstallResult(
            False,
            f"{entry.name} is running from {path}, and Windows cannot replace a folder that is in use - close it and "
            "run the update from a copy of the updater that lives outside this checkout",
        )

    if not verify_build:
        if _needs_commit_signature(pin):
            # The same gate as the first install and the staged update: an unsigned commit is not moved onto the installed checkout.
            _checkpoint(progress, "signature", "Verifying the signature of the accepted candidate before it replaces the installed checkout.")
            signed, signature_detail = _verify_pinned(path, pin.commit if pin is not None else "FETCH_HEAD", pin)
            if not signed:
                return InstallResult(
                    False,
                    f"the accepted commit has no valid signature (one is required unless {REQUIRE_SIGNED_ENV}=0 or the saved setting says otherwise) - nothing was changed",
                    signature_detail,
                )
        _checkpoint(progress, "validation", "Applying the accepted candidate with a fast-forward-only merge.")
        result = _run(
            ["git", "reset", "--hard", "--quiet", pin.commit] if pin is not None else ["git", "merge", "--ff-only", "FETCH_HEAD"],
            cwd=path,
            capture_output=progress is not None,
            timeout=GIT_TIMEOUT_S,
        )
        if result.returncode != 0:
            return InstallResult(
                False,
                f"git merge --ff-only failed (exit {result.returncode}) - local changes or a diverged branch?",
                _command_output(result),
            )
        return InstallResult(True, f"Pulled latest into {path}")

    # prove the candidate actually builds in a fully independent
    # staging clone BEFORE touching `path` at all - see this function's
    # own docstring. Resolved as a real SHA (not the name "FETCH_HEAD",
    # which means something different in every repo) BEFORE staging even
    # exists: `path`'s FETCH_HEAD already names this exact commit, and
    # `git clone --local` below copies `path`'s whole object database, so
    # that commit is already a real, present object in the staging clone
    # even though nothing there points to it yet - no second fetch
    # needed, and no dependency on staging's own "origin" (which `git
    # clone` would otherwise point at `path` itself, not path's real
    # upstream - fetching "origin" there would silently fetch nothing
    # new and validate the WRONG, stale candidate).
    candidate_sha = pin.commit if pin is not None else _run(
        ["git", "rev-parse", "FETCH_HEAD"], cwd=path, capture_output=True, timeout=GIT_TIMEOUT_S
    ).stdout.strip()
    if not candidate_sha:
        return InstallResult(False, f"could not resolve the fetched candidate to a real commit; {path} was not modified")

    shortage = disk_shortage(path, workspace_root)
    if shortage:
        return InstallResult(False, f"{shortage}; {path} was not modified")
    staging_path = workspace_root / f".{entry.name}.update-{uuid4().hex}"
    _checkpoint(progress, "source", "Cloning the installed checkout into an isolated staging area for verification.")
    # The staging checkout gets a full copy of the repository of the installed one, not a clone of it: a clone drops the
    # stashes, the local branches, the local configuration and the hooks, and the promoted checkout replaces the installed
    # one. A copy (no hardlinks) also stays a fully independent directory that can always be cleaned up.
    try:
        staging_path.mkdir()
        shutil.copytree(path / ".git", staging_path / ".git", symlinks=True)
    except (OSError, shutil.Error) as exc:
        _rmtree_best_effort(staging_path)
        return InstallResult(False, f"could not create a staging clone for verification ({type(exc).__name__}: {exc}); {path} was not modified")
    # A configured work tree would make git write outside the staging folder.
    _run(["git", "config", "--local", "--unset-all", "core.worktree"], cwd=staging_path, capture_output=True, timeout=GIT_TIMEOUT_S)
    result = _run(["git", "reset", "--hard", "--quiet", "HEAD"], cwd=staging_path, capture_output=True, timeout=GIT_TIMEOUT_S)
    if result.returncode != 0:
        _rmtree_best_effort(staging_path)
        return InstallResult(
            False,
            f"could not create a staging clone for verification (exit {result.returncode}); {path} was not modified",
            _command_output(result),
        )
    if _run(["git", "remote", "get-url", "origin"], cwd=staging_path, capture_output=True, timeout=GIT_TIMEOUT_S).returncode != 0:
        _run(["git", "remote", "add", "origin", github_repo_url(entry)], cwd=staging_path, capture_output=True, timeout=GIT_TIMEOUT_S)

    # carry
    # over the installed checkout's own real local data BEFORE building/
    # promoting - see _carry_over_local_data()'s own docstring for the
    # real gap this closes. Done before the build below (not merely
    # before promotion) so a build-test script that reads this project's
    # own real local files during verification sees the same real data
    # the promoted checkout will actually run against.
    try:
        _carry_over_local_data(path, staging_path, progress=progress)
    except CarryOverError as exc:
        _rmtree_best_effort(staging_path)
        return InstallResult(False, f"{exc}; {path} was not modified")

    _checkpoint(progress, "validation", "Applying the accepted candidate in the isolated staging clone.")
    result = _run(
        ["git", "reset", "--hard", "--quiet", candidate_sha] if pin is not None else ["git", "merge", "--ff-only", candidate_sha],
        cwd=staging_path, capture_output=progress is not None, timeout=GIT_TIMEOUT_S,
    )
    if result.returncode != 0:
        _rmtree_best_effort(staging_path)
        return InstallResult(
            False,
            f"git merge --ff-only failed (exit {result.returncode}) in a staging clone - local changes or a diverged branch? {path} was not modified.",
            _command_output(result),
        )

    if _needs_commit_signature(pin):
        _checkpoint(progress, "signature", "Verifying the signature of the candidate commit before running anything it brings.")
        signed, signature_detail = _verify_pinned(staging_path, "HEAD", pin)
        if not signed:
            _rmtree_best_effort(staging_path)
            return InstallResult(
                False,
                f"candidate commit {candidate_sha[:12]} has no valid signature (one is required unless {REQUIRE_SIGNED_ENV}=0 or the saved setting says otherwise) - "
                f"nothing was built or run, and {path} was left completely untouched",
                signature_detail,
            )
    _checkpoint(progress, "build", "Building and verifying the candidate in isolation before touching the live installation.")
    build_result = _run_build_script_at(staging_path, progress=progress)
    if not build_result.ok:
        _rmtree_best_effort(staging_path)
        return InstallResult(
            False,
            f"candidate build failed - {path} was left completely untouched and remains the operative installation: {build_result.message}",
            build_result.output,
        )

    # The build can take many minutes and the installed program may have saved data meanwhile: copy it again, now.
    try:
        _carry_over_local_data(path, staging_path, progress=progress)
    except CarryOverError as exc:
        _rmtree_best_effort(staging_path)
        return InstallResult(False, f"{exc}; {path} was not modified", build_result.output)

    # The one real promotion step: swap the previous installation aside
    # (kept, never deleted - see this function's own docstring) and move
    # the proven-buildable staging clone into its place. Both are plain
    # directory renames on the same filesystem/volume, so each one
    # individually is atomic; the only remaining unsafe window is the
    # brief gap between these two renames (a crash exactly there would
    # leave `path` genuinely missing) - vastly narrower than before,
    # where the unsafe window spanned the entire build.
    #
    # (P1; honest,
    # bounded mitigation, not the full transactional journal/rollback
    # the finding's own acceptance criteria describes - that needs
    # designing once, shared with HYDRA-UMC-OPS-AGENT's own
    # canary_deploy.py, as real, separate future work): two real gaps
    # are closed here. First, `backup_path` is unique per attempt
    # (`.backup-<uuid>`, as in OPS-AGENT), never overwriting an earlier
    # backup: reusing one fixed name would make a second install after a
    # first one failed partway silently delete the ONLY recoverable copy
    # of the previous installation before even attempting the new
    # promotion. Second, a crash or
    # exception in the narrow gap between the two renames would leave
    # NO active checkout at `path` at all, so there is a best-effort
    # self-heal: if the second rename fails, this
    # immediately tries to rename the backup back to `path` so a real
    # installation still exists, rather than silently leaving neither a
    # live checkout nor a clear indication of which path holds the real
    # one.
    backup_path = workspace_root / f"{entry.name}.backup-{uuid4().hex[:8]}"
    # P01/a durable journal entry, written to disk BEFORE the
    # first real rename, so recover_interrupted_promotions() can heal
    # this promotion even if the process itself dies right here - the
    # in-process self-heal below still runs unconditionally either way,
    # this is additive, never a replacement for it. journal is None
    # (never referenced past this point) when hydra-umc-sdk isn't
    # installed - see this module's own header comment.
    health_check_url = _health_check_url_for(entry)
    journal = PromotionJournal(workspace_root / _JOURNAL_FILENAME) if _HAS_DURABLE_JOURNAL else None
    promotion_id = journal.begin(entry.name, path, staging_path, backup_path, health_check_url=health_check_url).promotion_id if journal else None
    _checkpoint(progress, "validation", "Promoting the verified candidate; the previous installation is kept as a backup.")
    marker = _pending_marker(workspace_root, entry.name)
    try:
        _write_pending_promotion(marker, entry.name, backup_path)
    except OSError as exc:
        _rmtree_best_effort(staging_path)
        return InstallResult(False, f"could not record the promotion ({type(exc).__name__}: {exc}); {path} was not modified", build_result.output)
    try:
        path.rename(backup_path)
    except OSError as exc:
        # Typically Windows: a program (a service, a terminal, an editor, an
        # antivirus scan) has a file of the installed checkout open. Nothing
        # has moved, so the installation is exactly as it was.
        _rmtree_best_effort(staging_path)
        marker.unlink(missing_ok=True)
        if journal:
            journal.complete(promotion_id)  # type: ignore[arg-type]
        return InstallResult(
            False,
            f"could not move the installed {path} aside ({type(exc).__name__}: {exc}) - close every program that is "
            f"using it and try again; the installation was left exactly as it was",
            build_result.output,
        )
    _stamp(backup_path)
    if journal:
        journal.advance(promotion_id, PromotionPhase.BACKED_UP)  # type: ignore[arg-type]
    try:
        staging_path.rename(path)
    except OSError as exc:
        try:
            backup_path.rename(path)
        except OSError:
            return InstallResult(
                False,
                f"promotion failed AND the self-heal restore also failed - {path} may not exist right now; "
                f"the previous installation should still be recoverable at {backup_path}: {exc}",
                build_result.output,
            )
        marker.unlink(missing_ok=True)
        if journal:
            # The in-process self-heal above already fully resolved this -
            # nothing left for a later recover_interrupted_promotions()
            # call to do.
            journal.complete(promotion_id)  # type: ignore[arg-type]
        return InstallResult(
            False,
            f"promotion failed (exit path unavailable: {exc}) - restored the previous installation at {path}; "
            f"the verified candidate is still available at {staging_path} for manual inspection",
            build_result.output,
        )
    marker.unlink(missing_ok=True)
    if journal:
        journal.advance(promotion_id, PromotionPhase.PROMOTED)  # type: ignore[arg-type]
    sha_label = candidate_sha[:12]
    # The promoted checkout gets its own fresh .venv; the previous one stays inside the backup.
    if recreate_venv_enabled():
        venv_result = recreate_venv(path, backup_path, progress=progress)
        if not venv_result.ok:
            if rollback_on_unhealthy_enabled() and _roll_back_promotion(path, backup_path) is None:
                if journal:
                    journal.complete(promotion_id)  # type: ignore[arg-type]
                return InstallResult(
                    False,
                    f"Promoted {path} to v{candidate.version} (commit {sha_label}), but its .venv could not be recreated: "
                    f"{venv_result.message}. The previous installation was put back and the new one was kept next to it",
                    venv_result.output or build_result.output,
                )
            return InstallResult(
                False,
                f"Promoted {path} to v{candidate.version} (commit {sha_label}), but its .venv could not be recreated: "
                f"{venv_result.message}. The previous installation, with its own .venv, is kept at {backup_path}",
                venv_result.output or build_result.output,
            )
    # On the device the promoted checkout is only a source: the programs run from /opt/hydra-umc. With the switch on, hand the project to the
    # installer of HYDRA-UMC-OS so that what runs is the promoted program (restarted if it runs, checked, put back if it does not hold); the
    # health check below then looks at the restarted service and not at the old process.
    deploy_note = ""
    if os_deploy_enabled():
        deployed = run_os_deploy(entry.name)
        if deployed.status in {"rolled-back", "failed", "unavailable"}:
            if deployed.status == "rolled-back" and rollback_on_unhealthy_enabled():
                problem = _roll_back_promotion(path, backup_path)
                if problem is None:
                    if journal:
                        journal.complete(promotion_id)  # type: ignore[arg-type]
                    return InstallResult(
                        False,
                        f"Promoted {path} to v{candidate.version} (commit {sha_label}), but {deployed.message}; "
                        f"the previous installation was put back and the promoted checkout was kept next to it for inspection",
                        build_result.output,
                    )
                return InstallResult(
                    False,
                    f"Promoted {path} to v{candidate.version} (commit {sha_label}), but {deployed.message}, "
                    f"and putting the previous installation back failed: {problem}",
                    build_result.output,
                )
            return InstallResult(
                False,
                f"Promoted {path} to v{candidate.version} (commit {sha_label}), but {deployed.message}; "
                f"the previous installation is kept at {backup_path}",
                build_result.output,
            )
        deploy_note = "" if deployed.status == "refused" else f"; {deployed.message}"
    # a promotion that finishes its 2 renames is not yet a HEALTHY
    # promotion when the project itself declares a real health endpoint -
    # check it for real before ever calling this a success, rather than
    # treating "the files moved" as the whole postcondition. Skipped
    # entirely (same as before this feature existed) when the project
    # declares no health endpoint, or the optional durable-journal
    # dependency isn't installed at all (no journal to even record the
    # check against - see this module's own header comment).
    if health_check_url:
        healthy, reason = _check_health_with_retries(health_check_url)
        if not healthy and rollback_on_unhealthy_enabled():
            problem = _roll_back_promotion(path, backup_path)
            if problem is None:
                if journal:
                    journal.complete(promotion_id)  # type: ignore[arg-type]
                return InstallResult(
                    False,
                    f"Promoted {path} to v{candidate.version} (commit {sha_label}), but its own declared health "
                    f"check at {health_check_url} still fails ({reason}); the previous installation was put back "
                    f"and the promoted checkout was kept next to it for inspection",
                    build_result.output,
                )
            return InstallResult(
                False,
                f"Promoted {path} to v{candidate.version} (commit {sha_label}), but its own declared health check at "
                f"{health_check_url} still fails ({reason}), and putting the previous installation back failed: {problem}",
                build_result.output,
            )
        if not healthy:
            return InstallResult(
                False,
                f"Promoted {path} to v{candidate.version} (commit {sha_label}), but its own declared health "
                f"check at {health_check_url} still fails ({reason}). This updater does not restart services, so "
                f"restart whatever runs from this checkout and check it again; the previous installation is kept at "
                f"{backup_path}",
                build_result.output,
            )
        if journal:
            journal.complete(promotion_id)  # type: ignore[arg-type]
        return InstallResult(
            True,
            f"Updated {path} to v{candidate.version} (commit {sha_label}) after a verified build and a real "
            f"passing health check ({reason}){deploy_note}; previous installation kept at {backup_path}",
            build_result.output,
        )
    if journal:
        journal.complete(promotion_id)  # type: ignore[arg-type]
    return InstallResult(
        True,
        f"Updated {path} to v{candidate.version} (commit {sha_label}) after a verified build{deploy_note}; "
        f"previous installation kept at {backup_path}",
        build_result.output,
    )


def find_build_test_script(path: Path) -> Path | None:
    name = BUILD_TEST_SCRIPT_WINDOWS if os.name == "nt" else BUILD_TEST_SCRIPT_POSIX
    candidate = path / name
    return candidate if candidate.is_file() else None


def run_build_script(
    entry: ProjectEntry,
    workspace_root: Path,
    *,
    progress: ProgressCallback | None = None,
) -> InstallResult:
    return _run_build_script_at(workspace_root / entry.name, progress=progress)


def _run_build_script_at(path: Path, *, progress: ProgressCallback | None = None) -> InstallResult:
    """The real work behind run_build_script(), taking an explicit path
    instead of deriving one from workspace_root/entry.name - shared with
    clone_or_pull's own staging-clone build verification, which
    needs to build a candidate sitting in a temporary staging directory,
    not (yet) the real installed checkout."""
    script = find_build_test_script(path)
    if script is None:
        return InstallResult(False, f"No non-versioning build-test.sh/.bat found in {path} - upgrade this checkout or verify it manually before deployment.")

    if os.name == "nt":
        cmd = ["cmd", "/c", str(script)]
    else:
        cmd = ["bash", str(script)]

    _checkpoint(progress, "build", f"Running {script.name}; this never increments the project version.")
    result = _run(cmd, cwd=path, capture_output=progress is not None, timeout=BUILD_TIMEOUT_S)
    if result.returncode == 124:
        return InstallResult(
            False,
            f"{script.name} was stopped after {BUILD_TIMEOUT_S} s without finishing.",
            _command_output(result),
        )
    if result.returncode != 0:
        return InstallResult(
            False,
            f"{script.name} exited with code {result.returncode} - see the in-window evidence below for what failed.",
            _command_output(result),
        )
    return InstallResult(True, f"{script.name} completed successfully.", _command_output(result))


#: Projects that must go first and last when several are handled in one batch:
#: the SDK is imported by many others, and the updater replaces the very
#: program that is running the batch.
BATCH_FIRST = _PROFILE.batch_first
BATCH_LAST = _PROFILE.batch_last


def batch_order_key(name: str) -> tuple[int, str]:
    """Sort key for a batch of installs or updates (see BATCH_FIRST/LAST)."""
    if name in BATCH_FIRST:
        return (0, name.casefold())
    if name in BATCH_LAST:
        return (2, name.casefold())
    return (1, name.casefold())


def order_batch(names: list[str], depends_on: Mapping[str, Iterable[str]] | None = None) -> list[str]:
    """The order a batch handles `names` in: the SDK first and the updater last
    (batch_order_key), and every project after the ones it declares in `depends_on`
    that are part of the same batch. Names a project depends on that are not in the
    batch are ignored. A cycle cannot be ordered: its members keep the plain order."""
    base = sorted(names, key=batch_order_key)
    if not depends_on:
        return base
    in_batch = set(base)
    wanted = {name: {dep for dep in depends_on.get(name, ()) if dep in in_batch and dep != name} for name in base}
    ordered: list[str] = []
    done: set[str] = set()
    pending = list(base)
    while pending:
        pick = next((name for name in pending if wanted[name] <= done), pending[0])
        pending.remove(pick)
        ordered.append(pick)
        done.add(pick)
    return ordered


def format_batch_list(names: list[str], limit: int = 40, depends_on: Mapping[str, Iterable[str]] | None = None) -> str:
    """The exact, ordered list a batch confirmation shows: one numbered name per line.

    More than `limit` names are cut with a final line that says how many were left out,
    so the dialog stays readable while the count shown there is still the real one.
    """
    ordered = order_batch(names, depends_on)
    lines = [f"{index}. {name}" for index, name in enumerate(ordered[:limit], start=1)]
    if len(ordered) > limit:
        lines.append(f"... +{len(ordered) - limit}")
    return "\n".join(lines)


#: A staging directory this updater left behind (a crash, a power cut, an
#: undeletable file) is removed once it is clearly not in use any more.
ORPHAN_STAGING_AGE_S = 2 * 60 * 60

_STAGING_MARKERS = (".update-", ".clone-")
_BACKUP_NAME = re.compile(r"^(?P<name>.+)\.backup-[0-9a-f]{8}$")
_UNHEALTHY_NAME = re.compile(r"^(?P<name>.+)\.unhealthy-[0-9a-f]{8}$")


def cleanup_orphaned_staging(workspace_root: Path, *, older_than_s: float = ORPHAN_STAGING_AGE_S) -> list[Path]:
    """Removes the hidden `.<name>.update-*` / `.<name>.clone-*` directories this
    updater creates for staging when they are older than `older_than_s`.
    Returns the directories that are gone afterwards."""
    removed: list[Path] = []
    try:
        entries = list(workspace_root.iterdir())
    except OSError:
        return removed
    now = time.time()
    for entry_path in entries:
        name = entry_path.name
        if not name.startswith(".") or not any(marker in name for marker in _STAGING_MARKERS):
            continue
        try:
            if not entry_path.is_dir() or now - entry_path.stat().st_mtime < older_than_s:
                continue
        except OSError:
            continue
        _rmtree_best_effort(entry_path)
        if not entry_path.exists():
            removed.append(entry_path)
    return removed


def list_backups(workspace_root: Path) -> dict[str, list[Path]]:
    """The `<name>.backup-<8 hex>` directories of the workspace, newest first,
    grouped by project name."""
    return _named_folders(workspace_root, _BACKUP_NAME)


def _named_folders(workspace_root: Path, pattern: re.Pattern[str]) -> dict[str, list[Path]]:
    groups: dict[str, list[Path]] = {}
    try:
        entries = list(workspace_root.iterdir())
    except OSError:
        return groups
    for entry_path in entries:
        match = pattern.match(entry_path.name)
        if match and entry_path.is_dir():
            groups.setdefault(match.group("name"), []).append(entry_path)
    for paths in groups.values():
        paths.sort(key=lambda candidate: candidate.stat().st_mtime, reverse=True)
    return groups


def list_unhealthy(workspace_root: Path) -> dict[str, list[Path]]:
    """The `<name>.unhealthy-<8 hex>` directories (versions that were rolled back), newest first, grouped by project name."""
    return _named_folders(workspace_root, _UNHEALTHY_NAME)


def rollback_project(workspace_root: Path, name: str) -> InstallResult:
    """Puts the newest backup of `name` back in place. The version in use becomes a backup itself, and its local data goes with the restored one."""
    path = workspace_root / name
    backups = list_backups(workspace_root).get(name)
    if not backups:
        return InstallResult(False, f"there is no backup of {name} in {workspace_root}")
    if not path.is_dir():
        return InstallResult(False, f"{name} is not installed at {path}")
    if _is_running_from(path) and sys.platform == "win32":
        return InstallResult(False, f"{name} is running from {path}; run the rollback from a copy of the updater outside this checkout")
    restored = backups[0]
    try:
        _carry_over_local_data(path, restored)
    except CarryOverError as exc:
        return InstallResult(False, f"{exc}; nothing was changed")
    current = workspace_root / f"{name}.backup-{uuid4().hex[:8]}"
    try:
        path.rename(current)
    except OSError as exc:
        return InstallResult(False, f"could not move {path} aside ({type(exc).__name__}: {exc}); nothing was changed")
    try:
        restored.rename(path)
    except OSError as exc:
        current.rename(path)
        return InstallResult(False, f"could not restore {restored} ({type(exc).__name__}: {exc}); nothing was changed")
    _stamp(current)
    return InstallResult(True, f"{restored.name} is back at {path}; the version that was in use is kept at {current}")


def prune_backups(workspace_root: Path, *, keep: int = 2, dry_run: bool = False) -> list[Path]:
    """Keeps the `keep` newest backups of every project and removes the rest.
    Only ever run on an operator's explicit request (`prune-backups`); returns
    the directories that were (or, with `dry_run`, would be) removed."""
    if keep < 0:
        raise ValueError("keep must not be negative")
    removed: list[Path] = []
    for paths in [*list_backups(workspace_root).values(), *list_unhealthy(workspace_root).values()]:
        for old in paths[keep:]:
            if dry_run:
                removed.append(old)
                continue
            _rmtree_best_effort(old)
            if not old.exists():
                removed.append(old)
    return removed


def install_or_update(
    entry: ProjectEntry,
    workspace_root: Path,
    *,
    build: bool = True,
    progress: ProgressCallback | None = None,
    pin: PinSpec | None = None,
) -> list[InstallResult]:
    """The full manual install/update flow for ONE project - never called
    for more than one project per invocation (see cli.py's own `install`/
    `update` subcommands, which always take an explicit project name, and
    this project's own README for why that is a deliberate, non-optional
    design choice: explicit operator approval keeps deployment safe).

    Updating an EXISTING checkout builds/verifies the candidate itself,
    inside clone_or_pull's own staging clone, BEFORE ever promoting it into
    the real installation - see that function's own docstring. A brand-new
    clone is verified for its signature and manifest in staging, then built
    in its final place (a build that creates a virtual environment would
    otherwise bake the staging path into it); if that build fails, the
    checkout just created is removed again so the project shows as not
    installed rather than as a half-installed one.

    Only one install or update runs in a workspace at a time (a lock file in
    the workspace), and the attempt is always written to the evidence file,
    even when something unexpected goes wrong: an exception becomes a failed
    result, never a window that stays busy forever.

    Heals any promotion a PREVIOUS run of this updater started and never
    finished (a real process crash exactly between clone_or_pull's own 2
    promotion renames) before this run's own work begins - see
    recover_interrupted_promotions()'s own doc comment. A genuine no-op
    when nothing was pending, or when hydra-umc-sdk isn't installed."""
    lock = WorkspaceLock(workspace_root)
    try:
        lock.acquire()
    except (WorkspaceBusyError, OSError) as exc:
        return [InstallResult(False, str(exc))]
    try:
        return _install_or_update_locked(entry, workspace_root, build=build, progress=progress, pin=pin)
    finally:
        lock.release()


def _install_or_update_locked(
    entry: ProjectEntry,
    workspace_root: Path,
    *,
    build: bool,
    progress: ProgressCallback | None,
    pin: PinSpec | None = None,
) -> list[InstallResult]:
    path = workspace_root / entry.name
    recovered: list[str] = []
    try:
        recovered = recover_interrupted_promotions(workspace_root)
        cleanup_orphaned_staging(workspace_root)
    except Exception as exc:  # noqa: BLE001 - housekeeping must never stop the real work
        _checkpoint(progress, "preflight", f"Housekeeping before the update failed ({type(exc).__name__}: {exc}); continuing.")
    for action in recovered:
        _checkpoint(progress, "preflight", f"Recovered an interrupted promotion: {action}")
    was_existing_checkout = (path / ".git").is_dir()
    before = installed_state(path)
    results: list[InstallResult] = []
    try:
        if pin is None:
            # Only a published release is ever installed, never the head of the branch: no network, no release or an
            # unresolvable tag stops here and nothing is installed.
            _checkpoint(progress, "source", "Looking for the latest published release.")
            try:
                pin = resolve_release_pin(entry)
            except ReleaseError as exc:
                results.append(InstallResult(False, f"{exc} - nothing was installed (the updater never falls back to the head of the branch)"))
                return results
        fresh = build and not path.exists()
        marker = _first_install_marker(workspace_root, entry.name)
        if fresh:
            marker.write_text(entry.name, encoding="utf-8")  # on disk before the clone appears: a cut leaves the proof behind
        results.append(clone_or_pull(entry, workspace_root, verify_build=build, progress=progress, pin=pin))
        if results[0].ok and build and not was_existing_checkout:
            built = run_build_script(entry, workspace_root, progress=progress)
            results.append(built)
            if not built.ok:
                _rmtree_best_effort(path)
                removed = "the new checkout was removed again" if not path.exists() else "the new checkout could not be removed"
                results.append(InstallResult(False, f"the build of the fresh install failed, so {removed}"))
            if not (built.ok is False and path.exists()):
                marker.unlink(missing_ok=True)
        elif results[0].ok and build:
            _checkpoint(progress, "build", "Build already verified in an isolated staging clone before promotion.")
        elif results[0].ok:
            _checkpoint(progress, "build", "Build-test was deliberately skipped for this one approved source refresh.")
    except Exception as exc:  # noqa: BLE001 - every failure is reported, none may escape to a worker thread
        results.append(InstallResult(False, f"unexpected failure: {type(exc).__name__}: {exc}"))
    finally:
        message = "; ".join(r.message for r in results) or "no result"
        if recovered:
            message += "; recovered: " + ", ".join(recovered)
        record_attempt(
            workspace_root,
            project=entry.name,
            before=before,
            after=installed_state(path),
            ok=bool(results) and all(r.ok for r in results),
            message=message,
        )
    return results


#: The newest part of a child's output that is kept as evidence; a compiler
#: log can be megabytes long and the window only shows the last few lines.
OUTPUT_LIMIT = 20_000


def _command_output(result: subprocess.CompletedProcess[str]) -> str:
    """Return compact child evidence when a GUI captured it, at most the last
    OUTPUT_LIMIT characters of it."""
    text = "\n".join(part for part in (result.stdout, result.stderr) if part).strip()
    if len(text) > OUTPUT_LIMIT:
        text = "... (earlier output omitted)\n" + text[-OUTPUT_LIMIT:]
    return text
