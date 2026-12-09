# CLAUDE.md

Guidance for Claude when working in the `arras-energy/fidopower` repository.
General package conventions are in the `eudoxys-package` skill
(https://github.com/eudoxys/claude); this file records only what is
specific to FIDOpower.

## What this is

FIDOpower is the Arras Energy tool environment: a marimo notebook page
(`src/fidopower/app.py`) served by the `fidopower` command, with a Projects
tab (git repositories in a working folder) and Libraries, Data, and
Analytics tabs (`library-*`, `data-*`, `analytics-*` repositories added to
the selected project as git submodules). Python 3.12, pre-alpha.

- Specification: `README.md` (sections from "Main page" on)
- Maintainer: David P. Chassin <dchassin@eudoxys.com>
- CLI entry point: `fidopower` -> `fidopower.cli:main`

## Where things are

- `MANIFEST.md`: map of every file, a task index, and what not to read.
  Read it first instead of listing folders.
- `DESIGN.md`: numbered decisions and open questions. Follow its decisions;
  ask before departing from one.

Depends on `marimo` (page, tools, and uvicorn) and `arras` (the
environment the tools run in; not imported by the code except for its
version in the brand popup).

## Core conventions

- Every git call goes through `fidopower._git.run()`; it raises `GitError`
  with git's message. `check=False` returns `""` on failure.
- User mistakes (bad name, name in use, missing project, nothing to commit)
  raise `WorkspaceError`; source problems raise `CatalogError`. The page
  shows the message of these, of `GitError`, `OSError`, and `ValueError`.
- The page keeps its state in `mo.state` objects created with
  `allow_self_loops=True`, because the buttons that change the state are
  defined in the cells that display it. Cells re-run when they *reference*
  a getter: a cell that depends on the folder or selection must name
  `get_folder`/`get_selected` itself, not only call a helper that reads it.
- Row buttons are kept in one `mo.ui.dictionary` per cell (`projects_ui`,
  `library_ui`, ...) and placed in HTML tables by f-string interpolation.
- Local folders are allowed as submodule sources (`protocol.file.allow=always`
  on those commands only).

## Build, test

```bash
python3.12 -m venv .venv && . .venv/bin/activate
pip install --upgrade pip && pip install -e . pytest pytest-cov
pytest              # about 10 s; local git repositories only, no network
pytest --cov
fidopower --edit    # edit app.py in marimo
python .github/check_manifest.py
```

The tests do not drive a browser. After changing `app.py`, check the page
by hand (or with Playwright): create, select, archive, commit, attach a
bare repository and push, add a submodule from a local folder, Run, Delete,
Exit.

## Known rough edges (don't "fix" silently; mention or ask)

- The Remote menu (`<details>`) stays open after an action because marimo
  keeps the element's DOM state across re-renders.
- Exit closes the window only when the browser allows it (a window opened
  by `fidopower`, with one history entry); otherwise the page shows
  "FIDOpower has stopped". The close script runs in a `srcdoc` iframe
  because marimo removes scripts and inline handlers from page output.
- `fidopower.css` reaches into marimo's page by its class names (`#App`
  padding, `.output-area`, the fixed `top-0 right-0` app menu) to fill the
  window and hide the "…" menu; a marimo upgrade can change these.
- Labels of marimo inputs are in shadow roots that page CSS cannot style,
  so the top bar and the catalog tabs put their labels in plain spans.
- Run and Edit servers listen on `127.0.0.1`: they work only when the
  browser runs on the same computer as FIDOpower.
- In `fidopower --edit`, Exit cannot stop the marimo edit server.
- GitHub listings are unauthenticated unless `GITHUB_TOKEN` is set (60
  requests per hour).
- The open questions in `DESIGN.md`.

## Working rules

- Never commit test working folders, archives, or `__marimo__/` session files.
- When a public function, column, or behavior changes, update its
  docstring example, the package docstring, `README.md` usage, and
  `DESIGN.md`.
- Update `MANIFEST.md` when adding, moving, or deleting files.
