"""FIDOpower main page (marimo notebook)

Run with `fidopower` (see `fidopower.cli`), or for development with
`marimo edit src/fidopower/app.py`.
"""

import marimo

__generated_with = "0.26.1"
app = marimo.App(width="full", app_title="FIDOpower", css_file="fidopower.css")


@app.cell(hide_code=True)
def _():
    import os
    import signal
    import threading
    import webbrowser
    import html as htmllib
    import marimo as mo
    import fidopower
    from fidopower import settings, launcher
    from fidopower.workspace import Workspace, WorkspaceError
    from fidopower.submodules import Submodules
    from fidopower.catalog import KINDS, DEFAULT_SOURCE, CatalogError, find
    from fidopower._git import GitError
    return (
        CatalogError,
        DEFAULT_SOURCE,
        GitError,
        KINDS,
        Submodules,
        Workspace,
        WorkspaceError,
        find,
        fidopower,
        htmllib,
        launcher,
        mo,
        os,
        settings,
        signal,
        threading,
        webbrowser,
    )


@app.cell(hide_code=True)
def _(mo, settings):
    # page state
    # (allow_self_loops: the buttons that change these are defined in the cells that show them)
    _saved = settings.load()
    _loop = dict(allow_self_loops=True)
    get_folder, set_folder = mo.state(_saved["folder"], **_loop)
    get_recent, set_recent = mo.state(_saved["recent"], **_loop)
    get_sources, set_sources = mo.state(_saved["sources"], **_loop)
    get_selected, set_selected = mo.state(None, **_loop)  # selected project name
    get_pending, set_pending = mo.state(None, **_loop)  # dialog awaiting input: dict(kind=...)
    get_notice, set_notice = mo.state(None, **_loop)  # (callout kind, markdown text)
    get_version, set_version = mo.state(0, **_loop)  # bumped after every action
    get_sort, set_sort = mo.state({"projects": ("name", False), "archives": ("name", False)}, **_loop)
    get_tab, set_tab = mo.state("Projects")
    get_stopped, set_stopped = mo.state(False, **_loop)
    catalog_cache = {}  # (kind, source) -> list[Repository] or error text
    updates_cache = {}  # (project path, submodule) -> commits behind, or error text
    return (
        catalog_cache,
        get_folder,
        get_notice,
        get_pending,
        get_recent,
        get_selected,
        get_sort,
        get_sources,
        get_stopped,
        get_tab,
        get_version,
        set_folder,
        set_notice,
        set_pending,
        set_recent,
        set_selected,
        set_sort,
        set_sources,
        set_stopped,
        set_tab,
        set_version,
        updates_cache,
    )


@app.cell(hide_code=True)
def _(
    CatalogError,
    GitError,
    Workspace,
    WorkspaceError,
    get_folder,
    htmllib,
    set_notice,
    set_pending,
    set_version,
):
    def workspace():
        """Workspace of the current working folder"""
        return Workspace(get_folder())

    def refresh():
        set_version(lambda v: v + 1)

    def act(fn, *args, ok=None, close=True, **kwargs):
        """Run an action, report its outcome, and refresh the page

        Returns the action's result (`True` when it returns `None`), or `None` when it failed.
        """
        try:
            result = fn(*args, **kwargs)
        except (WorkspaceError, GitError, CatalogError, OSError, ValueError) as err:
            set_notice(("danger", str(err)))
            refresh()
            return None
        if ok:
            set_notice(("success", ok(result) if callable(ok) else ok))
        else:
            set_notice(None)
        if close:
            set_pending(None)
        refresh()
        return True if result is None else result

    def ask(kind, **details):
        """Open the dialog `kind`"""
        set_notice(None)
        set_pending(dict(kind=kind, **details))

    def fmt_size(size):
        for unit in ("B", "kB", "MB", "GB"):
            if size < 1000 or unit == "GB":
                return f"{size:.0f} {unit}" if unit == "B" else f"{size:.1f} {unit}"
            size /= 1000
        return f"{size:.1f} TB"

    def fmt_date(when):
        return when.astimezone().strftime("%Y-%m-%d %H:%M")

    def esc(text):
        return htmllib.escape(str(text))
    return act, ask, esc, fmt_date, fmt_size, refresh, workspace


@app.cell(hide_code=True)
def _(
    ask,
    esc,
    fidopower,
    get_folder,
    get_recent,
    get_selected,
    get_stopped,
    mo,
    os,
    set_folder,
    set_notice,
    set_recent,
    set_selected,
    settings,
):
    # top bar: brand popup, working folder selector, exit
    def _use_folder(folder):
        if not folder:
            return
        folder = os.path.abspath(os.path.expanduser(folder.strip()))
        if os.path.exists(folder) and not os.path.isdir(folder):
            set_notice(("danger", f"{folder} is not a folder"))
            return
        folder = settings.use_folder(folder)
        set_recent(settings.load()["recent"])
        set_selected(None)
        set_notice(None)
        set_folder(folder)

    _recent = get_recent()
    if get_folder() not in _recent:
        _recent = [get_folder()] + _recent
    folder_select = mo.ui.dropdown(
        options=_recent, value=get_folder(), on_change=_use_folder, searchable=True,
    )
    folder_entry = mo.ui.text(
        placeholder="other folder…", on_change=_use_folder,
    )
    exit_button = mo.ui.button(
        label="Exit", kind="danger", on_click=lambda _: ask("exit"),
        disabled=get_stopped(), tooltip="Close FIDOpower and stop its server",
    )

    try:
        import importlib.metadata as _md
        _arras = _md.version("arras")
    except Exception:  # pylint: disable=broad-exception-caught
        _arras = "not installed"
    _brand = mo.Html(f"""
<details class="fp-brand">
<summary><span class="fp-mark">FIDO</span>power</summary>
<div class="fp-popup">
<h3>FIDOpower</h3>
<p>Version {esc(fidopower.__version__)} &middot; arras {esc(_arras)}</p>
<p>Copyright &copy; 2026 Arras. Released under the MIT License.</p>
<p class="fp-small">FIDOpower is a tool environment for Arras Energy. The software
is provided "as is", without warranty of any kind, express or implied, including
but not limited to the warranties of merchantability, fitness for a particular
purpose and noninfringement. In no event shall the authors or copyright holders be
liable for any claim, damages or other liability arising from, out of or in
connection with the software or its use. Results obtained with FIDOpower tools
are the responsibility of their users.</p>
<p class="fp-small">Click the brand again to close.</p>
</div>
</details>""")
    _project = get_selected()
    _crumb = mo.Html(
        f'<span class="fp-crumb">{esc(_project)}</span>' if _project
        else '<span class="fp-crumb fp-muted">no project selected</span>'
    )
    topbar = mo.Html(
        f'<div class="fp-topbar">{_brand}<span class="fp-label">Working folder</span>'
        f'<span class="fp-fixed">{folder_select}</span>'
        f'<span class="fp-shrink fp-entry">{folder_entry}</span>{_crumb}'
        f'<span class="fp-spacer"></span><span class="fp-fixed">{exit_button}</span></div>'
    )
    return exit_button, folder_entry, folder_select, topbar


@app.cell(hide_code=True)
def _(
    act,
    get_notice,
    get_pending,
    get_selected,
    get_stopped,
    launcher,
    mo,
    os,
    set_notice,
    set_pending,
    set_selected,
    set_stopped,
    signal,
    threading,
    workspace,
):
    # dialogs and confirmations, and the notice line
    _pending = get_pending()
    _ws = workspace()
    _project = get_selected()

    def _cancel(_=None):
        set_pending(None)

    cancel_button = mo.ui.button(label="Cancel", on_click=_cancel)

    def _confirm(title, text, action, label="Yes", kind="danger"):
        yes = mo.ui.button(label=label, kind=kind, on_click=lambda _: action())
        return yes, mo.callout(
            mo.vstack([mo.md(f"**{title}**"), mo.md(text), mo.hstack([yes, cancel_button], justify="start")]),
            kind="warn",
        )

    def _form(title, fields, submit, label="OK"):
        layout = mo.md("\n\n".join("{" + key + "}" for key in fields))
        form = layout.batch(**fields).form(
            submit_button_label=label, bordered=False,
            on_change=lambda value: value is not None and submit(value),
        )
        return form, mo.callout(
            mo.vstack([mo.md(f"**{title}**"), form, mo.hstack([cancel_button], justify="end")]),
            kind="info",
        )

    def _shutdown():
        launcher.stop_all()
        set_pending(None)
        set_stopped(True)
        _pid = os.environ.get("FIDOPOWER_SERVER_PID")
        if _pid:
            threading.Timer(1.0, os.kill, args=(int(_pid), signal.SIGTERM)).start()
        else:
            set_notice(("warn", "This page was not started with the `fidopower` command: "
                "stop the marimo server from where it was started."))

    dialog_element = None
    _view = None
    _kind = _pending["kind"] if _pending else None
    if _kind == "new":
        dialog_element, _view = _form(
            "New project", {"name": mo.ui.text(label="Project name")},
            lambda v: act(_ws.new, v["name"].strip(), ok=f"Created project '{v['name'].strip()}'."),
            label="Create",
        )
    elif _kind == "show":
        _hidden = _ws.hidden()
        if _hidden:
            dialog_element, _view = _form(
                "Show hidden projects",
                {"names": mo.ui.multiselect(options=_hidden, label="Projects to show")},
                lambda v: act(_ws.show, list(v["names"]), ok="Projects shown."),
                label="Show",
            )
        else:
            _view = mo.callout(mo.hstack([mo.md("There are no hidden projects."), cancel_button]), kind="info")
    elif _kind == "clone":
        dialog_element, _view = _form(
            "Clone a project",
            {
                "source": mo.ui.text(label="Folder or GitHub/GitLab URL", full_width=True),
                "name": mo.ui.text(label="Project name (optional)"),
            },
            lambda v: act(_ws.clone, v["source"], v["name"].strip() or None,
                ok=lambda name: f"Cloned into project '{name}'."),
            label="Clone",
        )
    elif _kind == "rename":
        _old = _pending["name"]
        _what = "archived project" if _pending["archived"] else "project"
        def _rename(v, _old=_old, _archived=_pending["archived"]):
            _new = v["name"].strip()
            if act(_ws.rename, _old, _new, archived=_archived, ok=f"Renamed '{_old}' to '{_new}'.") is not None:
                if not _archived and get_selected() == _old:
                    set_selected(_new)
        dialog_element, _view = _form(
            f"Rename {_what} '{_old}'", {"name": mo.ui.text(value=_old, label="New name")},
            _rename, label="Rename",
        )
    elif _kind == "delete":
        _name = _pending["name"]
        _archived = _pending["archived"]
        def _delete(_name=_name, _archived=_archived):
            act(_ws.delete, _name, archived=_archived, ok=f"Deleted '{_name}'.")
            if not _archived and get_selected() == _name:
                set_selected(None)
        _changes = [] if _archived else _ws.status(_name)
        dialog_element, _view = _confirm(
            f"Delete {'archived project' if _archived else 'project'} '{_name}'?",
            "This cannot be undone."
            + (f" The project has **{len(_changes)} uncommitted change(s)**." if _changes else ""),
            _delete, label="Delete",
        )
    elif _kind == "commit" and _project:
        _changes = _ws.status(_project)
        dialog_element, _view = _form(
            f"Commit changes to '{_project}' ({len(_changes)} changed file(s))",
            {
                "summary": mo.ui.text(label="Summary", full_width=True),
                "description": mo.ui.text_area(label="Description", full_width=True, rows=4),
            },
            lambda v: act(_ws.commit, _project, v["summary"], v["description"],
                ok=lambda sha: f"Committed {sha[:7]} to '{_project}'."),
            label="Commit",
        )
    elif _kind == "revert" and _project:
        _last = (_ws.log(_project, 1) or ["(none)"])[0]
        dialog_element, _view = _confirm(
            f"Revert the most recent commit of '{_project}'?",
            f"A new commit will undo `{_last}`.",
            lambda: act(_ws.revert, _project, ok=lambda sha: f"Reverted; new commit {sha[:7]}."),
            label="Revert", kind="warn",
        )
    elif _kind == "attach" and _project:
        dialog_element, _view = _form(
            f"Attach a remote repository to '{_project}'",
            {"url": mo.ui.text(label="Remote repository URL", full_width=True)},
            lambda v: act(_ws.attach, _project, v["url"], ok="Remote attached."),
            label="Attach",
        )
    elif _kind == "detach" and _project:
        dialog_element, _view = _confirm(
            f"Detach the remote repository from '{_project}'?",
            f"The project will no longer pull from or push to `{_ws.remote(_project)}`. "
            "Nothing is deleted from the remote repository.",
            lambda: act(_ws.detach, _project, ok="Remote detached."),
            label="Detach",
        )
    elif _kind == "branch" and _project:
        _current, _local, _remote = _ws.branches(_project)
        _choices = sorted(set(_local) | set(_remote))
        def _branch(v):
            _name = (v["new"] or "").strip() or v["existing"]
            if not _name:
                set_notice(("danger", "Select a branch or enter a new branch name."))
                return
            act(_ws.branch, _project, _name,
                ok=lambda created: f"{'Created' if created else 'Selected'} branch '{_name}'.")
        dialog_element, _view = _form(
            f"Branch of '{_project}' (current: {_current or 'detached'})",
            {
                "existing": mo.ui.dropdown(options=_choices, value=_current if _current in _choices else None,
                    label="Select a branch"),
                "new": mo.ui.text(label="or create a branch"),
            },
            _branch, label="Select",
        )
    elif _kind == "subdelete" and _project:
        _path = _pending["path"]
        dialog_element, _view = _confirm(
            f"Delete submodule '{_path}' from '{_project}'?",
            "The submodule folder and its entry in `.gitmodules` are removed. "
            "Commit the project afterwards to record the change.",
            lambda: act(_pending["subs"].remove, _path, ok=f"Deleted submodule '{_path}'."),
            label="Delete",
        )
    elif _kind == "exit":
        _unsaved = _ws.unsaved()
        _running = launcher.running()
        _text = "The FIDOpower server will stop and this page will no longer respond."
        if _unsaved:
            _text += " **Unsaved data:** uncommitted changes in " + ", ".join(f"`{x}`" for x in _unsaved) + "."
        if _running:
            _text += f" {len(_running)} marimo server(s) started from FIDOpower will also stop."
        dialog_element, _view = _confirm("Exit FIDOpower?", _text, _shutdown, label="Exit")

    _notice = get_notice()
    dismiss_button = mo.ui.button(label="×", on_click=lambda _: set_notice(None))
    if get_stopped():
        # Close the window once the server stops answering. Scripts in page output are
        # removed by marimo, but a srcdoc iframe runs them with the page's origin. Browsers
        # let a script close only a window opened by a script or with a single history
        # entry (as when `fidopower` opens it); otherwise the message stays.
        _closer = mo.iframe("""<script>
const page = window.top;
async function closeWhenStopped() {
  for (let i = 0; i < 120; i++) {
    try { await fetch(page.location.origin + "/?stopped=" + Date.now(), {cache: "no-store"}); }
    catch (err) { page.close(); return; }
    await new Promise(done => setTimeout(done, 500));
  }
}
closeWhenStopped();
</script>""", height="0px")
        dialog = mo.vstack([
            mo.callout(mo.md("**FIDOpower has stopped.** This window closes when the server has "
                "exited; if it stays open, you can close it."), kind="neutral"),
            _closer,
        ])
    else:
        dialog = mo.vstack([
            x for x in [
                mo.callout(mo.hstack([mo.md(_notice[1]), dismiss_button], justify="space-between"),
                    kind=_notice[0]) if _notice else None,
                _view,
            ] if x is not None
        ])
    return cancel_button, dialog, dialog_element, dismiss_button


@app.cell(hide_code=True)
def _(
    act,
    ask,
    esc,
    fmt_date,
    fmt_size,
    get_folder,
    get_selected,
    get_sort,
    get_version,
    mo,
    set_notice,
    set_selected,
    set_sort,
    workspace,
):
    # Projects tab
    get_version(), get_folder()  # refresh triggers
    _ws = workspace()
    _selected = get_selected()
    if _selected and not _ws.exists(_selected):
        _selected = None
    _sort = get_sort()

    def _sorter(table, column):
        def _click(_):
            _col, _rev = get_sort()[table]
            set_sort(lambda s: {**s, table: (column, not _rev if _col == column else False)})
        _col, _rev = _sort[table]
        _arrow = (" ▼" if _rev else " ▲") if _col == column else ""
        return mo.ui.button(label=column.capitalize() + _arrow, on_click=_click)

    def _select(name):
        def _click(_):
            set_notice(None)
            set_selected(None if get_selected() == name else name)
        return _click

    _projects = _ws.projects(sort=_sort["projects"][0], reverse=_sort["projects"][1])
    _archives = _ws.archives(sort=_sort["archives"][0], reverse=_sort["archives"][1])
    _has = bool(_selected)
    _remote = _ws.remote(_selected) if _has else None

    _elements = {
        "new": mo.ui.button(label="New", on_click=lambda _: ask("new")),
        "show": mo.ui.button(label="Show", on_click=lambda _: ask("show"),
            disabled=not _ws.hidden(), tooltip="Show hidden projects"),
        "clone": mo.ui.button(label="Clone", on_click=lambda _: ask("clone")),
        "commit": mo.ui.button(label="Commit", on_click=lambda _: ask("commit"), disabled=not _has),
        "revert": mo.ui.button(label="Revert", on_click=lambda _: ask("revert"), disabled=not _has,
            tooltip="Undo the most recent commit"),
        "attach": mo.ui.button(label="Attach", on_click=lambda _: ask("attach"),
            disabled=not _has or bool(_remote)),
        "detach": mo.ui.button(label="Detach", on_click=lambda _: ask("detach"), disabled=not _remote),
        "pull": mo.ui.button(label="Pull", disabled=not _remote,
            on_click=lambda _: act(_ws.pull, _selected, ok="Pulled updates.")),
        "fetch": mo.ui.button(label="Fetch", disabled=not _remote,
            on_click=lambda _: act(_ws.fetch, _selected, ok="Branch list updated.")),
        "push": mo.ui.button(label="Push", disabled=not _remote,
            on_click=lambda _: act(_ws.push, _selected, ok="Pushed.")),
        "branch": mo.ui.button(label="Branch", on_click=lambda _: ask("branch"), disabled=not _has),
        "p_name": _sorter("projects", "name"),
        "p_size": _sorter("projects", "size"),
        "p_changed": _sorter("projects", "changed"),
        "a_name": _sorter("archives", "name"),
        "a_size": _sorter("archives", "size"),
        "a_changed": _sorter("archives", "changed"),
    }
    for _p in _projects:
        _n = _p.name
        _elements[f"select:{_n}"] = mo.ui.button(label=("● " if _n == _selected else "") + _n,
            on_click=_select(_n), tooltip="Select this project")
        _elements[f"hide:{_n}"] = mo.ui.button(label="Hide",
            on_click=lambda _, n=_n: (act(_ws.hide, n, ok=f"'{n}' hidden."),
                set_selected(None) if get_selected() == n else None))
        _elements[f"archive:{_n}"] = mo.ui.button(label="Archive",
            on_click=lambda _, n=_n: (act(_ws.archive, n, ok=f"'{n}' archived."),
                set_selected(None) if get_selected() == n else None))
        _elements[f"rename:{_n}"] = mo.ui.button(label="Rename",
            on_click=lambda _, n=_n: ask("rename", name=n, archived=False))
        _elements[f"delete:{_n}"] = mo.ui.button(label="Delete", kind="danger",
            on_click=lambda _, n=_n: ask("delete", name=n, archived=False))
    for _a in _archives:
        _n = _a.name
        _elements[f"extract:{_n}"] = mo.ui.button(label="Extract",
            on_click=lambda _, n=_n: act(_ws.extract, n, ok=f"'{n}' extracted."))
        _elements[f"arename:{_n}"] = mo.ui.button(label="Rename",
            on_click=lambda _, n=_n: ask("rename", name=n, archived=True))
        _elements[f"adelete:{_n}"] = mo.ui.button(label="Delete", kind="danger",
            on_click=lambda _, n=_n: ask("delete", name=n, archived=True))
    projects_ui = mo.ui.dictionary(_elements)
    _e = projects_ui

    _remote_menu = (
        f'<details class="fp-menu"><summary>Remote ▾</summary><div class="fp-menu-items">'
        f'{_e["attach"]}{_e["detach"]}{_e["pull"]}{_e["fetch"]}{_e["push"]}{_e["branch"]}</div></details>'
    )
    _toolbar = (
        f'<div class="fp-toolbar">{_e["new"]}{_e["show"]}{_e["clone"]}'
        f'<span class="fp-sep"></span>{_e["commit"]}{_e["revert"]}{_remote_menu}'
        + (f'<span class="fp-muted">remote: <code>{esc(_remote)}</code></span>' if _remote
           else ('<span class="fp-muted">no remote attached</span>' if _has
                 else '<span class="fp-muted">select a project to commit, revert, or use a remote</span>'))
        + '</div>'
    )

    def _table(head, rows, empty):
        if not rows:
            return f'<p class="fp-muted">{empty}</p>'
        return (f'<table class="fp-table fp-items"><thead><tr>{head}<th></th></tr></thead><tbody>'
            + "".join(rows) + '</tbody></table>')

    _head = lambda p: (f'<th>{_e[p + "_name"]}</th><th class="fp-num">{_e[p + "_size"]}</th>'
        f'<th>{_e[p + "_changed"]}</th>')
    _rows = [
        f'<tr class="{"fp-sel" if p.name == _selected else ""}"><td>{_e["select:" + p.name]}</td>'
        f'<td class="fp-num">{fmt_size(p.size)}</td><td>{fmt_date(p.changed)}</td>'
        f'<td class="fp-actions">{_e["hide:" + p.name]}{_e["archive:" + p.name]}'
        f'{_e["rename:" + p.name]}{_e["delete:" + p.name]}</td></tr>'
        for p in _projects
    ]
    _arows = [
        f'<tr><td>{esc(a.name)}</td><td class="fp-num">{fmt_size(a.size)}</td><td>{fmt_date(a.changed)}</td>'
        f'<td class="fp-actions">{_e["extract:" + a.name]}{_e["arename:" + a.name]}{_e["adelete:" + a.name]}</td></tr>'
        for a in _archives
    ]
    _hidden = len(_ws.hidden())
    projects_view = mo.Html(
        _toolbar
        + "<h4>Projects</h4>"
        + _table(_head("p"), _rows, f"No projects in <code>{esc(_ws.folder)}</code>. "
            "Use New or Clone to add one.")
        + (f'<p class="fp-muted">{_hidden} hidden project(s); use Show to list them.</p>' if _hidden else "")
        + "<h4>Archived projects</h4>"
        + _table(_head("a"), _arows, "No archived projects.")
    )
    return projects_ui, projects_view


@app.cell(hide_code=True)
def _(
    CatalogError,
    DEFAULT_SOURCE,
    GitError,
    KINDS,
    Submodules,
    WorkspaceError,
    act,
    ask,
    catalog_cache,
    esc,
    find,
    get_selected,
    get_sources,
    launcher,
    mo,
    os,
    refresh,
    set_notice,
    set_sources,
    settings,
    updates_cache,
    webbrowser,
    workspace,
):
    # Libraries, Data and Analytics tabs (same layout, different name prefix)
    def catalog_tab(kind):
        """Elements (as a dictionary) and view of the tab of repository `kind`"""
        info = KINDS[kind]
        source = get_sources().get(kind) or DEFAULT_SOURCE
        ws = workspace()
        project = get_selected()
        if project and not ws.exists(project):
            project = None

        def set_source(value):
            value = (value or "").strip() or DEFAULT_SOURCE
            settings.set_source(kind, value)
            set_sources(lambda s: {**s, kind: value})

        def reload(_):
            catalog_cache.pop((kind, source), None)
            for key in [k for k in updates_cache if k[0] == (ws.path(project) if project else None)]:
                updates_cache.pop(key, None)
            refresh()

        key = (kind, source)
        if key not in catalog_cache:
            try:
                catalog_cache[key] = find(source, info["prefix"])
            except CatalogError as err:
                catalog_cache[key] = str(err)
        repos = catalog_cache[key]

        elements = {
            "source": mo.ui.text(value=source, full_width=True, on_change=set_source),
            "reload": mo.ui.button(label="Refresh", on_click=reload,
                tooltip="Read the repository list and check for updates again"),
        }
        if isinstance(repos, str):
            error = f'<p class="fp-error">{esc(repos)}</p>'
            return mo.ui.dictionary(elements), lambda e: mo.Html(
                f'<div class="fp-toolbar fp-source"><span class="fp-label">Repositories from</span>'
                f'<span class="fp-grow">{e["source"]}</span>{e["reload"]}</div>{error}')

        subs = Submodules(ws.path(project)) if project else None
        members = subs.list() if subs else {}
        rows = []
        for repo in repos:
            path = subs.find(repo.name, repo.url) if subs else None
            checked_out = bool(path) and os.path.exists(os.path.join(subs.project, path, ".git"))
            behind = 0
            tip = None
            if path and checked_out:
                ukey = (subs.project, path)
                if ukey not in updates_cache:
                    try:
                        updates_cache[ukey] = subs.updates(path)
                    except (GitError, WorkspaceError) as err:
                        updates_cache[ukey] = str(err)
                behind = updates_cache[ukey]
                if isinstance(behind, str):
                    tip, behind = f"Cannot check for updates: {behind}", 0
                else:
                    tip = f"{behind} update(s) available" if behind else "Up to date"

            def toggle(value, repo=repo, path=path):
                if value and not path:
                    act(subs.add, repo.url, repo.name, ok=f"Added '{repo.name}' to '{project}'.")
                elif not value and path:
                    ask("subdelete", path=path, subs=subs)
                    refresh()

            def sync(_, path=path):
                if act(subs.sync, path, ok=f"Synchronized '{path}'.") is not None:
                    updates_cache.pop((subs.project, path), None)

            def launch(mode, path=path):
                def _click(_):
                    try:
                        url = launcher.launch(mode, os.path.join(subs.project, path))
                    except (OSError, ValueError) as err:
                        set_notice(("danger", str(err)))
                        return
                    webbrowser.open(url, new=2)
                    set_notice(("success", f"marimo {mode} of `{path}` is at [{url.split('?')[0]}]({url})."))
                return _click

            n = repo.name
            elements[f"check:{n}"] = mo.ui.checkbox(value=bool(path), disabled=not project, on_change=toggle)
            elements[f"sync:{n}"] = mo.ui.button(label="Sync", on_click=sync, disabled=not behind,
                tooltip=tip or "Not a submodule of the selected project")
            elements[f"run:{n}"] = mo.ui.button(label="Run", on_click=launch("run"), disabled=not checked_out,
                tooltip="Open marimo run on the submodule folder")
            elements[f"edit:{n}"] = mo.ui.button(label="Edit", on_click=launch("edit"), disabled=not checked_out,
                tooltip="Open marimo edit on the submodule folder")
            elements[f"delete:{n}"] = mo.ui.button(label="Delete", kind="danger", disabled=not path,
                on_click=lambda _, path=path: ask("subdelete", path=path, subs=subs))
            rows.append((repo, path, behind))

        others = sorted(set(p for p in members if p.startswith(info["prefix"]))
            - set(p for _, p, _ in rows if p))

        def view(e):
            parts = [f'<div class="fp-toolbar fp-source"><span class="fp-label">Repositories from</span>'
                f'<span class="fp-grow">{e["source"]}</span>{e["reload"]}</div>']
            if not project:
                parts.append('<p class="fp-muted">Select a project in the Projects tab to add, '
                    'synchronize, run, edit, or delete these repositories.</p>')
            if not repos:
                parts.append(f'<p class="fp-muted">{esc(info["empty"])}</p>')
            else:
                body = "".join(
                    f'<tr><td>{e["check:" + r.name]}</td><td><b>{esc(r.name)}</b>'
                    f'<div class="fp-muted fp-small">{esc(r.description)}</div></td>'
                    f'<td class="fp-actions">{e["sync:" + r.name]}{e["run:" + r.name]}'
                    f'{e["edit:" + r.name]}{e["delete:" + r.name]}</td></tr>'
                    for r, _, _ in rows
                )
                parts.append('<table class="fp-table"><thead><tr><th title="Submodule of the selected project">'
                    'In project</th><th>Repository</th><th></th></tr></thead><tbody>' + body + "</tbody></table>")
            if others:
                parts.append('<p class="fp-muted">Submodules of this project not found in this source: '
                    + ", ".join(f"<code>{esc(x)}</code>" for x in others) + "</p>")
            return mo.Html("".join(parts))

        return mo.ui.dictionary(elements), view
    return (catalog_tab,)


@app.cell(hide_code=True)
def _(catalog_tab, get_folder, get_selected, get_sources, get_version):
    get_version(), get_folder(), get_selected(), get_sources()  # refresh triggers
    library_ui, _view = catalog_tab("library")
    library_view = _view(library_ui)
    return library_ui, library_view


@app.cell(hide_code=True)
def _(catalog_tab, get_folder, get_selected, get_sources, get_version):
    get_version(), get_folder(), get_selected(), get_sources()  # refresh triggers
    data_ui, _view = catalog_tab("data")
    data_view = _view(data_ui)
    return data_ui, data_view


@app.cell(hide_code=True)
def _(catalog_tab, get_folder, get_selected, get_sources, get_version):
    get_version(), get_folder(), get_selected(), get_sources()  # refresh triggers
    analytics_ui, _view = catalog_tab("analytics")
    analytics_view = _view(analytics_ui)
    return analytics_ui, analytics_view


@app.cell(hide_code=True)
def _(
    analytics_view,
    data_view,
    dialog,
    get_stopped,
    get_tab,
    library_view,
    mo,
    projects_view,
    set_tab,
    topbar,
):
    # page layout: top bar, notices and dialogs, tab bar
    tabbar = None
    if get_stopped():
        page = mo.vstack([topbar, mo.vstack([dialog]).style(padding="0 14px")])
    else:
        tabbar = mo.ui.tabs(
            {
                "Projects": projects_view,
                "Libraries": library_view,
                "Data": data_view,
                "Analytics": analytics_view,
            },
            value=get_tab(),
            on_change=set_tab,
        )
        page = mo.vstack([topbar, mo.vstack([dialog, tabbar]).style(padding="0 14px")])
    page
    return page, tabbar


if __name__ == "__main__":
    app.run()
