"""FIDOpower tool environment for Arras Energy

Syntax
------

    fidopower [-h] [-f FOLDER] [-p PORT] [--host HOST] [--headless] [--edit] [-V] [-d] [-w]

Optional arguments
------------------

  - `-d|--debug`: enable debug logging and traceback on exceptions

  - `--edit`: open the main page in marimo edit mode (for development; the
    Exit button does not stop the server)

  - `-f|--folder FOLDER`: working folder (default: the last one used, or
    `$ARRAS_PROJECTS`, or `~/arras-projects`)

  - `-h|--help`: show this help message and exit

  - `--headless`: do not open a browser

  - `--host HOST`: host address to listen on (default `127.0.0.1`)

  - `-p|--port PORT`: port of the main page (default 8090)

  - `-V|--version`: print the version and exit

  - `-w|--warning`: enable warning messages from python

Description
-----------

FIDOpower gives users of Arras Energy an environment in which to get, run,
and modify the tools used with `arras` and its modules. The tools are
marimo notebooks run in the `arras` environment, so they have access to
every library and module installed there.

The `fidopower` command serves the main page, itself a marimo notebook
(`fidopower/app.py`), and opens it in a browser. The page has:

  1. **Top bar.** The brand (a popup with the name, version, copyright, and
     disclaimers), the working folder selector (recent folders, or another
     folder entered by the user), the selected project, and Exit, on one row
     across the full width of the window. Exit asks for confirmation, names
     the projects with uncommitted changes (unsaved data), stops the server
     and every marimo server started from the page, and closes the window
     once the server has exited.

  2. **Projects tab.** The git repositories of the working folder with their
     size and last change time, sortable by each, with Hide, Archive,
     Rename, and Delete buttons; the archived projects with Extract, Rename,
     and Delete buttons; and New, Show, Clone, Commit, Revert, and a Remote
     menu (Attach, Detach, Pull, Fetch, Push, Branch). Clicking a project
     name selects it; Commit, Revert, and Remote act on the selected project.
     See `fidopower.workspace`.

  3. **Libraries, Data, and Analytics tabs.** The repositories whose names
     start with `library-`, `data-`, and `analytics-` in a folder or a
     GitHub or GitLab organization (default
     `https://github.com/arras-energy`), each with a checkbox that adds it
     to or removes it from the selected project as a git submodule, and
     Sync (enabled when the submodule's remote has newer commits), Run and
     Edit (`marimo run` and `marimo edit` on the submodule folder), and
     Delete buttons. See `fidopower.catalog`, `fidopower.submodules`, and
     `fidopower.launcher`.

The page reads and changes only the working folder, the user settings file
(`fidopower.settings`), and the remote repositories the user acts on.

What is not promised
--------------------

  - Exit closes the browser window only when the browser allows a script to
    close it: a window opened by `fidopower` (one history entry) or by a
    script. Otherwise the page says that the server has stopped, and the
    window can be closed by hand.

  - Remote actions need credentials already set up for git (credential
    helper or SSH agent); git is never allowed to prompt for a password, so
    an action that needs one fails with git's message.

  - Repository lists from GitHub use the unauthenticated REST API (60
    requests per hour) unless `GITHUB_TOKEN` is set.

  - Run and Edit start servers on `127.0.0.1` only; the page must run on the
    same computer as the browser for those links to work.

```mermaid
flowchart LR
    user([Browser]) <--> page[app.py main page]
    page --> ws[Workspace: projects and archives]
    page --> cat[catalog.find: library-, data-, analytics-]
    page --> subs[Submodules of the selected project]
    page --> run[launcher: marimo run / edit]
    ws --> git[(git)]
    subs --> git
    cat --> api[(folder, GitHub, GitLab)]
```
"""

try:
    import importlib.metadata
    __version__ = importlib.metadata.version("fidopower")
except Exception: # pylint: disable=broad-exception-caught
    __version__ = "dev"

from fidopower.workspace import Workspace, WorkspaceError
from fidopower.submodules import Submodules
from fidopower.catalog import Repository, CatalogError, find
from fidopower._git import GitError
from fidopower.cli import main
