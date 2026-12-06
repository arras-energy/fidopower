# MANIFEST

Map of the `arras-energy/fidopower` repository. Every tracked file is
covered by one row or glob below; check with `python .github/check_manifest.py`.
Update this file in the same PR that adds, moves, or deletes a file.

## Start here

1. `CLAUDE.md` — conventions and working rules
2. `README.md` — specification of the main page
3. `DESIGN.md` — decisions and open questions
4. `src/fidopower/__init__.py` — package docs and public API
5. `src/fidopower/app.py` — the main page

## Task index

- Change the page layout or a dialog: `src/fidopower/app.py`, styles in `src/fidopower/fidopower.css`
- Change a project action: `src/fidopower/workspace.py`; test in `src/fidopower/_test/test_workspace.py`
- Change submodule handling (checkbox, Sync, Delete): `src/fidopower/submodules.py`
- Add a catalog source type or a repository kind: `src/fidopower/catalog.py` (`KINDS`, `parse_source`)
- Change Run/Edit: `src/fidopower/launcher.py`
- Add a CLI option: `src/fidopower/cli.py`, Syntax section of `src/fidopower/__init__.py`, `README.md` Usage
- Release: `pyproject.toml` version; see the eudoxys-package skill checklist

## Package

| Path | Purpose | Notes |
|---|---|---|
| `src/fidopower/__init__.py` | package docs, re-exports | |
| `src/fidopower/cli.py` | CLI `main()`, serves the page | entry point `fidopower`; tested by `_test/test_app.py` |
| `src/fidopower/app.py` | main page | marimo notebook; tested (script run) by `_test/test_app.py` |
| `src/fidopower/fidopower.css` | main page styles | package data |
| `src/fidopower/workspace.py` | projects, archives, git actions | tested by `_test/test_workspace.py` |
| `src/fidopower/submodules.py` | project submodules | tested by `_test/test_submodules.py` |
| `src/fidopower/catalog.py` | repository lists by prefix | tested by `_test/test_catalog.py` |
| `src/fidopower/launcher.py` | marimo run/edit servers | tested by `_test/test_settings_launcher.py` |
| `src/fidopower/settings.py` | user settings | tested by `_test/test_settings_launcher.py` |
| `src/fidopower/_git.py` | git runner, `GitError` | private |

## Tests

| Path | Purpose | Notes |
|---|---|---|
| `src/fidopower/_test/README.md` | how to run tests, what each file checks | |
| `src/fidopower/_test/conftest.py` | isolation fixture, git helpers | |
| `src/fidopower/_test/test_*.py` | tests | fast, no network |

## Repository

| Path | Purpose | Notes |
|---|---|---|
| `README.md` | overview, usage, specification | |
| `CLAUDE.md` | assistant guidance | |
| `DESIGN.md` | decisions, open questions | |
| `MANIFEST.md` | this file | |
| `CONTRIBUTING.md` | contributor guide | approved-issue rule |
| `TODO.md` | roadmap | |
| `pyproject.toml` | packaging | version here |
| `requirements.txt` | dependencies | |
| `LICENSE` | MIT | |
| `.gitignore` | | GitHub Python template |
| `.gitattributes` | | |
| `.github/workflows/*.yaml` | CI: tests, approved-issue check, issue assignment | |
| `.github/check_manifest.py` | checks this file | |

## Don't read

`.venv/`, `htmlcov/`, `**/__marimo__/` session files.
