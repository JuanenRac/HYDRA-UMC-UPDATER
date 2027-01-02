# =============================================================================
# HYDRA-UMC-UPDATER - Qt Quick / QML GUI bridge: qt_gui.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
# =============================================================================
"""The visual QML shell over the updater's existing, conservative core.

This module deliberately contains no alternative update implementation.  QML
calls this bridge; the bridge calls the same discover_workspace(), GitHub
discovery and install_or_update() functions used by the CLI.  That keeps the
new game-like desktop presentation honest: it is visualising the real updater,
not a separate demo whose data can drift away from the command-line tool.

PySide6 is imported only when the desktop GUI is launched.  The CLI remains
stdlib-only and continues to work on a headless CM5 without Qt installed.
"""
from __future__ import annotations

from typing import Any

import ctypes
import logging
import sys
import threading
from dataclasses import replace
import time
import traceback
import webbrowser
from pathlib import Path

from PySide6.QtCore import Property, QCoreApplication, QEvent, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine

from . import __version__, evidence_export, i18n, settings, train
from .detect import LocalStatus, discover_workspace
from .github_client import RemoteStatus, default_etag_cache, discover_remote_projects, fetch_all
from .install import InstallResult, format_batch_list, install_or_update, order_batch, signature_required
from .registry import GITHUB_OWNER


DEPLOY_ORDER = ("all", "cm5", "user-pc", "mobile", "wearable", "dev-server")

#: Real, plain-text log file, one per real GUI run - the QML Activity Log
#: only ever shows the last 8 lines (see UpdaterBridge.activity's own
#: comment), so a real failure's own detail can already have scrolled out
#: of the visible window by the time someone notices something went
#: wrong. Every real activity line lands here too, unbounded, plus every
#: unhandled exception (including from a background thread, which Qt
#: would otherwise only ever print to a console this GUI doesn't have
#: when launched by double-click) - same real file-logger convention
#: this ecosystem's other desktop tools already use (e.g. URTC-TESTER's
#: own `_file_logger`, HYDRA-UMC-OS-REBUILDER's own qt_gui.py).
LOGS_DIR = Path.home() / ".hydra_umc_updater" / "logs"


def _setup_file_logging() -> Path:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOGS_DIR / f"gui_{time.strftime('%Y%m%d_%H%M%S')}.log"
    logger = logging.getLogger("hydra_umc_updater.gui")
    logger.setLevel(logging.INFO)
    handler = logging.FileHandler(log_path, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger.addHandler(handler)
    logger.info("HYDRA-UMC Updater GUI v%s starting - log file: %s", __version__, log_path)

    def _log_unhandled(exc_type, exc_value, exc_tb) -> None:
        logger.error("UNHANDLED EXCEPTION:\n%s", "".join(traceback.format_exception(exc_type, exc_value, exc_tb)))
        sys.__excepthook__(exc_type, exc_value, exc_tb)

    def _log_thread_exception(args: threading.ExceptHookArgs) -> None:
        # sys.excepthook never sees an exception that ends a background
        # thread; without this hook it would vanish (pythonw has no stderr).
        logger.error(
            "UNHANDLED EXCEPTION in thread %s:\n%s",
            args.thread.name if args.thread else "?",
            "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)),
        )

    sys.excepthook = _log_unhandled
    threading.excepthook = _log_thread_exception
    return log_path


_GUI_LOGGER = logging.getLogger("hydra_umc_updater.gui")


def _state_key(local: LocalStatus, remote: RemoteStatus | None) -> str:
    if not local.installed:
        return "state_not_installed"
    if local.version is None:
        return "state_unknown_local"
    if remote is None:
        return "state_installed_not_checked"
    if remote.version is None:
        return "state_installed_github_unknown"
    if local.version < remote.version:
        return "state_outdated"
    if remote.version < local.version:
        return "state_ahead"
    return "state_up_to_date"


class UpdaterBridge(QObject):
    """A small QML-facing state model over the actual updater services."""

    projectsChanged = Signal()
    selectionChanged = Signal()
    summaryChanged = Signal()
    statusChanged = Signal()
    busyChanged = Signal()
    activityChanged = Signal()
    operationChanged = Signal()
    languageChanged = Signal()
    deployOptionsChanged = Signal()
    _remoteResult = Signal(object, object, object)
    _actionResult = Signal(str, object)
    _operationCheckpoint = Signal(str, str)
    _batchProject = Signal(int, int, str)

    def __init__(self, workspace_root: Path, log_file_path: Path | None = None):
        super().__init__()
        self._workspace_root = workspace_root
        self._logFilePath = str(log_file_path) if log_file_path else ""
        self._locals: list[LocalStatus] = []
        self._remotes: dict[str, RemoteStatus] = {}
        # Every project is shown by default: the updater, the SDK and the
        # rebuilder are not "cm5" projects, and hiding them hides the tool's own updates.
        self._deploy = "all"
        self._selected = ""
        self._busy = False
        self._status = ""
        self._activity: list[str] = []
        self._operation_steps: list[dict[str, str]] = []
        self._operation_progress = 0
        self._active_phase = ""
        self._operation_visible = False
        self._batch_current = 1
        self._batch_total = 1
        self._batch_project = ""
        self._lang = i18n.resolve_initial_lang()
        self._remoteResult.connect(self._on_remote_result)
        self._actionResult.connect(self._on_action_result)
        self._operationCheckpoint.connect(self._on_operation_checkpoint)
        self._batchProject.connect(self._on_batch_project)
        self.refresh(False)

    # -- QML-visible properties -----------------------------------------
    @Property(str, notify=languageChanged)
    def language(self) -> str:
        return self._lang

    @Property(str, constant=True)
    def appVersion(self) -> str:
        return __version__

    @Property(str, notify=statusChanged)
    def status(self) -> str:
        return self._status

    @Property(bool, notify=busyChanged)
    def busy(self) -> bool:
        return self._busy

    @Property(str, notify=summaryChanged)
    def workspaceRoot(self) -> str:
        return str(self._workspace_root)

    @Property("QStringList", notify=activityChanged)  # type: ignore[arg-type]
    def activity(self) -> list[str]:
        return self._activity[-8:]

    @Property("QStringList", notify=activityChanged)  # type: ignore[arg-type]
    def fullActivity(self) -> list[str]:
        """Every real activity line this session, unbounded - unlike
        `activity` above (deliberately capped to the last 8 for the
        always-visible log strip), this backs the real copyable/scrollable
        log view - real user feedback (see HYDRA-UMC-OS-REBUILDER's own
        identical fix): a truncated view has no way to show or copy
        anything that already scrolled out of it."""
        return self._activity

    @Property(bool, constant=True)
    def signatureRequired(self) -> bool:
        """Whether commits must carry a valid signature before anything they
        bring is built; the window shows a warning banner when they do not."""
        return signature_required()

    @Property(bool, constant=True)
    def trainsEnabled(self) -> bool:
        """Whether the version-train switch is on; the window then shows a one-line hint about the train commands."""
        return train.trains_enabled()

    @Property(bool, constant=True)
    def evidenceExportEnabled(self) -> bool:
        """Whether the evidence-export switch is on; the window then shows a one-line hint about the evidence and deploy-plan commands."""
        return evidence_export.export_enabled()

    @Property(str, constant=True)
    def logFilePath(self) -> str:
        return self._logFilePath

    @Property("QVariantList", notify=operationChanged)  # type: ignore[arg-type]
    def operationSteps(self) -> list[dict[str, str]]:
        return self._operation_steps

    @Property(int, notify=operationChanged)
    def operationProgress(self) -> int:
        return self._operation_progress

    @Property(str, notify=operationChanged)
    def operationDetail(self) -> str:
        if not self._active_phase:
            return self.text("checkpoint_waiting")
        current = next((step for step in self._operation_steps if step["id"] == self._active_phase), None)
        return current["detail"] if current else self.text("checkpoint_waiting")

    @Property(bool, notify=operationChanged)
    def operationVisible(self) -> bool:
        """Whether the action panel should present the last approved flow.

        Keeping the checkpoint evidence visible after a result lets an
        operator review it. Selecting a different project returns the panel
        to its normal, project-specific action controls.
        """
        return self._operation_visible

    @Property(str, notify=operationChanged)
    def operationHeading(self) -> str:
        if self._batch_total <= 1:
            return self.text("checkpoint_title")
        return self._t(
            "checkpoint_batch_title",
            current=self._batch_current,
            total=self._batch_total,
            project=self._batch_project,
        )

    @Property(str, notify=selectionChanged)
    def selectedProject(self) -> str:
        return self._selected or self.text("selected_project_none")

    @Property(bool, notify=selectionChanged)
    def canInstall(self) -> bool:
        selected = self._selected_status()
        return selected is not None and not selected.installed

    @Property(bool, notify=selectionChanged)
    def canUpdate(self) -> bool:
        selected = self._selected_status()
        if selected is None or not selected.installed or selected.version is None:
            return False
        remote = self._remotes.get(selected.entry.name)
        return remote is not None and remote.version is not None and selected.version < remote.version

    @Property(int, notify=summaryChanged)
    def missingCount(self) -> int:
        return sum(1 for item in self._locals if not item.installed)

    @Property(bool, notify=summaryChanged)
    def canInstallAll(self) -> bool:
        return self.missingCount > 0  # type: ignore[operator]

    @Property(bool, notify=summaryChanged)
    def canUpdateAll(self) -> bool:
        return self.updateCount > 0  # type: ignore[operator]

    @Property(int, notify=summaryChanged)
    def discoveredCount(self) -> int:
        return len(self._locals)

    @Property(int, notify=summaryChanged)
    def installedCount(self) -> int:
        return sum(1 for item in self._locals if item.installed)

    @Property(int, notify=summaryChanged)
    def updateCount(self) -> int:
        return sum(
            1 for item in self._locals
            if _state_key(item, self._remotes.get(item.entry.name)) == "state_outdated"
        )

    @Property("QVariantList", notify=deployOptionsChanged)  # type: ignore[arg-type]
    def deployOptions(self) -> list[dict[str, str]]:
        return [
            {"key": key, "label": self._t("deploy_all", count=len(self._locals)) if key == "all" else self._t(f"deploy_{key}")}
            for key in DEPLOY_ORDER
        ]

    @Property("QVariantList", notify=projectsChanged)  # type: ignore[arg-type]
    def projects(self) -> list[dict[str, object]]:
        ordered = sorted(
            self._locals,
            key=lambda item: (
                item.entry.family.casefold(),
                0 if item.entry.parent is None else 1,
                item.entry.name.casefold(),
            ),
        )
        visible: list[dict[str, object]] = []
        for item in ordered:
            entry = item.entry
            if self._deploy != "all" and entry.deploy != self._deploy:
                continue
            remote = self._remotes.get(entry.name)
            state_key = _state_key(item, remote)
            visible.append({
                "name": entry.name,
                "family": entry.family,
                "isChild": bool(entry.parent),
                "maturity": self.text(f"maturity_{entry.maturity}"),
                "role": self.text(f"role_{entry.role}"),
                "stack": entry.stack,
                "deploy": self.text(f"deploy_{entry.deploy}"),
                "local": str(item.version) if item.version else ("-" if not item.installed else "?"),
                "github": str(remote.version) if remote and remote.version else "-",
                "state": self.text(state_key),
                "stateKey": state_key,
                "notes": entry.notes or self.text("notes_empty"),
                "tech": ", ".join(entry.tech),
            })
        return visible

    # -- Localisation / selection ---------------------------------------
    @Slot(str, result=str)
    def text(self, key: str) -> str:
        return self._t(key)

    def _t(self, key: str, **kwargs: object) -> str:
        """Python-side translation helper; QML calls the no-keyword Slot."""
        return i18n.t(self._lang, key, **kwargs)

    @Slot(str)
    def setLanguage(self, language: str) -> None:
        if language not in {code for code, _label in i18n.LANGUAGES}:
            return
        self._lang = language
        if not i18n.save_lang_preference(language):
            self._append_activity(self._t("msg_settings_not_saved", path=settings.SETTINGS_PATH))
        self.languageChanged.emit()
        self.deployOptionsChanged.emit()
        self.projectsChanged.emit()
        self.summaryChanged.emit()

    @Slot(str)
    def setDeploy(self, deploy: str) -> None:
        if deploy in DEPLOY_ORDER:
            self._deploy = deploy
            self.projectsChanged.emit()

    @Slot(str)
    def selectProject(self, name: str) -> None:
        # Do not allow a second row to hide the evidence while an actual
        # install/update thread is still running. Once it ends, a new row is
        # precisely the operator's cue to return to the normal action panel.
        if self._busy and self._operation_visible:
            return
        self._selected = name if any(item.entry.name == name for item in self._locals) else ""
        if self._operation_visible:
            self._operation_visible = False
            self.operationChanged.emit()
        self.selectionChanged.emit()

    @Slot(str)
    def setWorkspaceUrl(self, url: str) -> None:
        if self._busy:
            return  # the folder must not change under a running install or update
        path = QUrl(url).toLocalFile() if url.startswith("file:") else url
        if not path:
            return
        self._workspace_root = Path(path)
        # Remember this choice, so it is not reset to
        # main.py's own default_workspace_root() on every single launch.
        if not settings.save_workspace_root(self._workspace_root):
            self._append_activity(self._t("msg_settings_not_saved", path=settings.SETTINGS_PATH))
        self._append_activity(self.text("log_workspace_changed").format(path=self._workspace_root))
        self.summaryChanged.emit()
        self.refresh(False)

    @Slot()
    def openSelectedGithub(self) -> None:
        if self._selected:
            webbrowser.open(f"https://github.com/{GITHUB_OWNER}/{self._selected}")

    # -- Actual updater operations --------------------------------------
    @Slot()
    def noteCloseRefused(self) -> None:
        self._append_activity(self.text("msg_close_while_busy"))

    @Slot(bool)
    def refresh(self, offline: bool) -> None:
        if self._busy:
            return
        self._set_busy(True, self.text("status_scanning"))
        self._append_activity(self.text("log_local_scan"))
        local_discovery = discover_workspace(self._workspace_root)
        for error in local_discovery.errors:
            self._append_activity(f"WARNING: {error}")
        self._locals = list(local_discovery.projects)
        self._remotes = {}
        self.projectsChanged.emit()
        self.summaryChanged.emit()
        self.selectionChanged.emit()
        self.deployOptionsChanged.emit()
        if offline:
            self._set_busy(False, self.text("status_ready_offline"))
            self._append_activity(self.text("log_offline_ready").format(projects=len(self._locals)))
            return
        self._status = self.text("status_checking_github")
        self.statusChanged.emit()
        self._append_activity(self.text("log_github_check"))

        def worker() -> None:
            try:
                try:
                    discovery = discover_remote_projects(cache=default_etag_cache())
                    remotes = {status.entry.name: status for status in discovery.projects}
                    errors: tuple[str, ...] = discovery.errors
                except RuntimeError as exc:
                    remotes = fetch_all([status.entry for status in self._locals])
                    errors = (f"Remote discovery unavailable: {exc}",)
            except Exception as exc:  # noqa: BLE001 - the window must leave "busy" whatever happens
                _GUI_LOGGER.exception("GitHub check failed")
                remotes = {}
                errors = (f"GitHub check failed: {type(exc).__name__}: {exc}",)
            local_by_name = {status.entry.name: status for status in self._locals}
            entries = {name: status.entry for name, status in local_by_name.items()}
            entries.update({name: status.entry for name, status in remotes.items()})
            combined = [
                local_by_name.get(name, LocalStatus(entry=entry, path=self._workspace_root / name, installed=False, version=None))
                for name, entry in entries.items()
            ]
            self._remoteResult.emit(combined, remotes, errors)

        threading.Thread(target=worker, daemon=True, name="hydra-umc-updater-github").start()

    @Slot(str, bool)
    def performSelected(self, action: str, skip_build: bool) -> None:
        if self._busy:
            return
        selected = next((item for item in self._locals if item.entry.name == self._selected), None)
        if selected is None:
            self._append_activity(self.text("msg_select_project_first"))
            return
        if action == "install" and selected.installed:
            self._append_activity(self.text("msg_already_installed").format(name=selected.entry.name, path=selected.path))
            return
        if action == "update" and not selected.installed:
            self._append_activity(self.text("msg_not_installed_yet").format(name=selected.entry.name))
            return
        verb = self.text("action_installing" if action == "install" else "action_updating")
        self._start_operation(skip_build)
        self._set_busy(True, self.text("status_action_progress").format(verb=verb, name=selected.entry.name))
        self._append_activity(self.text("log_action_started").format(verb=verb, name=selected.entry.name))
        workspace_root = self._workspace_root

        def worker() -> None:
            def report(phase: str, detail: str) -> None:
                self._operationCheckpoint.emit(phase, detail)

            try:
                results = install_or_update(selected.entry, workspace_root, build=not skip_build, progress=report)
            except Exception as exc:  # noqa: BLE001 - always hand a result back, or the window stays busy forever
                _GUI_LOGGER.exception("install or update of %s failed", selected.entry.name)
                results = [InstallResult(False, f"{type(exc).__name__}: {exc}")]
            self._actionResult.emit(selected.entry.name, results)

        threading.Thread(target=worker, daemon=True, name="hydra-umc-updater-action").start()

    def _batch_targets(self, action: str) -> list[LocalStatus] | None:
        """The projects a batch would handle, in the order it would handle them (None for an unknown action)."""
        if action == "install":
            targets = [item for item in self._locals if not item.installed]
        elif action == "update":
            targets = [
                item for item in self._locals
                if _state_key(item, self._remotes.get(item.entry.name)) == "state_outdated"
            ]
        else:
            return None
        # The SDK first and the updater itself last, so a batch never replaces
        # the program that is running it halfway through.
        # A project also goes after the ones its manifest says it depends on.
        by_name = {item.entry.name: item for item in targets}
        depends = {name: item.entry.depends_on for name, item in by_name.items()}
        return [by_name[name] for name in order_batch(list(by_name), depends)]

    @Slot(str, result=str)
    def batchPreview(self, action: str) -> str:
        """The exact list a batch of this action would run, for the confirmation dialog."""
        targets = self._batch_targets(action) or []
        return format_batch_list(
            [item.entry.name for item in targets],
            depends_on={item.entry.name: item.entry.depends_on for item in targets},
        )

    @Slot(str, result="QVariantList")
    def batchNames(self, action: str) -> list[str]:
        """The names a batch of this action would run now; the dialog keeps them and hands them back to `performBatch`."""
        return [item.entry.name for item in (self._batch_targets(action) or [])]

    @Slot(str, bool, "QVariantList")
    def performBatch(self, action: str, skip_build: bool, confirmed: list | None = None) -> None:
        """Run one operator-confirmed, sequential batch of safe actions.

        This is intentionally not background auto-maintenance. The user has
        explicitly selected Install-all-missing or Update-all-outdated in the
        GUI, and every child action still uses the same clone/fetch,
        anti-rollback and non-versioning build-test path as a single action.
        A failed project is recorded but does not prevent independent later
        projects from being checked, giving the operator a complete batch
        report without sacrificing any repository's fail-closed guardrails.
        """
        if self._busy:
            return
        targets = self._batch_targets(action)
        if targets is None:
            return
        if confirmed is not None:
            # only what the dialog showed: a check that finished while it was open adds nothing
            targets = [item for item in targets if item.entry.name in set(confirmed)]
        if not targets:
            self._append_activity(self.text("msg_batch_nothing_to_do"))
            return
        workspace_root = self._workspace_root

        verb = self.text("action_installing" if action == "install" else "action_updating")
        self._start_operation(skip_build, batch_total=len(targets))
        self._set_busy(True, self._t("status_batch_progress", verb=verb, total=len(targets)))
        self._append_activity(self._t("log_batch_started", verb=verb, total=len(targets)))

        def worker() -> None:
            outcome: list[object] = []
            for index, selected in enumerate(targets, start=1):
                self._batchProject.emit(index, len(targets), selected.entry.name)

                def report(phase: str, detail: str, *, position: int = index, total: int = len(targets), name: str = selected.entry.name) -> None:
                    self._operationCheckpoint.emit(phase, f"[{position}/{total}] {name}: {detail}")

                try:
                    outcome.extend(
                        result if result.ok else replace(result, message=f"{selected.entry.name}: {result.message}")
                        for result in install_or_update(
                            selected.entry,
                            workspace_root,
                            build=not skip_build,
                            progress=report,
                        )
                    )
                except Exception as exc:  # noqa: BLE001 - one broken project must not strand the whole batch
                    _GUI_LOGGER.exception("install or update of %s failed", selected.entry.name)
                    outcome.append(InstallResult(False, f"{selected.entry.name}: {type(exc).__name__}: {exc}"))
            self._actionResult.emit(self._t("batch_result_name", total=len(targets)), outcome)

        threading.Thread(target=worker, daemon=True, name="hydra-umc-updater-batch").start()

    @Property(str, notify=selectionChanged)
    def selectedNotes(self) -> str:
        selected = next((item for item in self._locals if item.entry.name == self._selected), None)
        if selected is None:
            return self.text("note_default")
        entry = selected.entry
        tech = f"\n{self.text('note_tech').format(tech=', '.join(entry.tech))}" if entry.tech else ""
        return f"{entry.notes or self.text('notes_empty')}{tech}\n{self.text('note_build').format(build=entry.note or self.text('build_empty'))}"

    # -- Worker completions ----------------------------------------------
    @Slot(object, object, object)
    def _on_remote_result(self, locals_: Any, remotes: Any, errors: Any) -> None:
        self._locals = list(locals_)  # type: ignore[arg-type]
        self._remotes = dict(remotes)  # type: ignore[arg-type]
        error_list = tuple(errors)  # type: ignore[arg-type]
        self.projectsChanged.emit()
        self.summaryChanged.emit()
        self.selectionChanged.emit()
        self.deployOptionsChanged.emit()
        self._set_busy(False, "; ".join(error_list[:2]) if error_list else self.text("status_ready"))
        self._append_activity(self.text("log_github_ready").format(projects=len(self._locals)))

    @Slot(str, object)
    def _on_action_result(self, name: str, results: Any) -> None:
        outcome = list(results)  # type: ignore[arg-type]
        ok = all(result.ok for result in outcome)
        self._finish_operation(ok, outcome)
        self._set_busy(False, self.text("status_ready"))
        result_key = "log_result_ok" if ok else "log_result_failed"
        self._append_activity(self.text("log_action_finished").format(name=name, result=self.text(result_key)))
        self.refresh(False)

    @Slot(str, str)
    def _on_operation_checkpoint(self, phase: str, detail: str) -> None:
        step_index = next((index for index, step in enumerate(self._operation_steps) if step["id"] == phase), None)
        if step_index is None:
            return
        self._active_phase = phase
        for index, step in enumerate(self._operation_steps):
            if index < step_index and step["state"] != "skipped":
                step["state"] = "done"
            elif index == step_index and step["state"] != "skipped":
                step["state"] = "active"
        self._operation_steps[step_index]["detail"] = detail
        if self._batch_total > 1:
            phase_fraction = step_index / max(len(self._operation_steps) - 1, 1)
            self._operation_progress = int(((self._batch_current - 1 + phase_fraction) / self._batch_total) * 100)
        else:
            self._operation_progress = int((step_index / len(self._operation_steps)) * 100)
        self._append_activity(f"[{step_index + 1}/{len(self._operation_steps)}] {detail}")
        self.operationChanged.emit()

    @Slot(int, int, str)
    def _on_batch_project(self, current: int, total: int, name: str) -> None:
        self._batch_current = current
        self._batch_total = total
        self._batch_project = name
        self._active_phase = "preflight"
        for step in self._operation_steps:
            if step["state"] != "skipped":
                step["state"] = "pending"
                step["detail"] = self.text("checkpoint_waiting")
        if self._operation_steps:
            self._operation_steps[0]["state"] = "active"
        self._operation_progress = int(((current - 1) / total) * 100)
        self._append_activity(self._t("log_batch_project", current=current, total=total, name=name))
        self.operationChanged.emit()

    def _start_operation(self, skip_build: bool, *, batch_total: int = 1) -> None:
        steps = [
            ("preflight", "checkpoint_preflight"),
            ("source", "checkpoint_source"),
            ("validation", "checkpoint_validation"),
            ("signature", "checkpoint_signature"),
            ("build", "checkpoint_build_skipped" if skip_build else "checkpoint_build"),
            ("complete", "checkpoint_complete"),
        ]
        self._operation_steps = [
            {
                "id": phase,
                "label": self.text(label),
                "detail": self.text("checkpoint_waiting"),
                "state": "skipped" if (phase == "build" and skip_build) or (phase == "signature" and not signature_required()) else "pending",
            }
            for phase, label in steps
        ]
        self._operation_progress = 0
        self._active_phase = "preflight"
        self._operation_visible = True
        self._batch_current = 1
        self._batch_total = batch_total
        self._batch_project = ""
        self.operationChanged.emit()

    def _finish_operation(self, ok: bool, outcome: list[Any]) -> None:
        if ok:
            for step in self._operation_steps:
                if step["state"] != "skipped":
                    step["state"] = "done"
            self._active_phase = "complete"
            self._operation_steps[-1]["detail"] = self.text("checkpoint_complete_detail")
            self._operation_progress = 100
        else:
            active = next((step for step in self._operation_steps if step["state"] == "active"), self._operation_steps[0])
            active["state"] = "failed"
            # every failure of a batch stays on screen, not only the first one
            failures = [result.message for result in outcome if not result.ok]
            active["detail"] = "\n".join(failures) if failures else self.text("checkpoint_failed")
            for message in failures:
                self._append_activity(message)
            self._active_phase = active["id"]
        for result in outcome:
            output = getattr(result, "output", "")
            if output:
                lines = [line.strip() for line in output.splitlines() if line.strip()]
                for line in lines[-4:]:
                    self._append_activity(f"  {line[:180]}")
        self.operationChanged.emit()

    def _set_busy(self, busy: bool, status: str) -> None:
        self._busy = busy
        self._status = status
        self.busyChanged.emit()
        self.statusChanged.emit()

    def _append_activity(self, text: str) -> None:
        line = text.replace("\n", " ")
        self._activity.append(line)
        _GUI_LOGGER.info(line)
        self.activityChanged.emit()

    def _selected_status(self) -> LocalStatus | None:
        return next((item for item in self._locals if item.entry.name == self._selected), None)


def _set_windows_app_id() -> None:
    """Gives the process its own identity on Windows, so the taskbar shows this window's icon and not the one of Python."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("ElectroHobby3D.HYDRA-UMC.Updater")
        except (AttributeError, OSError):
            pass


def launch_qt_gui(workspace_root: Path) -> int:
    """Launch the QML desktop application and return its Qt event-loop code."""
    log_path = _setup_file_logging()
    _set_windows_app_id()
    app = QGuiApplication.instance() or QGuiApplication(sys.argv)
    app.setApplicationName("HYDRA-UMC-UPDATER")
    app.setApplicationDisplayName("HYDRA-UMC Updater")  # type: ignore[attr-defined]
    # Windows receives a native .ico rendered from the official SVG identity
    # asset. The SVG is a safe fallback for a fresh source checkout where the
    # generated ICO has not yet been produced.
    # The icons live inside the package, so they are there also when it is installed (by another tool, from git) and not run from its own folder.
    assets = Path(__file__).with_name("assets")
    icon = assets / "HYDRA_UMC_ICON.ico"
    if not icon.is_file():
        icon = assets / "HYDRA_UMC_ICON.svg"
    app.setWindowIcon(QIcon(str(icon)))  # type: ignore[attr-defined]
    engine = QQmlApplicationEngine()
    bridge = UpdaterBridge(workspace_root, log_path)
    engine.rootContext().setContextProperty("backend", bridge)
    qml_path = Path(__file__).with_name("qml") / "Main.qml"
    engine.load(QUrl.fromLocalFile(str(qml_path)))
    if not engine.rootObjects():
        return 1
    # The window is given the icon itself as well, so it does not depend on the application-wide one being picked up.
    for window in engine.rootObjects():
        if hasattr(window, "setIcon"):
            window.setIcon(app.windowIcon())  # type: ignore[attr-defined]
    code = app.exec()
    # The windows go first, while the bridge their bindings read still exists: the other way round every binding of the window reads a null `backend` while it closes and the
    # console fills with "Cannot read property ... of null".
    for window in engine.rootObjects():
        window.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    del engine
    del bridge
    return code
