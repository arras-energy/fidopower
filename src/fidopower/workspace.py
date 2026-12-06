"""Projects in a working folder

A working folder holds projects, each a git repository in a subfolder of
its own. `Workspace` lists them and carries out the actions of the
Projects tab: new, hide, show, archive, extract, rename, delete, clone,
commit, revert, and the remote actions (attach, detach, pull, fetch, push,
branch).

Workspace state is kept in the working folder itself, in `.fidopower/`:

  - `.fidopower/workspace.json`: names of hidden projects;

  - `.fidopower/archives/NAME.tar.gz`: archived projects.

Examples
--------

    >>> from fidopower import Workspace
    >>> ws = Workspace("/tmp/ex/projects")
    >>> ws.new("demo")
    '/tmp/ex/projects/demo'
    >>> [p.name for p in ws.projects()]
    ['demo']
    >>> ws.archive("demo")
    '/tmp/ex/projects/.fidopower/archives/demo.tar.gz'
    >>> [p.name for p in ws.projects()], [a.name for a in ws.archives()]
    ([], ['demo'])
    >>> ws.extract("demo")
    '/tmp/ex/projects/demo'

Caveats
-------

  - `revert()` adds a commit that undoes the most recent commit
    (`git revert HEAD`); it does not remove the commit from history, so it is
    safe after a push.

  - Remote actions use the remote named `origin`. Credentials come from the
    user's git configuration (credential helper or SSH agent); git is never
    allowed to prompt for a password.
"""

import os
import re
import json
import shutil
import stat
import tarfile
import logging
import datetime as dt
from dataclasses import dataclass

from fidopower import _git
from fidopower._git import GitError

_logger = logging.getLogger(__file__)

STATE_FOLDER = ".fidopower"
"""Name of the folder in the working folder that holds workspace state"""

ARCHIVE_EXT = ".tar.gz"
"""File extension of archived projects"""

NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
"""Valid project names: letters, digits, `.`, `_`, `-`, starting with a letter or digit"""

class WorkspaceError(Exception):
    """Raised when a workspace action is not valid (bad name, name in use, etc.)"""

@dataclass
class Item:
    """A project or an archived project, as listed in the Projects tab"""

    name:str
    """Project name (folder name, or archive file name without extension)"""

    path:str
    """Absolute path of the project folder or archive file"""

    size:int
    """Size in bytes (folder contents including `.git`, or archive file size)"""

    changed:dt.datetime
    """Time of the last change (UTC): newest file modification time"""

    hidden:bool=False
    """Project is hidden from the project list"""

def _remove_readonly(func,path,_):
    """@private Make a read-only file writable and retry (git object files are read-only)"""
    os.chmod(path,stat.S_IWRITE)
    func(path)

def _rmtree(path:str):
    """@private Remove a folder tree, including read-only files"""
    shutil.rmtree(path,onexc=_remove_readonly)

def _tree_stats(path:str) -> tuple[int,float]:
    """@private Total size in bytes and newest modification time of a folder tree"""
    size = 0
    newest = os.path.getmtime(path)
    for root,_,files in os.walk(path):
        for file in files:
            try:
                info = os.lstat(os.path.join(root,file))
            except OSError:
                continue
            size += info.st_size
            newest = max(newest,info.st_mtime)
    return size,newest

def _utc(timestamp:float) -> dt.datetime:
    """@private Convert a POSIX timestamp to an aware UTC datetime"""
    return dt.datetime.fromtimestamp(timestamp,tz=dt.timezone.utc)

def validate_name(name:str) -> str:
    """Check a project name and return it

    Exceptions
    ----------

      - `WorkspaceError`: the name is empty, contains characters other than
        letters, digits, `.`, `_`, `-`, does not start with a letter or digit,
        or ends with `.git` or `.tar.gz`
    """
    if not isinstance(name,str) or not NAME_PATTERN.match(name) \
            or name.endswith(".git") or name.endswith(ARCHIVE_EXT):
        raise WorkspaceError(f"'{name}' is not a valid project name "
            "(use letters, digits, '.', '_' and '-', starting with a letter or digit)")
    return name

def is_clone_source(source:str) -> bool:
    """Check whether `source` can be cloned: a local folder or a GitHub or GitLab URL

    Accepted URLs are `https://github.com/OWNER/REPO[.git]`,
    `https://gitlab.com/GROUP/.../REPO[.git]` (or any host whose name contains
    `gitlab`), and the SSH forms `git@github.com:OWNER/REPO.git` and
    `git@gitlab.com:GROUP/REPO.git`.
    """
    if os.path.isdir(os.path.expanduser(source)):
        return True
    match = re.match(r"^(?:https?://|ssh://git@|git@)([^/:]+)[/:](.+)$",source.strip())
    if not match:
        return False
    host,path = match.groups()
    host = host.lower()
    if host not in ("github.com","www.github.com") and "gitlab" not in host:
        return False
    parts = [x for x in path.removesuffix("/").removesuffix(".git").split("/") if x]
    return len(parts) >= 2

def source_name(source:str) -> str:
    """Default project name for a clone source (last path element without `.git`)"""
    name = source.strip().rstrip("/").replace(":","/").split("/")[-1]
    return name.removesuffix(".git")

class Workspace:
    """Projects stored as git repositories in a working folder

    Arguments
    ---------

      - `folder`: the working folder; created if it does not exist

    Exceptions
    ----------

      - `WorkspaceError`: `folder` exists and is not a folder
    """

    def __init__(self,folder:str):
        self.folder = os.path.abspath(os.path.expanduser(folder))
        """Absolute path of the working folder"""
        if os.path.exists(self.folder) and not os.path.isdir(self.folder):
            raise WorkspaceError(f"{self.folder} is not a folder")
        os.makedirs(self.folder,exist_ok=True)

    # ---------------------------------------------------------------- state

    @property
    def state_folder(self) -> str:
        """Folder holding the workspace state (`.fidopower/`)"""
        return os.path.join(self.folder,STATE_FOLDER)

    @property
    def archive_folder(self) -> str:
        """Folder holding archived projects (`.fidopower/archives/`)"""
        return os.path.join(self.state_folder,"archives")

    def _read_state(self) -> dict:
        try:
            with open(os.path.join(self.state_folder,"workspace.json"),encoding="utf-8") as fh:
                state = json.load(fh)
            return state if isinstance(state,dict) else {}
        except (OSError,ValueError):
            return {}

    def _write_state(self,state:dict):
        os.makedirs(self.state_folder,exist_ok=True)
        path = os.path.join(self.state_folder,"workspace.json")
        with open(path+".tmp","w",encoding="utf-8") as fh:
            json.dump(state,fh,indent=2)
        os.replace(path+".tmp",path)

    def hidden(self) -> list[str]:
        """Names of hidden projects that still exist, sorted"""
        names = self._read_state().get("hidden",[])
        return sorted(x for x in names if _git.is_repository(self.path(x)))

    def _set_hidden(self,names):
        state = self._read_state()
        state["hidden"] = sorted(set(names))
        self._write_state(state)

    # -------------------------------------------------------------- listing

    def path(self,name:str) -> str:
        """Path of the folder of project `name`"""
        return os.path.join(self.folder,validate_name(name))

    def archive_path(self,name:str) -> str:
        """Path of the archive file of project `name`"""
        return os.path.join(self.archive_folder,validate_name(name)+ARCHIVE_EXT)

    def exists(self,name:str) -> bool:
        """Check whether a project folder `name` exists"""
        return _git.is_repository(self.path(name))

    def _check_project(self,name:str) -> str:
        path = self.path(name)
        if not _git.is_repository(path):
            raise WorkspaceError(f"project '{name}' not found in {self.folder}")
        return path

    def _check_free(self,name:str):
        if os.path.exists(self.path(name)):
            raise WorkspaceError(f"'{name}' already exists in {self.folder}")

    def names(self,include_hidden:bool=False) -> list[str]:
        """Names of the projects in the working folder, sorted

        Arguments
        ---------

          - `include_hidden`: include hidden projects
        """
        hidden = set() if include_hidden else set(self.hidden())
        result = []
        for name in sorted(os.listdir(self.folder)):
            if name.startswith(".") or name in hidden or not NAME_PATTERN.match(name):
                continue
            if _git.is_repository(os.path.join(self.folder,name)):
                result.append(name)
        return result

    @staticmethod
    def _sort(items:list[Item],sort:str,reverse:bool) -> list[Item]:
        if sort not in ("name","size","changed"):
            raise ValueError(f"cannot sort by '{sort}' (use name, size, or changed)")
        key = (lambda x:x.name.lower()) if sort == "name" else (lambda x:getattr(x,sort))
        return sorted(items,key=key,reverse=reverse)

    def projects(self,include_hidden:bool=False,sort:str="name",reverse:bool=False) -> list[Item]:
        """Projects with their size and last change time

        Arguments
        ---------

          - `include_hidden`: include hidden projects (marked `hidden`)

          - `sort`: `name`, `size`, or `changed`

          - `reverse`: sort in descending order

        Returns
        -------

          - `list[Item]`: one item per project
        """
        hidden = set(self.hidden())
        items = []
        for name in self.names(include_hidden):
            path = self.path(name)
            size,newest = _tree_stats(path)
            items.append(Item(name,path,size,_utc(newest),name in hidden))
        return self._sort(items,sort,reverse)

    def archives(self,sort:str="name",reverse:bool=False) -> list[Item]:
        """Archived projects with their archive size and archive time

        Arguments
        ---------

          - `sort`: `name`, `size`, or `changed`

          - `reverse`: sort in descending order
        """
        items = []
        if os.path.isdir(self.archive_folder):
            for file in os.listdir(self.archive_folder):
                name = file.removesuffix(ARCHIVE_EXT)
                if not file.endswith(ARCHIVE_EXT) or not NAME_PATTERN.match(name):
                    continue
                path = os.path.join(self.archive_folder,file)
                info = os.stat(path)
                items.append(Item(name,path,info.st_size,_utc(info.st_mtime)))
        return self._sort(items,sort,reverse)

    # ------------------------------------------------------ project actions

    def new(self,name:str) -> str:
        """Create project `name` as an empty git repository and return its path"""
        self._check_free(name)
        path = self.path(name)
        os.makedirs(path)
        try:
            _git.run("init","-q","-b","main",cwd=path)
        except GitError:
            _rmtree(path)
            raise
        return path

    def hide(self,name:str):
        """Hide project `name` from the project list"""
        self._check_project(name)
        self._set_hidden(self.hidden()+[name])

    def show(self,names:list[str]|str):
        """Return hidden projects `names` to the project list"""
        if isinstance(names,str):
            names = [names]
        self._set_hidden(set(self.hidden())-set(names))

    def archive(self,name:str) -> str:
        """Archive project `name` into `.fidopower/archives/NAME.tar.gz`

        The project folder is removed once the archive is written. Returns
        the archive path.
        """
        path = self._check_project(name)
        target = self.archive_path(name)
        if os.path.exists(target):
            raise WorkspaceError(f"an archive named '{name}' already exists")
        os.makedirs(self.archive_folder,exist_ok=True)
        try:
            with tarfile.open(target+".tmp","w:gz") as tar:
                tar.add(path,arcname=name)
            os.replace(target+".tmp",target)
        except BaseException:
            if os.path.exists(target+".tmp"):
                os.remove(target+".tmp")
            raise
        _rmtree(path)
        self.show(name)
        return target

    def extract(self,name:str) -> str:
        """Restore archived project `name` to the working folder

        The archive is removed once the project is restored. Returns the
        project path.
        """
        source = self.archive_path(name)
        if not os.path.exists(source):
            raise WorkspaceError(f"archive '{name}' not found")
        self._check_free(name)
        staging = os.path.join(self.state_folder,f"extract-{name}")
        if os.path.exists(staging):
            _rmtree(staging)
        try:
            with tarfile.open(source,"r:gz") as tar:
                tar.extractall(staging,filter="data")
            tops = os.listdir(staging)
            if len(tops) != 1 or not os.path.isdir(os.path.join(staging,tops[0])):
                raise WorkspaceError(f"archive '{name}' does not hold a single project folder")
            os.replace(os.path.join(staging,tops[0]),self.path(name))
        finally:
            if os.path.exists(staging):
                _rmtree(staging)
        os.remove(source)
        return self.path(name)

    def rename(self,name:str,new_name:str,archived:bool=False):
        """Rename project `name` (or archived project, if `archived`) to `new_name`"""
        validate_name(new_name)
        if archived:
            source = self.archive_path(name)
            if not os.path.exists(source):
                raise WorkspaceError(f"archive '{name}' not found")
            target = self.archive_path(new_name)
            if os.path.exists(target):
                raise WorkspaceError(f"an archive named '{new_name}' already exists")
            os.rename(source,target)
            return
        source = self._check_project(name)
        self._check_free(new_name)
        os.rename(source,self.path(new_name))
        hidden = self._read_state().get("hidden",[])
        if name in hidden:
            self._set_hidden([new_name if x == name else x for x in hidden])

    def delete(self,name:str,archived:bool=False):
        """Delete project `name` (or archived project, if `archived`); this cannot be undone"""
        if archived:
            path = self.archive_path(name)
            if not os.path.exists(path):
                raise WorkspaceError(f"archive '{name}' not found")
            os.remove(path)
            return
        _rmtree(self._check_project(name))
        self.show(name)

    def clone(self,source:str,name:str|None=None) -> str:
        """Clone `source` into the working folder and return the project name

        Arguments
        ---------

          - `source`: a local folder holding a git repository, or a GitHub or
            GitLab repository URL (see `is_clone_source()`)

          - `name`: project name (default: the last element of `source`
            without `.git`)
        """
        source = source.strip()
        if not is_clone_source(source):
            raise WorkspaceError(f"'{source}' is not a local folder or a GitHub or GitLab repository URL")
        if os.path.isdir(os.path.expanduser(source)):
            source = os.path.abspath(os.path.expanduser(source))
        name = validate_name(name or source_name(source))
        self._check_free(name)
        _git.run("-c","protocol.file.allow=always","clone","-q","--recurse-submodules",
            source,self.path(name),cwd=self.folder)
        return name

    # ------------------------------------------------------ version control

    def status(self,name:str) -> list[str]:
        """Uncommitted changes of project `name` (`git status --porcelain` lines)"""
        output = _git.run("status","--porcelain",cwd=self._check_project(name))
        return [x for x in output.splitlines() if x.strip()]

    def unsaved(self) -> list[str]:
        """Names of projects (hidden ones included) with uncommitted changes"""
        result = []
        for name in self.names(include_hidden=True):
            try:
                if self.status(name):
                    result.append(name)
            except GitError as err:
                _logger.debug("status of %s failed: %s",name,err)
        return result

    def commit(self,name:str,summary:str,description:str="") -> str:
        """Commit all changes of project `name` and return the new commit id

        Arguments
        ---------

          - `summary`: first line of the commit message (required)

          - `description`: body of the commit message
        """
        path = self._check_project(name)
        if not summary or not summary.strip():
            raise WorkspaceError("a commit summary is required")
        _git.run("add","-A",cwd=path)
        if not self.status(name):
            raise WorkspaceError(f"project '{name}' has no changes to commit")
        args = ["commit","-q","-m",summary.strip()]
        if description and description.strip():
            args += ["-m",description.strip()]
        _git.run(*args,cwd=path)
        return _git.run("rev-parse","HEAD",cwd=path)

    def log(self,name:str,count:int=10) -> list[str]:
        """Most recent commits of project `name` as `id summary` lines"""
        path = self._check_project(name)
        if not _git.run("rev-parse","--verify","-q","HEAD",cwd=path,check=False):
            return []
        return _git.run("log",f"-{count}","--format=%h %s",cwd=path).splitlines()

    def revert(self,name:str) -> str:
        """Undo the most recent commit of project `name` with a new commit

        Returns the id of the new commit.
        """
        path = self._check_project(name)
        if not _git.run("rev-parse","--verify","-q","HEAD",cwd=path,check=False):
            raise WorkspaceError(f"project '{name}' has no commits to revert")
        if self.status(name):
            raise WorkspaceError(f"project '{name}' has uncommitted changes; commit them first")
        _git.run("revert","--no-edit","HEAD",cwd=path)
        return _git.run("rev-parse","HEAD",cwd=path)

    # -------------------------------------------------------------- remotes

    def remote(self,name:str) -> str|None:
        """URL of the remote `origin` of project `name`, or `None` when none is attached"""
        url = _git.run("remote","get-url","origin",cwd=self._check_project(name),check=False)
        return url or None

    def attach(self,name:str,url:str):
        """Attach remote repository `url` as `origin` of project `name`"""
        path = self._check_project(name)
        url = url.strip()
        if not url:
            raise WorkspaceError("a remote repository URL is required")
        if self.remote(name):
            raise WorkspaceError(f"project '{name}' already has a remote; detach it first")
        _git.run("remote","add","origin",url,cwd=path)

    def detach(self,name:str):
        """Remove the remote `origin` from project `name`"""
        path = self._check_project(name)
        if not self.remote(name):
            raise WorkspaceError(f"project '{name}' has no remote")
        _git.run("remote","remove","origin",cwd=path)

    def _check_remote(self,name:str) -> str:
        path = self._check_project(name)
        if not self.remote(name):
            raise WorkspaceError(f"project '{name}' has no remote; attach one first")
        return path

    def branches(self,name:str) -> tuple[str|None,list[str],list[str]]:
        """Branches of project `name`

        Returns
        -------

          - `str|None`: current branch (`None` when detached)

          - `list[str]`: local branches

          - `list[str]`: branches of `origin` known from the last fetch
            (without the `origin/` prefix)
        """
        path = self._check_project(name)
        current = _git.run("symbolic-ref","--short","-q","HEAD",cwd=path,check=False) or None
        local = _git.run("for-each-ref","--format=%(refname:short)","refs/heads",cwd=path).splitlines()
        remote = [x.removeprefix("origin/") for x in
            _git.run("for-each-ref","--format=%(refname:short)","refs/remotes/origin",cwd=path).splitlines()
            if x not in ("origin","origin/HEAD")]
        if current and current not in local:
            local.append(current) # unborn branch of a new repository
        return current,sorted(local),sorted(remote)

    def fetch(self,name:str):
        """Update the branch list of project `name` from its remote"""
        _git.run("fetch","-q","--prune","origin",cwd=self._check_remote(name))

    def pull(self,name:str):
        """Pull updates of the current branch of project `name` from its remote"""
        path = self._check_remote(name)
        current,_,remote = self.branches(name)
        upstream = _git.run("rev-parse","--abbrev-ref","-q","@{upstream}",cwd=path,check=False)
        if upstream:
            _git.run("pull","-q","--no-rebase",cwd=path)
        elif current:
            if current not in remote:
                self.fetch(name)
                remote = self.branches(name)[2]
            if current not in remote:
                raise WorkspaceError(f"the remote has no branch '{current}'")
            _git.run("pull","-q","--no-rebase","origin",current,cwd=path)
            _git.run("branch","-q",f"--set-upstream-to=origin/{current}",cwd=path)
        else:
            raise WorkspaceError(f"project '{name}' is not on a branch")
        _git.run("-c","protocol.file.allow=always","submodule","update","--init","-q",cwd=path)

    def push(self,name:str):
        """Push the current branch of project `name` to its remote"""
        path = self._check_remote(name)
        if not _git.run("rev-parse","--verify","-q","HEAD",cwd=path,check=False):
            raise WorkspaceError(f"project '{name}' has no commits to push")
        if not self.branches(name)[0]:
            raise WorkspaceError(f"project '{name}' is not on a branch")
        _git.run("push","-q","-u","origin","HEAD",cwd=path)

    def branch(self,name:str,branch:str) -> bool:
        """Select branch `branch` of project `name`, creating it if needed

        A local branch is selected; otherwise a branch of `origin` with that
        name is checked out as a new tracking branch; otherwise a new branch
        is created from the current commit. Returns `True` when a branch was
        created.
        """
        path = self._check_project(name)
        branch = branch.strip()
        if not branch or _git.run("check-ref-format","--branch",branch,cwd=path,check=False) != branch:
            raise WorkspaceError(f"'{branch}' is not a valid branch name")
        current,local,remote = self.branches(name)
        if branch == current:
            return False
        if self.status(name):
            raise WorkspaceError(f"project '{name}' has uncommitted changes; commit them first")
        if branch in local:
            _git.run("switch","-q",branch,cwd=path)
            return False
        if branch in remote:
            _git.run("switch","-q","--track",f"origin/{branch}",cwd=path)
            return False
        _git.run("switch","-q","-c",branch,cwd=path)
        return True
