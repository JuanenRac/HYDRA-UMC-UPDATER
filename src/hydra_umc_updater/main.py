# =============================================================================
# HYDRA-UMC-UPDATER - Entry point: main.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
#
# Runs on the real CM5, on the user's own Windows/Linux/macOS dev machine,
# or anywhere else with the same ecosystem checkout layout - every project
# as a sibling directory under one workspace root, same assumption build-
# frontend.sh/HYDRA-UMC-SUITE's own discovery already make.
#
# Bare invocation (no arguments, or double-clicked) launches the QML desktop
# GUI (qt_gui.py, PySide6/Qt Quick) on a workstation or CM5 desktop/VNC
# session.  The Tkinter shell is a compatibility fallback only when
# the optional GUI package was not installed. `--cli` switches to the
# headless argparse CLI below, with three subcommands:
#   status              - what's installed, what version, what's on GitHub
#   install <project>   - clone + build ONE project that isn't installed yet
#   update  <project>   - pull + rebuild ONE project that IS installed
# install/update are deliberately separate from status and always take an
# explicit project name - there is no "update everything" - see
# install.py's own header comment for why.
#
# GUI imports are only attempted after --cli has been ruled out.  A genuinely
# headless CM5 therefore never needs Qt, tkinter or a display to run
# `hydra-umc-updater --cli status`.
# =============================================================================
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import __version__, common_gate, deploy_plan, evidence_export, i18n, image_delta, image_release, model_bundle, package_release, release_channel, settings, train, train_signing, update_manifest
from .detect import LocalStatus, discover_workspace
from .updater_core import COMMON_REPO
from .github_client import RemoteStatus, default_etag_cache, discover_remote_projects, fetch_all
from .registry import ProjectEntry
from .install import (
    WorkspaceBusyError,
    WorkspaceLock,
    install_or_update,
    list_backups,
    list_unhealthy,
    prune_backups,
    rollback_project,
    signature_required,
)

WORKSPACE_ENV = "HYDRA_UMC_WORKSPACE"


def _installed_as_package(module_file: Path) -> bool:
    """True when this module lives in a Python environment (site-packages or a
    virtual environment) instead of in a source checkout."""
    parts = {part.casefold() for part in module_file.parts}
    return "site-packages" in parts or "dist-packages" in parts or ".venv" in parts or "venv" in parts


def default_workspace_root() -> Path:
    """The workspace to use when none is given: the folder named by the
    HYDRA_UMC_WORKSPACE environment variable if set; otherwise this project's
    own parent directory, which is right as long as HYDRA-UMC-UPDATER was
    checked out like every other ecosystem project (a sibling of the others
    under one common parent). When the tool is installed as a package in an
    environment, that parent would be inside the environment itself (a
    nonsense workspace in which "install all" would clone the whole ecosystem
    into a virtual environment), so the current directory is used instead.
    Always overridable with --workspace."""
    from_env = os.environ.get(WORKSPACE_ENV, "").strip()
    if from_env:
        return Path(from_env).expanduser().resolve()
    module_file = Path(__file__).resolve()
    if _installed_as_package(module_file):
        return Path.cwd()
    return module_file.parents[3]


def resolve_workspace_root() -> Path:
    """Real user request: the GUI's "Browse" used to reset back to
    `default_workspace_root()` on every single launch, with no way to
    remember a different one. Prefers a previously chosen, still-real
    directory (`settings.get_saved_workspace_root()` already refuses a
    saved path that no longer exists) over the parent-directory
    heuristic - used only by the GUI launch paths below; `--cli`
    subcommands keep resolving `default_workspace_root()` directly so a
    script's own behavior never depends on a GUI preference saved on the
    same machine.
    """
    return settings.get_saved_workspace_root() or default_workspace_root()


def _state_label(local: LocalStatus, remote: RemoteStatus | None) -> str:
    if not local.installed:
        return "not installed"
    if local.version is None:
        return "unknown (local)"
    if remote is None:
        return "installed (not checked)"
    if remote.version is None:
        return f"installed, GitHub unknown ({remote.error})"
    if local.version < remote.version:
        return "OUTDATED"
    if remote.version < local.version:
        return "ahead of GitHub"
    return "up to date"


def _common_notices(locals_: list[LocalStatus]) -> list[common_gate.CommonNotice]:
    """The projects that ask for a newer shared contracts repository than the installed one (a notice only, never a hold)."""
    installed = next((str(ls.version) for ls in locals_ if ls.installed and ls.version and ls.entry.name == COMMON_REPO), None)
    return common_gate.notices_for(((ls.entry.name, ls.entry.min_common) for ls in locals_), installed, settings.min_common_mode())


def cmd_status(args: argparse.Namespace) -> int:
    workspace_root = Path(args.workspace).resolve() if args.workspace else default_workspace_root()
    # Real bug fixed here, found while adding --json: this line (and the
    # --offline notice below) printed to stdout unconditionally, ahead of
    # everything else - the exact opposite of what --json promises a
    # script piping this output into `json.loads()`. Every diagnostic
    # stdout print in this function is now gated on `not args.json`;
    # informational GitHub-check messages already went to stderr, so
    # those needed no change.
    if not args.json:
        print(f"Workspace root: {workspace_root}")
    local_discovery = discover_workspace(workspace_root)
    local_by_name = {status.entry.name: status for status in local_discovery.projects}
    for error in local_discovery.errors:
        print(f"WARNING: {error}", file=sys.stderr)

    remotes: dict[str, RemoteStatus] = {}
    if not args.offline:
        print("Checking GitHub repository manifests...", file=sys.stderr)
        try:
            remote_discovery = discover_remote_projects(cache=default_etag_cache())
            remotes = {status.entry.name: status for status in remote_discovery.projects}
            for error in remote_discovery.errors:
                print(f"WARNING: {error}", file=sys.stderr)
        except RuntimeError as exc:
            # Public GitHub API quotas can be exhausted on a developer PC.
            # Raw version reads still let an existing local workspace report
            # updates; automatic discovery resumes when a token is available.
            print(f"WARNING: remote discovery unavailable: {exc}", file=sys.stderr)
            remotes = fetch_all([status.entry for status in local_discovery.projects])
    elif not args.json:
        print("(--offline: not checking GitHub - showing local state only)")

    entries = {name: status.entry for name, status in local_by_name.items()}
    entries.update({name: status.entry for name, status in remotes.items()})
    locals_ = [
        local_by_name.get(
            name,
            LocalStatus(entry=entry, path=workspace_root / name, installed=False, version=None),
        )
        for name, entry in sorted(entries.items(), key=lambda item: item[0].casefold())
    ]

    common_notices = _common_notices(locals_)
    for notice in common_notices:
        print(f"WARNING: {common_gate.describe(notice, COMMON_REPO)}", file=sys.stderr)

    if args.json:
        # Real, scripting-friendly shape - every field the human-readable
        # table below also shows, plus the real local checkout path (not
        # printed by the table at all) - never a second, independently-
        # drifting summary of the same discovery data.
        payload = {
            "workspace_root": str(workspace_root),
            "offline": bool(args.offline),
            "projects": [
                {
                    "name": ls.entry.name,
                    "maturity": ls.entry.maturity,
                    "role": ls.entry.role,
                    "stack": ls.entry.stack,
                    "installed": ls.installed,
                    "path": str(ls.path),
                    "local_version": str(ls.version) if ls.version else None,
                    "github_version": str(remotes[ls.entry.name].version) if ls.entry.name in remotes and remotes[ls.entry.name].version else None,
                    "state": _state_label(ls, remotes.get(ls.entry.name)),
                }
                for ls in locals_
            ],
        }
        installed_count = sum(1 for ls in locals_ if ls.installed)
        outdated_count = sum(1 for ls in locals_ if _state_label(ls, remotes.get(ls.entry.name)) == "OUTDATED")
        payload["installed_count"] = installed_count
        payload["outdated_count"] = outdated_count
        payload["total"] = len(locals_)
        payload["errors"] = list(local_discovery.errors)
        payload["common_notices"] = [notice.as_dict() for notice in common_notices]
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    name_w = max((len(p.name) for p in entries.values()), default=7) + 2
    # Dynamic like name_w above - a fixed width silently ran stack values
    # like "python-qtquick" (14 chars) straight into the LOCAL column with
    # no separating space the moment a stack name grew past a fixed 12.
    stack_w = max((len(p.stack) for p in entries.values()), default=5) + 2
    header = f"{'PROJECT':<{name_w}}{'MATURITY':<13}{'ROLE':<10}{'STACK':<{stack_w}}{'LOCAL':<10}{'GITHUB':<10}{'STATE'}"
    print(header)
    print("-" * len(header))

    outdated = 0
    for ls in locals_:
        remote = remotes.get(ls.entry.name)
        local_v = str(ls.version) if ls.version else ("-" if not ls.installed else "?")
        remote_v = str(remote.version) if remote and remote.version else ("-" if args.offline else "?")
        state = _state_label(ls, remote)
        if state == "OUTDATED":
            outdated += 1
        print(
            f"{ls.entry.name:<{name_w}}{ls.entry.maturity:<13}{ls.entry.role:<10}"
            f"{ls.entry.stack:<{stack_w}}{local_v:<10}{remote_v:<10}{state}"
        )

    print()
    installed_count = sum(1 for ls in locals_ if ls.installed)
    print(f"{installed_count}/{len(locals_)} installed, {outdated} outdated" + (" (GitHub not checked)" if args.offline else ""))
    if outdated:
        print("Run `hydra-umc-updater update <project>` to update one by hand - never automatic, see this tool's own README.")
    if args.notes:
        print("\nNotes (what's actually real per project, from its own manifest):")
        for ls in locals_:
            entry = ls.entry
            parent_suffix = f" (child of {entry.parent})" if entry.parent else ""
            print(f"\n{entry.name} [{entry.family}{parent_suffix}]")
            print(f"  {entry.notes or '(no notes recorded for this project yet)'}")
            if entry.tech:
                print(f"  Tech: {', '.join(entry.tech)}")
    return 0


def cmd_install(args: argparse.Namespace) -> int:
    return _install_or_update(args, expect_installed=False)


def cmd_update(args: argparse.Namespace) -> int:
    return _install_or_update(args, expect_installed=True)


def _install_or_update(args: argparse.Namespace, *, expect_installed: bool) -> int:
    workspace_root = Path(args.workspace).resolve() if args.workspace else default_workspace_root()
    local_discovery = discover_workspace(workspace_root)
    local_by_name = {status.entry.name: status.entry for status in local_discovery.projects}
    entry = local_by_name.get(args.project)

    # GitHub discovery makes a just-added manifest project installable without
    # an updater release or a hard-coded registry row.
    if entry is None or not expect_installed:
        try:
            remote_discovery = discover_remote_projects(cache=default_etag_cache())
        except RuntimeError as exc:
            print(f"Unable to discover GitHub projects: {exc}", file=sys.stderr)
            return 1
        remote_by_name = {status.entry.name: status.entry for status in remote_discovery.projects}
        entry = remote_by_name.get(args.project, entry)

    if entry is None:
        print(f"Unknown ecosystem project: {args.project!r}", file=sys.stderr)
        print("The project must expose a valid hydra-umc.project.json on GitHub.", file=sys.stderr)
        return 1

    path = workspace_root / entry.name
    already_installed = path.is_dir()
    if expect_installed and not already_installed:
        print(f"{entry.name} isn't installed yet at {path} - use `install`, not `update`, the first time.", file=sys.stderr)
        return 1
    if not expect_installed and already_installed:
        print(f"{entry.name} already exists at {path} - use `update`, not `install`, for an existing checkout.", file=sys.stderr)
        return 1

    if entry.note:
        print(f"Note: {entry.note}")
    if not signature_required():
        print(
            "WARNING: commit signatures are switched off: a project's build script runs without proof of who published it "
            "(remove HYDRA_UMC_UPDATER_REQUIRE_SIGNED=0 and require_signed_commits: false to check them again).",
            file=sys.stderr,
        )
    print(f"{'Updating' if expect_installed else 'Installing'} {entry.name} into {workspace_root} ...")

    if not getattr(args, "yes", True):
        local = local_by_name.get(entry.name)
        installed_version = next((str(s.version) for s in local_discovery.projects if s.entry.name == entry.name), None) if local else None
        question = f"Update {entry.name} {installed_version or ''} in {workspace_root}?" if expect_installed else f"Install {entry.name} into {workspace_root}?"
        if not _confirmed(question):
            return 1
    results = install_or_update(entry, workspace_root, build=not args.no_build)
    ok = all(r.ok for r in results)
    for r in results:
        print(("OK  " if r.ok else "FAIL ") + r.message)
    return 0 if ok else 1


def _train_entries(workspace_root: Path, names: list[str]) -> dict[str, ProjectEntry]:
    """The project entries a train needs: the local checkouts first, GitHub discovery for the rest."""
    entries = {status.entry.name: status.entry for status in discover_workspace(workspace_root).projects}
    if any(name not in entries for name in names):
        try:
            remote = discover_remote_projects(cache=default_etag_cache())
        except RuntimeError as exc:
            print(f"WARNING: GitHub discovery unavailable: {exc}", file=sys.stderr)
        else:
            for status in remote.projects:
                entries.setdefault(status.entry.name, status.entry)
    return {name: entries[name] for name in names if name in entries}


def _print_plan(
    plan: train.Plan,
    *,
    as_json: bool,
    dry_run: bool,
    removals: list[train.RemovalItem] | None = None,
    remove_new: bool = False,
) -> None:
    if as_json:
        data = plan.as_dict()
        if removals is not None:
            data["removals"] = [item.as_dict() for item in removals]
            data["remove_new"] = remove_new
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return
    print(train.format_plan(plan, dry_run=dry_run))
    if removals:
        print("")
        print("Repositories the train cloned for the first time:" + ("" if remove_new else " (kept unless you add --remove-new)"))
        for item in removals:
            print(f"  {item.action.upper():<8} {item.name} - {item.reason}")


def cmd_train(args: argparse.Namespace) -> int:
    """`train plan|apply|rollback`: install a tested set of versions instead of the heads. Planning only reads;
    apply and rollback are dry runs unless `--yes` is given AND the version_trains switch is on. `rollback
    --remove-new` also takes away the repositories the train cloned for the first time (to the updater trash)."""
    workspace_root = Path(args.workspace).resolve() if args.workspace else default_workspace_root()
    fetch = None if args.offline else train.fetch_origin
    remove_new = bool(getattr(args, "remove_new", False))
    removals: list[train.RemovalItem] | None = None
    try:
        if args.train_command == "rollback":
            previous = train.load_previous(workspace_root)
            try:
                removals = train.plan_removals(workspace_root)
            except train.TrainError as exc:
                if remove_new:
                    raise
                print(f"WARNING: {exc}", file=sys.stderr)
                removals = []
            if previous is None and not removals:
                print("There is no saved previous state to go back to.", file=sys.stderr)
                return 1
            wanted, allow_downgrade = previous if previous is not None else train.Train("previous", ()), True
        else:
            if train_signing.require_signed_trains():
                wanted = train.load_signed_train(Path(args.file), train_signing.configured_public_key())
            else:
                wanted = train.load_train(Path(args.file))
            allow_downgrade = bool(getattr(args, "allow_downgrade", False))
        plan = train.plan_train(wanted, workspace_root, allow_downgrade=allow_downgrade, fetch=fetch)
    except train.TrainError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    executing = args.train_command in {"apply", "rollback"} and args.yes
    _print_plan(plan, as_json=args.json, dry_run=not executing, removals=removals, remove_new=remove_new)
    if args.train_command == "plan":
        return 0 if plan.ok else 1
    if not plan.ok:
        return 1
    blocked = [item for item in (removals or []) if item.action == "blocked"]
    if remove_new and blocked:
        print("ERROR: " + ", ".join(item.name for item in blocked) + " cannot be removed safely; nothing was changed.", file=sys.stderr)
        return 1
    if not args.yes:
        return 0
    if not train.trains_enabled():
        print(
            "Version trains are switched off: nothing was installed. Turn them on with HYDRA_UMC_UPDATER_TRAINS=1 "
            "or `version_trains: true` in the settings.",
            file=sys.stderr,
        )
        return 1
    entries = _train_entries(workspace_root, [item.name for item in plan.changes])
    outcome = train.apply_train(plan, workspace_root, entries, build=not args.no_build, remember=args.train_command == "apply")
    for message in outcome.messages:
        print(message)
    ok = outcome.ok
    if ok and args.train_command == "rollback" and remove_new:
        try:
            removed_ok, removal_messages = train.remove_first_installed(workspace_root)
        except train.TrainError as exc:
            removed_ok, removal_messages = False, [str(exc)]
        for message in removal_messages:
            print(message)
        ok = removed_ok
    if ok and args.train_command == "rollback":
        train.mark_rolled_back(workspace_root, include_first_installed=remove_new)
    print(f"{'OK' if ok else 'FAIL'}: {len(outcome.applied)} repositories installed" + (f", stopped at {outcome.failed}" if outcome.failed else ""))
    return 0 if ok else 1


def cmd_train_trash(args: argparse.Namespace) -> int:
    """`train trash --list` shows what the rollbacks moved aside; `--empty --yes --i-understand` deletes it for good.
    The trash is never emptied by itself and the deletion cannot reach outside `.hydra-umc-trains/trash`."""
    workspace_root = Path(args.workspace).resolve() if args.workspace else default_workspace_root()
    entries = train.list_trash(workspace_root)
    if args.json:
        print(json.dumps({"schema_version": "1.0", "entries": [{"name": n, "bytes": b} for n, b in entries]}, indent=2))
    elif not entries:
        print("The updater trash is empty.")
    else:
        print(f"The updater trash holds {len(entries)} item(s):")
        for name, size in entries:
            print(f"  {name}  ({size / 1048576:.1f} MiB)")
    if not args.empty:
        return 0
    if not (args.yes and args.i_understand):
        print("Nothing was deleted. Emptying is irreversible: add both --yes and --i-understand to do it.", file=sys.stderr)
        return 1
    ok, messages = train.empty_trash(workspace_root)
    for message in messages:
        print(message)
    print("OK: the trash was emptied." if ok else "FAIL: the trash was not emptied completely.")
    return 0 if ok else 1


def cmd_train_make(args: argparse.Namespace) -> int:
    """`train make`: write a train (with its digest) for the checkouts in the workspace, from the release generator
    of the SDK. Signing it is a separate step (`train sign`)."""
    workspace_root = Path(args.workspace).resolve() if args.workspace else default_workspace_root()
    out = Path(args.out)
    if out.exists() and not args.force:
        print(f"ERROR: {out} already exists; choose another --out or add --force to replace it.", file=sys.stderr)
        return 1
    notes: list[str] = []
    try:
        text = train.make_train(
            workspace_root,
            name=args.name or out.stem,
            release_file=Path(args.from_release) if args.from_release else None,
            fill_manifests=not args.no_manifest_fill,
            require_manifests=args.require_manifests,
            notes=notes,
        )
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8", newline="\n")
    except (train.TrainError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    for note in notes:
        print(f"NOTE: {note}", file=sys.stderr)
    print(f"Wrote {out} ({len(train.parse_train(text).repos)} repositories, with its digest).")
    if train_signing.require_signed_trains():
        print(f"It is not signed yet: sign it with `train sign {out} --key-file PATH` before `train plan|apply` accepts it.")
    return 0


def cmd_train_sign(args: argparse.Namespace) -> int:
    """`train sign FILE --key-file PATH`: write FILE.sig, an Ed25519 signature of the train. The private key is read
    from a file only and is never printed or stored."""
    key_file = args.key_file or os.environ.get(train_signing.PRIVATE_KEY_FILE_ENV, "")
    if not key_file:
        print(f"ERROR: give the private key file with --key-file (or {train_signing.PRIVATE_KEY_FILE_ENV}).", file=sys.stderr)
        return 1
    train_path = Path(args.file)
    try:
        train.load_train(train_path)  # never sign something the updater would refuse to read
        target = train_signing.sign_train_file(train_path, Path(key_file))
    except (train.TrainError, train_signing.TrainSigningError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Signed {train_path.name}: wrote {target.name}")
    return 0


def cmd_train_pubkey(args: argparse.Namespace) -> int:
    """`train pubkey --key-file PATH`: print the public key of a private key file, to pin it. The private key is never printed."""
    key_file = args.key_file or os.environ.get(train_signing.PRIVATE_KEY_FILE_ENV, "")
    if not key_file:
        print(f"ERROR: give the private key file with --key-file (or {train_signing.PRIVATE_KEY_FILE_ENV}).", file=sys.stderr)
        return 1
    try:
        print(train_signing.public_key_of(Path(key_file)))
    except train_signing.TrainSigningError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_train_keygen(args: argparse.Namespace) -> int:
    """`train keygen`: make a new Ed25519 pair for the trains. Only the public key and the paths are printed."""
    directory = Path(args.out_dir) if args.out_dir else train_signing.default_key_dir()
    try:
        private_path, public_path = train_signing.generate_train_keypair(directory, args.name)
    except train_signing.TrainSigningError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Private key (keep it secret, never put it in a repository): {private_path}")
    print(f"Public key file: {public_path}")
    print(f"Public key: {public_path.read_text(encoding='utf-8').strip()}")
    print(f"Pin the public key with {train_signing.PUBKEY_ENV} or the train_public_key setting.")
    return 0


def cmd_deploy_plan(args: argparse.Namespace) -> int:
    """`deploy-plan`: what the device would need so that it runs what the workspace has, in dependency order. It only reads;
    `--apply --yes` deploys the steps through the device installer, and only with the os_deploy switch on."""
    workspace_root = Path(args.workspace).resolve() if args.workspace else default_workspace_root()
    try:
        plan = deploy_plan.build_plan(
            workspace_root,
            install_plan=Path(args.install_plan) if args.install_plan else None,
            root=args.device_root,
        )
    except deploy_plan.PlanError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(plan.as_dict(), indent=2, ensure_ascii=False))
    else:
        print(deploy_plan.format_plan(plan))
    if not args.apply:
        return 0
    outcome = deploy_plan.apply_plan(plan, workspace_root, confirmed=args.yes)
    for message in outcome.messages:
        print(message, file=sys.stderr if args.json else sys.stdout)
    return 0 if outcome.ok else 1


def cmd_image_verify(args: argparse.Namespace) -> int:
    """`image verify RELEASE_JSON IMAGE`: check a signed release of an operating-system image. It only reads: nothing is applied or written.
    Exit 0 when the release holds; 1 with the reason (in the language of the window, or --lang) when it does not."""
    lang = args.lang or i18n.resolve_initial_lang()

    def say(code: str, english: str, **params: object) -> str:
        return i18n.t(lang, "imgrel_" + code, **params) if "imgrel_" + code in i18n.TRANSLATIONS["en"] else english

    profile = evidence_export.HYDRA_PROFILE
    keys_source = args.trusted_keys or profile.env_text("IMAGE_TRUSTED_KEYS") or settings.get_image_release_trusted_keys()
    flag = profile.env_flag("IMAGE_REQUIRE_TAG")
    require_tag = bool(args.require_tag) or (flag if flag is not None else settings.get_image_release_require_tag())
    repo_text = args.repo or profile.env_text("IMAGE_RELEASE_REPO") or settings.get_image_release_repo()
    try:
        keys = image_release.load_trusted_keys(keys_source)
        result = image_release.verify_release(
            Path(args.release), Path(args.image), keys, require_tag=require_tag, repo=Path(repo_text) if repo_text else None
        )
    except image_release.ImageReleaseError as exc:
        print("ERROR: " + say(exc.code, str(exc), **exc.params), file=sys.stderr)
        print(say("rejected", "The release was rejected: nothing was applied."), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"ok": True, "version": result.version, "tag": result.tag, "commit": result.commit,
                          "key_fingerprint": result.fingerprint, "checked": result.checked}, indent=2))
    else:
        print(say("ok", "The release holds.", version=result.version, tag=result.tag, checks=", ".join(result.checked), fingerprint=result.fingerprint))
    return 0


def cmd_manifest_verify(args: argparse.Namespace) -> int:
    """`manifest verify MANIFEST_JSON`: decide whether an update manifest passes. A manifest with an Ed25519 signature is always checked against the file of
    trusted keys; one without it passes as legacy only while the switch `require_asymmetric_signature` is off. It only reads. Exit 0 when it passes, 1 with the reason."""
    lang = args.lang or i18n.resolve_initial_lang()
    profile = evidence_export.HYDRA_PROFILE
    keys_source = args.trusted_keys or profile.env_text("MANIFEST_TRUSTED_KEYS") or settings.get_manifest_trusted_keys()
    flag = profile.env_flag("REQUIRE_ASYMMETRIC_SIGNATURE")
    required = bool(args.require_asymmetric_signature) or (flag if flag is not None else settings.get_require_asymmetric_signature())

    def refuse(code: str) -> int:
        print("ERROR: " + i18n.t(lang, "mfsig_" + code), file=sys.stderr)
        print(i18n.t(lang, "mfsig_rejected"), file=sys.stderr)
        return 1

    try:
        manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return refuse("manifest_unreadable")
    keys: tuple[update_manifest.TrustedKey, ...] = ()
    if keys_source:
        try:
            keys = update_manifest.keys_from_json(Path(keys_source).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return refuse("keys_invalid")
    elif isinstance(manifest, dict) and ("signature" in manifest or required):
        return refuse("no_keys_file")
    now = datetime.now(timezone.utc)
    if args.now:
        try:
            now = datetime.strptime(args.now, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        except ValueError:
            return refuse("bad_now")
    verdict = update_manifest.verify_manifest(manifest, keys, now, require_asymmetric_signature=required)
    if not verdict.accepted:
        return refuse(verdict.code)
    if args.json:
        print(json.dumps({"ok": True, "code": verdict.code, "key_id": verdict.key_id, "require_asymmetric_signature": required}, indent=2))
    elif verdict.legacy:
        print(i18n.t(lang, "mfsig_legacy"))
    else:
        print(i18n.t(lang, "mfsig_ok", key_id=verdict.key_id))
    return 0


def cmd_image_delta_apply(args: argparse.Namespace) -> int:
    """`image delta-apply RELEASE_JSON DELTA_DIR --base IMAGE --out-dir DIR`: rebuild the image of a signed release in the folder of the OTHER slot from the running image and a
    signed delta. Off unless the setting `image_delta` (or HYDRA_UMC_UPDATER_IMAGE_DELTA=1) says so. It writes only the new image, after every check; it never switches the slot.
    Exit 0 when the image was rebuilt; 1 with the reason when it was not."""
    lang = args.lang or i18n.resolve_initial_lang()

    def say(error: image_release.ImageReleaseError) -> str:
        for prefix in ("imgdelta_", "imgrel_"):
            if prefix + error.code in i18n.TRANSLATIONS["en"] and (prefix == "imgdelta_") == isinstance(error, image_delta.ImageDeltaError):
                return i18n.t(lang, prefix + error.code, **error.params)
        return str(error)

    profile = evidence_export.HYDRA_PROFILE
    flag = profile.env_flag("IMAGE_DELTA")
    enabled = flag if flag is not None else settings.get_image_delta()
    keys_source = args.trusted_keys or profile.env_text("IMAGE_TRUSTED_KEYS") or settings.get_image_release_trusted_keys()
    try:
        keys = image_release.load_trusted_keys(keys_source)
        result = image_delta.apply_delta(Path(args.release), Path(args.delta), Path(args.base), Path(args.out_dir), keys, enabled=enabled, minimum_version=args.minimum_version)
    except image_release.ImageReleaseError as exc:
        print("ERROR: " + say(exc), file=sys.stderr)
        print(i18n.t(lang, "imgdelta_rejected"), file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        print(i18n.t(lang, "imgdelta_rejected"), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"ok": True, "version": result.version, "image": result.image, "sha256": result.sha256, "size": result.size,
                          "copied_bytes": result.copied_bytes, "new_bytes": result.new_bytes, "checked": result.checked}, indent=2))
    else:
        print(i18n.t(lang, "imgdelta_ok", version=result.version, image=result.image, new_bytes=result.new_bytes, copied_bytes=result.copied_bytes, checks=", ".join(result.checked)))
    return 0


def _say(lang: str, prefix: str, code: str, english: str, **params: object) -> str:
    key = prefix + code
    return i18n.t(lang, key, **params) if key in i18n.TRANSLATIONS["en"] else english


def cmd_package(args: argparse.Namespace) -> int:
    """`package verify FILE` checks a signed package of a release and reads only; `package install TARGET` verifies it and puts it in the workspace
    (TARGET is a package file, or a project whose latest release of the saved channel is downloaded). Exit 0 when it holds; 1 with the reason."""
    lang = args.lang or i18n.resolve_initial_lang()

    def pkg(code: str, english: str, **params: object) -> str:
        return _say(lang, "pkg_", code, english, **params)

    models_file = Path(args.file if args.package_command == "verify" else args.target)
    if models_file.suffix.lower() == ".zip":
        return _cmd_model_bundle(args, models_file, pkg)
    try:
        if args.package_command == "verify":
            result = package_release.verify_package(Path(args.file))
            installed_text = None
        else:
            workspace_root = Path(args.workspace).resolve() if args.workspace else default_workspace_root()
            target = Path(args.target)
            if target.is_file():
                package_file = target
                scratch = None
            else:
                import tempfile

                info = release_channel.resolve_latest(args.target, settings.get_release_channel())
                scratch = tempfile.TemporaryDirectory(prefix="hydra-umc-package-")
                package_file = package_release.fetch_release_package(info, Path(scratch.name))
            try:
                lock = WorkspaceLock(workspace_root)
                lock.acquire()
                try:
                    result = package_release.install_package(package_file, workspace_root)
                finally:
                    lock.release()
            finally:
                if scratch is not None:
                    scratch.cleanup()
            installed_text = (
                pkg("installed", "Installed.", name=result.name, version=result.version)
                if result.signed
                else pkg("installed_unsigned", "Installed, unsigned.", name=result.name, version=result.version)
            )
    except release_channel.ReleaseError as exc:
        print("ERROR: " + _say(lang, "rel_", exc.code, str(exc), **exc.params), file=sys.stderr)
        return 1
    except package_release.PackageError as exc:
        print("ERROR: " + pkg(exc.code, str(exc), **exc.params), file=sys.stderr)
        print(pkg("rejected", "The package was rejected: nothing was installed."), file=sys.stderr)
        return 1
    except (WorkspaceBusyError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"ok": True, "name": result.name, "version": result.version, "sha256": result.sha256,
                          "signed": result.signed, "key_fingerprint": result.fingerprint}, indent=2))
        return 0
    if result.signed:
        print(pkg("ok_signed", "The package holds.", name=result.name, version=result.version, fingerprint=result.fingerprint))
    else:
        print(pkg("ok_unsigned", "The package holds, but it is not signed.", name=result.name, version=result.version), file=sys.stderr)
    if installed_text:
        print(installed_text)
    return 0


def _cmd_model_bundle(args: argparse.Namespace, bundle: Path, pkg) -> int:
    """`package verify|install BUNDLE.zip`: the signed bundle of compiled models of the detection service. Verifying only reads; installing is off unless the
    `model_bundles` switch is on, needs the public key of the owner of the registry and puts nothing in place unless the whole bundle checks out."""
    try:
        key = Path(args.public_key) if args.public_key else None
        if args.package_command == "verify":
            result = model_bundle.verify_bundle(bundle, key)
            text = pkg("models_ok", "The model bundle holds.", count=len(result.models), fingerprint=result.fingerprint)
        else:
            if not model_bundle.enabled():
                raise package_release.PackageError("models_off", "Installing model bundles is off.")
            if not args.models_registry or not args.models_dir:
                raise package_release.PackageError("models_needs_paths", "Installing a model bundle needs --models-registry and --models-dir.")
            result = model_bundle.install_bundle(bundle, Path(args.models_registry), Path(args.models_dir), key, allow_downgrade=args.allow_downgrade)
            text = pkg("models_installed", "Installed.", count=len(result.models), models=", ".join(result.models))
    except package_release.PackageError as exc:
        print("ERROR: " + pkg(exc.code, str(exc), **exc.params), file=sys.stderr)
        print(pkg("rejected", "The package was rejected: nothing was installed."), file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps({"ok": True, "kind": "models", "models": list(result.models), "files": list(result.files), "key_fingerprint": result.fingerprint}, indent=2))
    else:
        print(text)
    return 0


def cmd_evidence(args: argparse.Namespace) -> int:
    """`evidence verify|export`: check the chain of the outbox, or append the new attempts to it (and push them to the data lake
    when its address is set). Exporting is off unless the evidence_export switch is on; verifying only reads."""
    workspace_root = Path(args.workspace).resolve() if args.workspace else default_workspace_root()
    outbox = evidence_export.outbox_path(workspace_root)
    if args.evidence_command == "verify":
        path = Path(args.file) if args.file else outbox
        ok, count, detail = evidence_export.verify_chain(path)
        print(f"{'OK' if ok else 'FAIL'}: {count} envelope(s) checked in {path}" + ("" if ok else f" - {detail}"))
        return 0 if ok else 1
    if not evidence_export.export_enabled():
        print(
            "The evidence export is switched off: nothing was exported. Turn it on with HYDRA_UMC_UPDATER_EVIDENCE_EXPORT=1 "
            "or `evidence_export: true` in the settings.",
            file=sys.stderr,
        )
        return 1
    result = evidence_export.export_new(workspace_root)
    if result.error:
        print(f"ERROR: {result.error}", file=sys.stderr)
        return 1
    print(f"Exported {result.exported} new attempt(s) of {result.total} to {result.outbox}.")
    if not args.push:
        return 0
    url = args.url or settings.get_evidence_export_url()
    if not url:
        print("ERROR: --push needs the address of the data lake (--url or the evidence_export_url setting).", file=sys.stderr)
        return 1
    token = evidence_export.read_token(args.token_file or evidence_export.HYDRA_PROFILE.env_text("DATALAKE_TOKEN_FILE") or settings.get_evidence_export_token_file())
    pushed = evidence_export.push_pending(workspace_root, url, token=token, allow_plain_http=settings.get_evidence_export_allow_plain_http())
    print(f"Pushed {pushed.pushed} sample(s); {pushed.pending} still pending.")
    if pushed.error:
        print(f"ERROR: {pushed.error}", file=sys.stderr)
        return 1
    return 0


def cmd_rollback(args: argparse.Namespace) -> int:
    workspace_root = Path(args.workspace).resolve() if args.workspace else default_workspace_root()
    if not args.yes and not _confirmed(f"Put the newest backup of {args.project} back in place of the installed version?"):
        return 1
    lock = WorkspaceLock(workspace_root)
    try:
        lock.acquire()
    except (WorkspaceBusyError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    try:
        result = rollback_project(workspace_root, args.project)
    finally:
        lock.release()
    print(("OK  " if result.ok else "FAIL ") + result.message)
    return 0 if result.ok else 1


def _confirmed(question: str) -> bool:
    """Asks before something that changes an installation; scripts pass `--yes`."""
    try:
        answer = input(f"{question} [y/N] ")
    except EOFError:
        answer = ""
    if answer.strip().casefold() in {"y", "yes"}:
        return True
    print("Nothing was changed (answer y, or pass --yes in a script).", file=sys.stderr)
    return False


def cmd_prune_backups(args: argparse.Namespace) -> int:
    workspace_root = Path(args.workspace).resolve() if args.workspace else default_workspace_root()
    if args.keep < 0:
        print("--keep must not be negative", file=sys.stderr)
        return 1
    lock = WorkspaceLock(workspace_root)
    try:
        lock.acquire()
    except (WorkspaceBusyError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    try:
        groups = {**list_backups(workspace_root), **{f"{name}.unhealthy": paths for name, paths in list_unhealthy(workspace_root).items()}}
        total = sum(len(paths) for paths in groups.values())
        removed = prune_backups(workspace_root, keep=args.keep, dry_run=args.dry_run)
    finally:
        lock.release()
    verb = "Would remove" if args.dry_run else "Removed"
    for path in removed:
        print(f"{verb} {path}")
    print(f"{len(removed)} of {total} backup(s) {'would be ' if args.dry_run else ''}removed; kept the newest {args.keep} of each project.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hydra-umc-updater --cli",
        description="Detects, installs, and manually updates the HYDRA-UMC ecosystem's own projects on this machine.",
    )
    parser.add_argument("--version", action="version", version=f"hydra-umc-updater {__version__}")
    subparsers = parser.add_subparsers(dest="command")

    status_p = subparsers.add_parser("status", help="Show what's installed, its version, and the latest GitHub version of every project.")
    status_p.add_argument("--workspace", help="Workspace root to scan (default: this tool's own parent directory).")
    status_p.add_argument("--offline", action="store_true", help="Skip the GitHub check - local state only.")
    status_p.add_argument("--notes", action="store_true", help="Also print each project's real notes (family/parent, what's actually implemented, tech) below the table.")
    status_p.add_argument("--json", action="store_true", help="Machine-readable JSON instead of the human-readable table (ignores --notes).")
    status_p.set_defaults(func=cmd_status)

    install_p = subparsers.add_parser("install", help="Clone and build ONE project that isn't installed yet.")
    install_p.add_argument("project", help="Exact project name (see `status` for the full list).")
    install_p.add_argument("--workspace", help="Workspace root (default: this tool's own parent directory).")
    install_p.add_argument("--no-build", action="store_true", help="Clone only - skip running the project's own build script.")
    install_p.add_argument("--yes", action="store_true", help="Do not ask before installing (for scripts).")
    install_p.set_defaults(func=cmd_install)

    update_p = subparsers.add_parser("update", help="Pull and rebuild ONE project that's already installed.")
    update_p.add_argument("project", help="Exact project name (see `status` for the full list).")
    update_p.add_argument("--workspace", help="Workspace root (default: this tool's own parent directory).")
    update_p.add_argument("--no-build", action="store_true", help="Pull only - skip running the project's own build script.")
    update_p.add_argument("--yes", action="store_true", help="Do not ask before updating (for scripts).")
    update_p.set_defaults(func=cmd_update)

    rollback_p = subparsers.add_parser("rollback", help="Put the newest backup of ONE project back in place of the installed version.")
    rollback_p.add_argument("project", help="Exact project name.")
    rollback_p.add_argument("--workspace", help="Workspace root (default: this tool's own parent directory).")
    rollback_p.add_argument("--yes", action="store_true", help="Do not ask before (for scripts).")
    rollback_p.set_defaults(func=cmd_rollback)

    train_p = subparsers.add_parser(
        "train",
        help="Install a tested set of versions (a train) instead of the head of every project; dry run by default.",
    )
    train_sub = train_p.add_subparsers(dest="train_command", required=True)
    for train_name, train_help in (
        ("plan", "Explain what the train would install and why, changing nothing."),
        ("apply", "Install what differs from the train (needs --yes and the version_trains switch)."),
        ("rollback", "Put back the state saved before the last applied train (needs --yes and the switch)."),
    ):
        sub = train_sub.add_parser(train_name, help=train_help)
        if train_name != "rollback":
            sub.add_argument("file", help="The train file (see docs/CLI_REFERENCE.md for its shape).")
            sub.add_argument("--allow-downgrade", action="store_true", help="Allow installing an older version than the installed one.")
        sub.add_argument("--workspace", help="Workspace root (default: this tool's own parent directory).")
        sub.add_argument("--offline", action="store_true", help="Do not fetch: a pinned commit that is not here yet is a problem.")
        sub.add_argument("--json", action="store_true", help="Machine-readable plan.")
        if train_name == "rollback":
            sub.add_argument(
                "--remove-new",
                action="store_true",
                help="Also move the repositories the train cloned for the first time to the updater trash (needs --yes; "
                "refused if one has uncommitted changes or moved on).",
            )
        if train_name != "plan":
            sub.add_argument("--yes", action="store_true", help="Really install (otherwise a dry run).")
            sub.add_argument("--no-build", action="store_true", help="Skip each project's build-test script.")
        else:
            sub.set_defaults(yes=False, no_build=False)
        sub.set_defaults(func=cmd_train)

    make_p = train_sub.add_parser(
        "make",
        help="Write a train file (with its digest) for the projects checked out in the workspace, from the SDK release generator.",
    )
    make_p.add_argument("--out", required=True, help="Where to write the train file.")
    make_p.add_argument("--name", help="Name shown in the plan (default: the file name).")
    make_p.add_argument("--from-release", help="Read this ecosystem-release.json instead of running the generator.")
    make_p.add_argument("--force", action="store_true", help="Replace the output file if it exists.")
    make_p.add_argument(
        "--require-manifests",
        action="store_true",
        help="Refuse the train when a repository is not checked out, so its manifest_sha256 and depends_on cannot be filled in (default: it is left out with a note).",
    )
    make_p.add_argument(
        "--no-manifest-fill",
        action="store_true",
        help="Do not read the manifests: write only name, version and commit (the digest is still added).",
    )
    make_p.add_argument("--workspace", help="Workspace root (default: this tool's own parent directory).")
    make_p.set_defaults(func=cmd_train_make)

    trash_p = train_sub.add_parser(
        "trash",
        help="List what a rollback moved to the updater trash, or empty it by hand (irreversible, double confirmation).",
    )
    trash_p.add_argument("--list", action="store_true", help="Show the content of the trash (the default).")
    trash_p.add_argument("--empty", action="store_true", help="Delete the content of the trash for good (needs --yes and --i-understand).")
    trash_p.add_argument("--yes", action="store_true", help="First confirmation for --empty.")
    trash_p.add_argument("--i-understand", action="store_true", help="Second confirmation for --empty: the deletion cannot be undone.")
    trash_p.add_argument("--json", action="store_true", help="Machine-readable list.")
    trash_p.add_argument("--workspace", help="Workspace root (default: this tool's own parent directory).")
    trash_p.set_defaults(func=cmd_train_trash)

    sign_p = train_sub.add_parser(
        "sign",
        help="Write FILE.sig, an Ed25519 signature of the train, with a private key read from a file.",
    )
    sign_p.add_argument("file", help="The train file to sign.")
    sign_p.add_argument(
        "--key-file",
        help=f"File with the 64-hex-character private key, readable by its owner only (or {train_signing.PRIVATE_KEY_FILE_ENV}).",
    )
    sign_p.set_defaults(func=cmd_train_sign)

    pubkey_p = train_sub.add_parser("pubkey", help="Print the public key of a private key file, to pin it on the machines that install the trains.")
    pubkey_p.add_argument("--key-file", help="The private key file (or HYDRA_UMC_UPDATER_TRAIN_KEY_FILE).")
    pubkey_p.set_defaults(func=cmd_train_pubkey)

    keygen_p = train_sub.add_parser(
        "keygen",
        help="Make a new Ed25519 key pair for the trains (the private key stays in your own key folder).",
    )
    keygen_p.add_argument("--out-dir", help="Folder for the keys (default: ~/.hydra-umc-keys).")
    keygen_p.add_argument("--name", default="hydra_train", help="Base name of the key files (default: hydra_train).")
    keygen_p.set_defaults(func=cmd_train_keygen)

    plan_p = subparsers.add_parser(
        "deploy-plan",
        help="Show what the device would need to run what the workspace has (read-only; --apply --yes deploys, behind the os_deploy switch).",
    )
    plan_p.add_argument("--workspace", help="Workspace root (default: this tool's own parent directory).")
    plan_p.add_argument("--install-plan", help="The table of installers (default: HYDRA-UMC-OS/provisioning/install_plan.json in the workspace).")
    plan_p.add_argument("--device-root", help="Where the installed programs are on this machine (default: /opt/hydra-umc).")
    plan_p.add_argument("--json", action="store_true", help="Machine-readable plan.")
    plan_p.add_argument("--apply", action="store_true", help="Deploy the steps through hydra-umc-os (needs --yes and the os_deploy switch).")
    plan_p.add_argument("--yes", action="store_true", help="Confirm --apply.")
    plan_p.set_defaults(func=cmd_deploy_plan)

    evidence_p = subparsers.add_parser("evidence", help="Export the evidence of the update attempts to an outbox file (and the data lake), or verify it.")
    evidence_sub = evidence_p.add_subparsers(dest="evidence_command", required=True)
    export_p = evidence_sub.add_parser("export", help="Append the new attempts to the outbox (needs the evidence_export switch).")
    export_p.add_argument("--push", action="store_true", help="Also send the new envelopes to the data lake (POST /ingest/batch).")
    export_p.add_argument("--url", help="Base address of the data lake (default: the evidence_export_url setting).")
    export_p.add_argument("--token-file", help="File that holds the ingest token (default: the evidence_export_token_file setting).")
    export_p.add_argument("--workspace", help="Workspace root (default: this tool's own parent directory).")
    verify_p = evidence_sub.add_parser("verify", help="Check that the outbox (or a copy of it) is an unbroken chain.")
    verify_p.add_argument("--file", help="The outbox file to check (default: the one of the workspace).")
    verify_p.add_argument("--workspace", help="Workspace root (default: this tool's own parent directory).")
    for evidence_parser in (export_p, verify_p):
        evidence_parser.set_defaults(func=cmd_evidence)

    package_p = subparsers.add_parser("package", help="Verify and install the signed package (.tgz + .sha256 + .sig) of a release, or a signed bundle of compiled models (.zip; off by default).")
    package_sub = package_p.add_subparsers(dest="package_command", required=True)
    package_verify_p = package_sub.add_parser("verify", help="Check the hash, the signature (required unless require_signed_packages is off) and the contents of a package. Reads only.")
    package_verify_p.add_argument("file", help="The <project>-<version>.tgz file (.sha256 and .sig next to it).")
    package_install_p = package_sub.add_parser("install", help="Verify a package and put it in the workspace; a project name downloads the package of its latest release in the saved channel.")
    package_install_p.add_argument("target", help="A package file, or the name of a project.")
    package_install_p.add_argument("--workspace", help="Workspace root (default: this tool's own parent directory).")
    package_install_p.add_argument("--models-registry", help="For a model bundle (.zip): the registry.json of the detection service to update.")
    package_install_p.add_argument("--models-dir", help="For a model bundle (.zip): the models folder of the detection service.")
    package_install_p.add_argument("--allow-downgrade", action="store_true", help="For a model bundle: accept a model that goes to an older version or leaves the registry.")
    for package_parser in (package_verify_p, package_install_p):
        package_parser.add_argument("--public-key", help="For a model bundle (.zip): file with the public key of the owner of the registry (32 bytes, raw or as 64 hexadecimal digits).")
        package_parser.add_argument("--lang", choices=sorted(i18n.TRANSLATIONS), help="Language of the messages (default: the one of the window).")
        package_parser.add_argument("--json", action="store_true", help="Print the result as JSON when the package holds.")
        package_parser.set_defaults(func=cmd_package)

    manifest_p = subparsers.add_parser("manifest", help="Check the signature of an update manifest (reads only).")
    manifest_sub = manifest_p.add_subparsers(dest="manifest_command", required=True)
    manifest_verify_p = manifest_sub.add_parser("verify", help="Decide whether an update manifest passes: its Ed25519 signature against the trusted keys, or legacy while the switch is off.")
    manifest_verify_p.add_argument("manifest", help="The update manifest (JSON).")
    manifest_verify_p.add_argument("--trusted-keys", help="File of trusted public keys (default: the manifest_trusted_keys setting).")
    manifest_verify_p.add_argument("--require-asymmetric-signature", action="store_true", help="Refuse a manifest without an Ed25519 signature (default: the require_asymmetric_signature setting, off).")
    manifest_verify_p.add_argument("--now", help="The moment to check the validity window of the key at, as 2030-01-01T00:00:00Z (default: now).")
    manifest_verify_p.add_argument("--lang", choices=sorted(i18n.TRANSLATIONS), help="Language of the messages (default: the saved one).")
    manifest_verify_p.add_argument("--json", action="store_true", help="Print the result as JSON when the manifest passes.")
    manifest_verify_p.set_defaults(func=cmd_manifest_verify)

    image_p = subparsers.add_parser("image", help="Check a signed release of an operating-system image (reads only).")
    image_sub = image_p.add_subparsers(dest="image_command", required=True)
    image_verify_p = image_sub.add_parser("verify", help="Check release.json, its signature, the SHA-256 of the image and, if asked, the signed tag.")
    image_verify_p.add_argument("release", help="The release.json file (release.json.sig must be next to it).")
    image_verify_p.add_argument("image", help="The image file the release describes.")
    image_verify_p.add_argument("--trusted-keys", help="File of trusted public keys (default: the image_release_trusted_keys setting).")
    image_verify_p.add_argument("--require-tag", action="store_true", help="Also require a signed git tag on the same commit (git verify-tag).")
    image_verify_p.add_argument("--repo", help="Local clone in which the tag is checked (default: the image_release_repo setting).")
    image_verify_p.add_argument("--lang", choices=sorted(i18n.TRANSLATIONS), help="Language of the messages (default: the saved one).")
    image_verify_p.add_argument("--json", action="store_true", help="Print the result as JSON when the release holds.")
    image_verify_p.set_defaults(func=cmd_image_verify)
    image_delta_p = image_sub.add_parser("delta-apply", help="Rebuild the image of a signed release in the other slot from the running image and a signed delta (off unless the image_delta setting is on).")
    image_delta_p.add_argument("release", help="The release.json file of the new image (release.json.sig must be next to it).")
    image_delta_p.add_argument("delta", help="The folder of the delta (delta.json, delta.bin and delta.json.sig).")
    image_delta_p.add_argument("--base", required=True, help="The image of the running slot the delta was made from (it is only read).")
    image_delta_p.add_argument("--out-dir", required=True, help="The folder of the other slot: the new image is written here, only after every check holds.")
    image_delta_p.add_argument("--trusted-keys", help="File of trusted public keys (default: the image_release_trusted_keys setting).")
    image_delta_p.add_argument("--minimum-version", help="Refuse a release older than this version (for example the version of the running image).")
    image_delta_p.add_argument("--lang", choices=sorted(i18n.TRANSLATIONS), help="Language of the messages (default: the saved one).")
    image_delta_p.add_argument("--json", action="store_true", help="Print the result as JSON when the image was rebuilt.")
    image_delta_p.set_defaults(func=cmd_image_delta_apply)

    prune_p = subparsers.add_parser(
        "prune-backups",
        help="Remove old '<project>.backup-xxxxxxxx' folders, keeping the newest few of each project.",
    )
    prune_p.add_argument("--workspace", help="Workspace root (default: this tool's own parent directory).")
    prune_p.add_argument("--keep", type=int, default=2, help="How many of the newest backups of each project to keep (default 2).")
    prune_p.add_argument("--dry-run", action="store_true", help="Only list what would be removed.")
    prune_p.set_defaults(func=cmd_prune_backups)

    return parser


def _workspace_from_gui_arguments() -> Path | None:
    """`--workspace PATH` also works when the window is opened."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--workspace")
    known, _unknown = parser.parse_known_args(sys.argv[1:])
    if known.workspace:
        return Path(known.workspace).expanduser().resolve()
    return None


def main() -> int:
    if "--cli" not in sys.argv:
        try:
            from .qt_gui import launch_qt_gui
        except ImportError:
            # A checkout can still run its original dependency-free desktop
            # shell before `pip install -e '.[gui]'` has been performed. This
            # is a compatibility bridge, not the preferred visual path.
            try:
                from .gui import launch_gui
            except ImportError:
                print("The Qt Quick GUI is not installed and tkinter is unavailable. "
                      "Use `--cli` on a headless system, or run the project build "
                      "to install the optional PySide6 GUI runtime.", file=sys.stderr)
            else:
                print("Qt Quick GUI runtime is not installed; starting the legacy "
                      "Tkinter fallback. Run build.bat/build.sh to enable the new "
                      "visual desktop interface.", file=sys.stderr)
                return launch_gui(_workspace_from_gui_arguments() or resolve_workspace_root())
        else:
            return launch_qt_gui(_workspace_from_gui_arguments() or resolve_workspace_root())

    argv = [a for a in sys.argv[1:] if a != "--cli"]
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
