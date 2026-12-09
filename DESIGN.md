# arras-energy/fidopower — application design (draft 1)

Status: initial implementation, 2026-12-06 (arras-energy/fidopower#1); full-window layout and closing on Exit, 2026-12-09; decisions below await the maintainer's review.

## Purpose

FIDOpower is the environment in which Arras Energy users get, run, and
modify the tools used with `arras` and its modules. The tools are marimo
notebooks kept in git repositories: libraries (`library-*`), data
(`data-*`), and analytics (`analytics-*`). Users gather them into projects,
which are git repositories in a working folder, as git submodules.

`README.md` is the specification of the main page. This file records the
choices made where the specification leaves room, and what is planned.

Out of scope: editing models (that is `arras --edit`, see the `arras`
repository's `DESIGN.md` group 16) and the content of the tools themselves.

## Decisions settled

| # | Decision |
|---|---|
| 1 | The main page is a marimo notebook (`src/fidopower/app.py`), like the tools; the logic lives in plain modules (`workspace`, `submodules`, `catalog`, `launcher`, `settings`) that are tested without a browser. |
| 2 | `fidopower` serves the page in marimo run mode in its own process (`marimo.create_asgi_app` and uvicorn) on `127.0.0.1:8090` with a random access token. The page's Exit button sends SIGTERM to that process (`FIDOPOWER_SERVER_PID`). `fidopower --edit` opens the notebook in marimo edit mode for development. |
| 3 | A project is a subfolder of the working folder that is a git repository (has `.git`). Other subfolders and names starting with `.` are ignored. |
| 4 | Workspace state is kept in the working folder in `.fidopower/`: `workspace.json` (hidden projects) and `archives/NAME.tar.gz` (archived projects). Archiving writes the archive and then removes the project folder; extracting restores the folder and removes the archive. |
| 5 | User settings (current and recent working folders, the source of each catalog tab) are in `~/.fidopower/settings.json` (`FIDOPOWER_SETTINGS` overrides). The default working folder is the `arras` projects folder: `$ARRAS_PROJECTS` or `~/arras-projects`. |
| 6 | Commit, Revert, and Remote act on the **selected project**; a project is selected by clicking its name, and the selection is shown in the top bar. The Libraries, Data, and Analytics tabs list repositories without a selection but their controls are disabled until a project is selected. |
| 7 | Revert adds a commit that undoes the most recent commit (`git revert HEAD`), so it is safe after a push. It is refused when the project has uncommitted changes. |
| 8 | Commit stages every change (`git add -A`) and commits with the summary as the first line and the description as the body. |
| 9 | Remote actions use the remote `origin`. Pull merges (no rebase) and sets the upstream when none is set; Push pushes the current branch and sets its upstream; Fetch prunes deleted branches; Branch selects a local branch, else checks out a branch of `origin` as a tracking branch, else creates the branch. Git never prompts for credentials (`GIT_TERMINAL_PROMPT=0`). |
| 10 | Clone accepts a local folder or a GitHub or GitLab URL (`https`, `ssh://git@`, `git@host:`), clones with submodules, and names the project after the repository unless a name is given. |
| 11 | "Unsaved data" in the Exit confirmation means uncommitted changes in any project of the working folder, hidden ones included. |
| 12 | Catalog sources are a folder (its git repositories), a GitHub organization or user (REST API, `GITHUB_TOKEN` optional), or a GitLab group or user (REST API v4, `GITLAB_TOKEN` optional). Archived repositories are left out. Lists are cached per tab and source until Refresh. |
| 13 | A catalog repository is added as a submodule in a folder of the same name at the top of the project. Its checkbox adds the submodule when checked; unchecking asks for the same confirmation as Delete. Additions, syncs, and deletions are left uncommitted for the user to commit. |
| 14 | Sync is enabled when the submodule's remote branch (`@{upstream}`, else `origin/HEAD`) has commits that the checked-out submodule commit lacks; Sync runs `git submodule update --remote`. Update checks fetch from the remote when the tab is shown and are cached until Refresh. |
| 15 | Run and Edit start `marimo run FOLDER` and `marimo edit FOLDER` on the submodule folder as separate servers on `127.0.0.1` with random tokens, one per mode and folder, and open them in a new browser tab. Exit stops them. |
| 16 | Dialogs (New, Show, Clone, Rename, Commit, Attach, Branch) and confirmations (Delete, Revert, Detach, submodule Delete, Exit) appear between the top bar and the tab bar; messages from git are shown there too. |
| 17 | Look follows the `arras` editor (dark top bar, accent color `#1f6f5c`), in `src/fidopower/fidopower.css`. The brand popup is an HTML `<details>` element (marimo has no modal). The page fills the window: marimo's run-mode padding and its "…" app menu are removed by CSS (revised 2026-12-09). |
| 18 | The top bar stays on one row: the "other folder" field and the project name shrink so Exit stays at the right. After Exit, the page polls the server and closes the window when the server stops answering; a browser that refuses (window not opened by `fidopower` or a script) leaves the "stopped" message (2026-12-09). |

## Conventions inherited

From `arras` and the eudoxys-package skill: `src/` layout; Python
`== 3.12.*`; dependencies read from `requirements.txt`; version read at run
time; CLI with `-d|--debug` and `-w|--warning`; pytest in
`src/fidopower/_test/`; coverage informational; `MANIFEST.md` checked in CI;
approved-issue and issue-assignment workflows.

## Module layout

```
src/fidopower/
  __init__.py      package docs, re-exports (Workspace, Submodules, find, main)
  cli.py           main(): serves app.py (decision 2)
  app.py           the main page (marimo notebook)
  fidopower.css    styles of the main page
  workspace.py     Workspace(folder): projects, archives, git actions
  submodules.py    Submodules(project): add, remove, updates, sync
  catalog.py       find(source, prefix): library-, data-, analytics- repositories
  launcher.py      launch(mode, folder): marimo run/edit servers
  settings.py      load(), use_folder(), set_source()
  _git.py          run(*args): the one git runner
# planned
  (none yet)
```

## Open questions

1. Should submodules go into subfolders by kind (`libraries/`, `data/`,
   `analytics/`) instead of the top of the project? (Decision 13 uses the
   top so that the folder name is the repository name.)
2. Should Revert remove an unpushed commit (`git reset --soft HEAD~1`)
   instead of adding a revert commit? (Decision 7.)
3. Should the working folder default to `~/arras-projects` (shared with
   `arras --edit`, whose projects are not git repositories) or to a folder
   of FIDOpower's own?
4. Should projects created with New get the `arras` project layout
   (`models/ data/ runs/ outputs/`, `arras-project.json`)?
