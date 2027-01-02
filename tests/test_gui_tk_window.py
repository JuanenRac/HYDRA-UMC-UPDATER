# =============================================================================
# HYDRA-UMC-UPDATER - tests/test_gui_tk_window.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0 - see LICENSE
# =============================================================================
"""The window of the fallback (Tk) interface, run for real on a virtual screen: the rows and their nesting, the counters, the state of each row, the deploy
filter, the selection and its notes, the switch of language, the messages that stop a wrong action and the install that runs in a thread. Skipped when Tk or
a screen is missing (the coverage job starts a virtual screen); nothing here touches the network or a real workspace."""
from __future__ import annotations

import time
from pathlib import Path
from types import SimpleNamespace

import pytest

tk = pytest.importorskip("tkinter")

from hydra_umc_updater import gui, i18n  # noqa: E402
from hydra_umc_updater.detect import LocalStatus  # noqa: E402
from hydra_umc_updater.github_client import RemoteStatus  # noqa: E402
from hydra_umc_updater.install import InstallResult  # noqa: E402
from hydra_umc_updater.registry import ProjectEntry  # noqa: E402
from hydra_umc_updater.version_parse import Version  # noqa: E402


def _entry(name: str, deploy: str = "cm5", parent: str | None = None) -> ProjectEntry:
    return ProjectEntry(
        name=name, stack="python", version_file="pyproject.toml", pattern="version", deploy=deploy, family="Family", parent=parent,
        notes=f"Notes of {name}", note="Build it", tech=("python", "qt"),
    )


def _local(name: str, version: str | None, installed: bool = True, **kwargs) -> LocalStatus:
    return LocalStatus(entry=_entry(name, **kwargs), path=Path("/nowhere") / name, installed=installed, version=Version.from_string(version) if version else None)


def _remote(item: LocalStatus, version: str | None) -> RemoteStatus:
    return RemoteStatus(entry=item.entry, version=Version.from_string(version) if version else None, error=None if version else "down", url="u")


class Boxes:
    """The message boxes of the window, recorded instead of shown."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch, answer: bool = True) -> None:
        self.calls: list[tuple[str, str]] = []
        for kind in ("showinfo", "showwarning", "showerror"):
            monkeypatch.setattr(gui.messagebox, kind, lambda title, message, _kind=kind, **kw: self.calls.append((_kind, message)))
        monkeypatch.setattr(gui.messagebox, "askyesno", lambda title, message, **kw: self.calls.append(("askyesno", message)) or answer)

    def kinds(self) -> list[str]:
        return [kind for kind, _ in self.calls]


@pytest.fixture()
def window(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("Tk has no screen to open a window on")
    root.withdraw()
    projects = [
        _local("ALPHA", "1.0.0"),
        _local("CHILD", "1.0.0", parent="ALPHA"),
        _local("BETA", None, installed=False),
        _local("GAMMA", "2.0.0", deploy="mobile"),
    ]
    monkeypatch.setattr(gui, "discover_workspace", lambda _root: SimpleNamespace(projects=list(projects), errors=()))
    monkeypatch.setattr(gui, "discover_remote_projects", lambda **_kw: (_ for _ in ()).throw(RuntimeError("no network in the tests")))
    monkeypatch.setattr(gui, "fetch_all", lambda _entries: {})
    monkeypatch.setattr(tk.Toplevel, "grab_set", lambda self: None, raising=False)
    app = gui.UpdaterGUI(root, tmp_path)
    app.offline_var.set(True)
    yield app, projects
    root.destroy()


def _wait_until_idle(app, seconds: float = 10.0) -> None:
    deadline = time.monotonic() + seconds
    while app._busy and time.monotonic() < deadline:
        app.root.update()
        time.sleep(0.02)
    assert not app._busy, "the window stayed busy"


def test_the_state_of_a_row_for_every_combination() -> None:
    local = _local("X", "1.0.0")
    assert gui._state_key(_local("X", None, installed=False), None) == "state_not_installed"
    assert gui._state_key(_local("X", None), None) == "state_unknown_local"
    assert gui._state_key(local, None) == "state_installed_not_checked"
    assert gui._state_key(local, _remote(local, None)) == "state_installed_github_unknown"
    assert gui._state_key(local, _remote(local, "1.1.0")) == "state_outdated"
    assert gui._state_key(local, _remote(local, "0.9.0")) == "state_ahead"
    assert gui._state_key(local, _remote(local, "1.0.0")) == "state_up_to_date"


def test_the_rows_are_a_tree_with_the_children_under_their_parent(window) -> None:
    app, _ = window
    assert set(app.tree.get_children("")) == {"ALPHA", "BETA", "GAMMA"}
    assert app.tree.get_children("ALPHA") == ("CHILD",)
    assert app.tree.item("BETA", "values")[-1] == app.t("state_not_installed")
    assert app.tree.item("ALPHA", "values")[-1] == app.t("state_installed_not_checked")


def test_the_counters_follow_what_is_installed_and_what_is_outdated(window) -> None:
    app, projects = window
    assert app.metric_detected[0].cget("text") == "4"
    assert app.metric_installed[0].cget("text") == "3"
    assert app.metric_updates[0].cget("text") == "0"
    app.remotes = {"ALPHA": _remote(projects[0], "1.5.0")}
    app._update_summary()
    app._render_rows()
    assert app.metric_updates[0].cget("text") == "1"
    assert app.tree.item("ALPHA", "values")[-1] == app.t("state_outdated")


def test_selecting_a_row_shows_its_notes_and_nothing_selected_shows_the_default(window) -> None:
    app, _ = window
    app.tree.selection_set("ALPHA")
    app._on_select()
    assert app.selected_project_lbl.cget("text") == "ALPHA"
    assert "Notes of ALPHA" in app.note_var.get() and "python, qt" in app.note_var.get()
    app.tree.selection_set("CHILD")
    app._on_select()
    assert "ALPHA" in app.note_var.get()
    app.tree.selection_remove("CHILD")
    app._on_select()
    assert app.note_var.get() == app.t("note_default")
    assert app.selected_project_lbl.cget("text") == app.t("selected_project_none")


def test_a_rendered_selection_survives_a_new_render(window) -> None:
    app, _ = window
    app.tree.selection_set("GAMMA")
    app._render_rows()
    assert app.tree.selection() == ("GAMMA",)
    assert app.selected_project_lbl.cget("text") == "GAMMA"


def test_the_deploy_filter_hides_the_other_targets(window) -> None:
    app, _ = window
    app.filter_var.set(app._deploy_label("mobile"))
    app._render_rows()
    assert app.tree.get_children("") == ("GAMMA",)
    app.filter_var.set(app._deploy_label("all"))
    app._render_rows()
    assert len(app.tree.get_children("")) == 3


def test_every_language_relabels_the_window_and_is_remembered(window) -> None:
    app, _ = window
    for label, code in list(app._lang_by_label.items()):
        app.lang_var.set(label)
        app._on_lang_selected()
        assert app.lang == code
        assert app.subtitle_lbl.cget("text") == i18n.t(code, "ui_subtitle")
        assert app.refresh_btn.cget("text") == i18n.t(code, "refresh_button")
    app.lang_var.set(next(iter(app._lang_by_label)))
    app._on_lang_selected()


def test_an_unknown_language_label_changes_nothing(window) -> None:
    app, _ = window
    before = app.lang
    app.lang_var.set("not a language")
    app._on_lang_selected()
    assert app.lang == before


def test_install_and_update_say_why_they_cannot_go_on(window, monkeypatch: pytest.MonkeyPatch) -> None:
    app, _ = window
    boxes = Boxes(monkeypatch)
    app._install_selected()
    app._update_selected()
    assert boxes.kinds() == ["showinfo", "showinfo"]
    app.tree.selection_set("ALPHA")
    app._install_selected()
    app.tree.selection_set("BETA")
    app._update_selected()
    assert boxes.kinds()[2:] == ["showwarning", "showwarning"]
    assert not app._busy


def test_a_confirmation_that_is_refused_starts_nothing(window, monkeypatch: pytest.MonkeyPatch) -> None:
    app, _ = window
    boxes = Boxes(monkeypatch, answer=False)
    started: list[str] = []
    monkeypatch.setattr(gui, "install_or_update", lambda *a, **k: started.append("go") or [])
    app.tree.selection_set("BETA")
    app._install_selected()
    assert boxes.kinds() == ["askyesno"] and started == [] and not app._busy


def test_an_install_runs_in_a_thread_reports_progress_and_the_result(window, monkeypatch: pytest.MonkeyPatch) -> None:
    app, _ = window
    boxes = Boxes(monkeypatch)

    def fake_install(entry, workspace, build, progress):
        progress("copy", "copying files")
        return [InstallResult(True, f"installed {entry.name}")]

    monkeypatch.setattr(gui, "install_or_update", fake_install)
    app.tree.selection_set("BETA")
    app._install_selected()
    _wait_until_idle(app)
    assert ("showinfo", "BETA:\n\nOK  installed BETA") in boxes.calls
    assert "BETA" in app.activity_log.get("1.0", "end")


def test_an_install_that_raises_is_reported_as_a_failure_and_the_window_is_free_again(window, monkeypatch: pytest.MonkeyPatch) -> None:
    app, _ = window
    boxes = Boxes(monkeypatch)

    def broken(entry, workspace, build, progress):
        raise RuntimeError("disk full")

    monkeypatch.setattr(gui, "install_or_update", broken)
    app.tree.selection_set("ALPHA")
    app._update_selected()
    _wait_until_idle(app)
    errors = [message for kind, message in boxes.calls if kind == "showerror"]
    assert errors and "FAIL RuntimeError: disk full" in errors[0]


def test_a_second_action_is_refused_while_one_runs(window, monkeypatch: pytest.MonkeyPatch) -> None:
    app, _ = window
    boxes = Boxes(monkeypatch)
    app._set_busy(True, "working")
    app.tree.selection_set("ALPHA")
    app._update_selected()
    app._refresh(offline=True)
    assert boxes.kinds() == []
    assert app.status_var.get() == "working"
    app._set_busy(False, "idle")
    assert app.refresh_btn.cget("state") == "normal"


def test_the_list_that_comes_back_from_github_replaces_the_rows(window) -> None:
    app, projects = window
    app._set_busy(True, "checking")
    extra = _local("DELTA", None, installed=False)
    app._work_queue.put(("progress", "halfway"))
    app._work_queue.put(("remotes", (projects + [extra], {"ALPHA": _remote(projects[0], "1.0.0")}, ("a source is down",))))
    app._poll_queue()
    assert not app._busy
    assert "DELTA" in app.tree.get_children("")
    assert app.tree.item("ALPHA", "values")[-1] == app.t("state_up_to_date")


def test_the_repository_of_the_selected_project_is_opened(window, monkeypatch: pytest.MonkeyPatch) -> None:
    app, _ = window
    opened: list[str] = []
    monkeypatch.setattr(gui.webbrowser, "open", lambda url: opened.append(url))
    app._open_selected_github()
    assert opened == []
    app.tree.selection_set("GAMMA")
    app._open_selected_github()
    assert opened and opened[0].endswith("/GAMMA")


def test_choosing_another_workspace_scans_it_and_cancelling_changes_nothing(window, monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    app, _ = window
    before = app.workspace_root
    monkeypatch.setattr(gui.filedialog, "askdirectory", lambda **kw: "")
    app._choose_workspace()
    assert app.workspace_root == before
    other = tmp_path / "other"
    other.mkdir()
    monkeypatch.setattr(gui.filedialog, "askdirectory", lambda **kw: str(other))
    app._choose_workspace()
    assert app.workspace_root == other
    assert app.workspace_lbl.cget("text") == str(other)


def test_the_about_window_opens_and_closes(window) -> None:
    app, _ = window
    app._show_about()
    dialogs = [child for child in app.root.winfo_children() if isinstance(child, tk.Toplevel)]
    assert len(dialogs) == 1
    dialogs[0].destroy()


def test_a_broken_manifest_is_named_in_the_log(window, monkeypatch: pytest.MonkeyPatch) -> None:
    app, projects = window
    monkeypatch.setattr(gui, "discover_workspace", lambda _root: SimpleNamespace(projects=list(projects), errors=["DELTA: invalid manifest: invalid JSON"]))
    app._refresh(offline=True)
    assert "DELTA: invalid manifest" in app.activity_log.get("1.0", "end")
