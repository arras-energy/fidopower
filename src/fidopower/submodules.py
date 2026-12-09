"""Library, data and analytics repositories as submodules of a project

`Submodules` manages the git submodules of one project: the checkboxes and
the Sync and Delete buttons of the Libraries, Data and Analytics tabs.
A repository is added at the top of the project, in a folder named for the
repository (e.g. `library-weather/`).

Examples
--------

    >>> from fidopower import Workspace, Submodules
    >>> ws = Workspace("/tmp/ex/projects")
    >>> subs = Submodules(ws.path("demo"))
    >>> subs.add("/tmp/ex/src/library-weather")
    'library-weather'
    >>> subs.list()
    {'library-weather': '/tmp/ex/src/library-weather'}
    >>> subs.updates("library-weather")
    0

Caveats
-------

  - Adding, syncing, or deleting a submodule changes the project's
    `.gitmodules` file and the recorded submodule commit; these changes are
    left for the user to commit with the Projects tab's Commit button.

  - Local folders are accepted as submodule sources: git's
    `protocol.file.allow` is set to `always` for these commands only.
"""

import os
import re
import logging

from fidopower import _git
from fidopower.workspace import WorkspaceError, _rmtree

_logger = logging.getLogger(__file__)

_FILE_OK = ("-c","protocol.file.allow=always")

def _same_url(a:str,b:str) -> bool:
    """@private Compare repository URLs ignoring `.git`, trailing `/`, and case of the host"""
    def norm(x):
        x = x.strip().rstrip("/").removesuffix(".git")
        return x.lower() if re.match(r"^https?://",x) else os.path.abspath(os.path.expanduser(x))
    return norm(a) == norm(b)

class Submodules:
    """Submodules of a project repository

    Arguments
    ---------

      - `project`: path of the project folder (a git repository)

    Exceptions
    ----------

      - `WorkspaceError`: `project` is not a git repository
    """

    def __init__(self,project:str):
        self.project = os.path.abspath(project)
        """Absolute path of the project"""
        if not _git.is_repository(self.project):
            raise WorkspaceError(f"{self.project} is not a git repository")

    def list(self) -> dict[str,str]:
        """Submodules of the project as a `{path: url}` dictionary"""
        if not os.path.exists(os.path.join(self.project,".gitmodules")):
            return {}
        output = _git.run("config","-f",".gitmodules","--get-regexp",r"^submodule\..*\.(path|url)$",
            cwd=self.project,check=False)
        names = {}
        for line in output.splitlines():
            key,_,value = line.partition(" ")
            section,_,field = key.rpartition(".")
            names.setdefault(section,{})[field] = value
        return {x["path"]:x.get("url","") for x in names.values() if "path" in x}

    def find(self,name:str,url:str|None=None) -> str|None:
        """Path of the submodule for repository `name` (or with `url`), or `None`"""
        for path,sub_url in self.list().items():
            if path == name or (url and sub_url and _same_url(url,sub_url)):
                return path
        return None

    def add(self,url:str,path:str|None=None) -> str:
        """Add repository `url` as a submodule in folder `path` and return `path`

        `path` defaults to the repository name (last element of `url`
        without `.git`).
        """
        path = path or url.strip().rstrip("/").split("/")[-1].removesuffix(".git")
        if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*$",path):
            raise WorkspaceError(f"'{path}' is not a valid submodule folder name")
        if self.find(path,url):
            raise WorkspaceError(f"'{path}' is already a submodule of this project")
        if os.path.exists(os.path.join(self.project,path)):
            raise WorkspaceError(f"'{path}' already exists in the project")
        _git.run(*_FILE_OK,"submodule","add","-q",url.strip(),path,cwd=self.project)
        return path

    def remove(self,path:str):
        """Delete submodule `path`: its folder, its `.gitmodules` entry, and its git data"""
        if path not in self.list():
            raise WorkspaceError(f"'{path}' is not a submodule of this project")
        _git.run("submodule","deinit","-q","-f","--",path,cwd=self.project,check=False)
        _git.run("rm","-q","-f","--",path,cwd=self.project)
        gitdir = _git.run("rev-parse","--git-dir",cwd=self.project)
        modules = os.path.join(self.project,gitdir,"modules",path)
        if os.path.isdir(modules):
            _rmtree(modules)
        if os.path.isdir(os.path.join(self.project,path)):
            _rmtree(os.path.join(self.project,path))
        gitmodules = os.path.join(self.project,".gitmodules")
        if os.path.exists(gitmodules) and not self.list():
            with open(gitmodules,encoding="utf-8") as fh:
                empty = not fh.read().strip()
            if empty: # last submodule removed: drop the empty file too
                _git.run("rm","-q","-f","--cached","--ignore-unmatch",".gitmodules",cwd=self.project)
                os.remove(gitmodules)

    def _upstream(self,folder:str) -> str|None:
        """@private Remote ref the submodule follows: its upstream, or `origin/HEAD`"""
        for ref in ("@{upstream}","origin/HEAD"):
            if _git.run("rev-parse","--verify","-q",ref,cwd=folder,check=False):
                return ref
        _git.run("remote","set-head","origin","-a",cwd=folder,check=False)
        if _git.run("rev-parse","--verify","-q","origin/HEAD",cwd=folder,check=False):
            return "origin/HEAD"
        return None

    def updates(self,path:str,fetch:bool=True) -> int:
        """Number of remote commits not yet in submodule `path`

        Arguments
        ---------

          - `path`: submodule folder

          - `fetch`: fetch from the submodule's remote first

        Returns
        -------

          - `int`: commits on the remote branch that the submodule's checked
            out commit does not contain (0 when up to date or when the
            submodule is not checked out)
        """
        if path not in self.list():
            raise WorkspaceError(f"'{path}' is not a submodule of this project")
        folder = os.path.join(self.project,path)
        if not _git.is_repository(folder):
            return 0
        if fetch:
            _git.run(*_FILE_OK,"fetch","-q","origin",cwd=folder)
        ref = self._upstream(folder)
        if ref is None:
            return 0
        return int(_git.run("rev-list","--count",f"HEAD..{ref}",cwd=folder) or 0)

    def sync(self,path:str):
        """Update submodule `path` to the newest commit of its remote branch"""
        if path not in self.list():
            raise WorkspaceError(f"'{path}' is not a submodule of this project")
        _git.run(*_FILE_OK,"submodule","update","-q","--init","--remote","--",path,cwd=self.project)
