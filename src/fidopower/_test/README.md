Testing
-------

From the repository root:

	python3.12 -m venv .venv
	. .venv/bin/activate
	python3 -m pip install --upgrade pip
	pip install -e . pytest
	pytest

Coverage (settings in `pyproject.toml` under `[tool.coverage.*]`):

	pip install pytest-cov
	pytest --cov --cov-report=term --cov-report=html   # report in htmlcov/

CI runs the tests with coverage; coverage is informational.

The tests need git on the `PATH` and no network or credentials. They take
about 10 seconds. `conftest.py` gives every test its own settings file
(`FIDOPOWER_SETTINGS`), default working folder (`ARRAS_PROJECTS`), and git
configuration (`GIT_CONFIG_GLOBAL`, with a test identity), all in a
temporary folder.

| File | Checks |
|---|---|
| `conftest.py` | isolation fixture; `git()` and `make_repo()` helpers |
| `test_workspace.py` | names, listing and sorting, hide/show, archive/extract, rename, delete, clone, commit, revert, attach/detach, pull, fetch, push, branch (with a local bare repository as remote) |
| `test_submodules.py` | add, find, updates, sync, remove, clone of a project with submodules |
| `test_catalog.py` | source parsing, folder catalogs, GitHub and GitLab listings with the REST reader replaced |
| `test_settings_launcher.py` | settings defaults and recent folders; `marimo run` server start, reuse, and stop |
| `test_app.py` | the main page notebook runs as a script; CLI options |
