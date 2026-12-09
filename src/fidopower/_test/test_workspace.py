"""Tests of fidopower.workspace (local git repositories only)"""

import os
import pytest

from fidopower.workspace import Workspace, WorkspaceError, validate_name, is_clone_source, source_name
from fidopower._git import GitError
from fidopower._test.conftest import git, make_repo

@pytest.fixture
def ws(tmp_path):
    return Workspace(tmp_path/"projects")

def test_names():
    for name in ["a","demo-1","x.y_z","A9"]:
        assert validate_name(name) == name
    for name in ["","-a",".hidden","a b","a/b","x.git","x.tar.gz",None]:
        with pytest.raises(WorkspaceError):
            validate_name(name)

def test_folder_is_file(tmp_path):
    (tmp_path/"file").write_text("x")
    with pytest.raises(WorkspaceError):
        Workspace(tmp_path/"file")

def test_new_list_sort(ws):
    assert ws.projects() == [] and ws.archives() == []
    ws.new("beta")
    ws.new("alpha")
    with open(os.path.join(ws.path("beta"),"big.txt"),"w",encoding="utf-8") as fh:
        fh.write("x"*10000)
    os.makedirs(os.path.join(ws.folder,"not-a-repo"))
    assert [p.name for p in ws.projects()] == ["alpha","beta"]
    assert [p.name for p in ws.projects(sort="name",reverse=True)] == ["beta","alpha"]
    assert [p.name for p in ws.projects(sort="size")] == ["alpha","beta"]
    items = ws.projects()
    assert all(p.size > 0 and p.changed.tzinfo is not None for p in items)
    with pytest.raises(ValueError):
        ws.projects(sort="color")
    with pytest.raises(WorkspaceError):
        ws.new("alpha")

def test_hide_show(ws):
    ws.new("a")
    ws.new("b")
    ws.hide("a")
    assert ws.names() == ["b"] and ws.hidden() == ["a"]
    assert [p.name for p in ws.projects(include_hidden=True) if p.hidden] == ["a"]
    ws.rename("a","c")
    assert ws.hidden() == ["c"]
    ws.show(["c"])
    assert ws.names() == ["b","c"] and ws.hidden() == []
    with pytest.raises(WorkspaceError):
        ws.hide("missing")

def test_archive_extract(ws):
    path = ws.new("demo")
    make_repo(path)
    ws.hide("demo")
    ws.archive("demo")
    assert ws.names(include_hidden=True) == [] and ws.hidden() == []
    assert [a.name for a in ws.archives()] == ["demo"]
    ws.rename("demo","old",archived=True)
    ws.new("demo")
    with pytest.raises(WorkspaceError):
        ws.rename("old","demo") # project, not archive: 'old' is not a project
    ws.archive("demo")
    with pytest.raises(WorkspaceError):
        ws.archive("missing")
    ws.extract("old")
    assert ws.names() == ["old"]
    assert git("log","--format=%s",cwd=ws.path("old")) == "initial"
    ws.delete("demo",archived=True)
    assert ws.archives() == []
    with pytest.raises(WorkspaceError):
        ws.extract("demo")

def test_archive_name_in_use(ws):
    ws.new("demo")
    ws.archive("demo")
    ws.new("demo")
    with pytest.raises(WorkspaceError):
        ws.archive("demo")
    with pytest.raises(WorkspaceError):
        ws.extract("demo")

def test_rename_delete(ws):
    ws.new("a")
    ws.new("b")
    with pytest.raises(WorkspaceError):
        ws.rename("a","b")
    with pytest.raises(WorkspaceError):
        ws.rename("a","bad name")
    ws.rename("a","c")
    assert ws.names() == ["b","c"]
    make_repo(ws.path("b"))
    ws.delete("b") # removes read-only git objects too
    assert ws.names() == ["c"]
    with pytest.raises(WorkspaceError):
        ws.delete("b")

def test_clone_sources():
    assert is_clone_source("https://github.com/arras-energy/fidopower")
    assert is_clone_source("https://github.com/arras-energy/fidopower.git")
    assert is_clone_source("git@github.com:arras-energy/fidopower.git")
    assert is_clone_source("https://gitlab.com/group/sub/project")
    assert is_clone_source("https://gitlab.example.org/group/project")
    assert not is_clone_source("https://github.com/arras-energy")
    assert not is_clone_source("https://example.com/a/b")
    assert not is_clone_source("/no/such/folder")
    assert source_name("https://github.com/arras-energy/fidopower.git") == "fidopower"
    assert source_name("git@github.com:arras-energy/fidopower.git") == "fidopower"
    assert source_name("/tmp/x/repo/") == "repo"

def test_clone_local(ws,tmp_path):
    source = make_repo(tmp_path/"src"/"upstream")
    assert ws.clone(source) == "upstream"
    assert ws.clone(source,"copy") == "copy"
    assert ws.remote("copy") == source
    with pytest.raises(WorkspaceError):
        ws.clone(source,"copy")
    with pytest.raises(WorkspaceError):
        ws.clone("https://example.com/a/b")

def test_commit_revert_log(ws):
    ws.new("p")
    assert ws.log("p") == []
    with pytest.raises(WorkspaceError):
        ws.revert("p")
    with pytest.raises(WorkspaceError):
        ws.commit("p","nothing")
    (open(os.path.join(ws.path("p"),"a.txt"),"w",encoding="utf-8")).close()
    assert ws.unsaved() == ["p"]
    with pytest.raises(WorkspaceError):
        ws.commit("p","  ")
    sha = ws.commit("p","Add a","Longer description")
    assert len(sha) == 40 and ws.unsaved() == []
    assert git("log","-1","--format=%B",cwd=ws.path("p")).splitlines()[-1] == "Longer description"
    with open(os.path.join(ws.path("p"),"b.txt"),"w",encoding="utf-8") as fh:
        fh.write("b")
    with pytest.raises(WorkspaceError):
        ws.revert("p") # uncommitted changes
    ws.commit("p","Add b")
    ws.revert("p")
    assert not os.path.exists(os.path.join(ws.path("p"),"b.txt"))
    assert ws.log("p")[0].split(" ",1)[1].startswith('Revert "Add b"')
    assert len(ws.log("p")) == 3

def test_remote_actions(ws,tmp_path):
    bare = str(tmp_path/"remote.git")
    git("init","-q","--bare","-b","main",bare,cwd=tmp_path)
    ws.new("p")
    with pytest.raises(WorkspaceError):
        ws.fetch("p")
    with pytest.raises(WorkspaceError):
        ws.detach("p")
    with pytest.raises(WorkspaceError):
        ws.attach("p","  ")
    ws.attach("p",bare)
    assert ws.remote("p") == bare
    with pytest.raises(WorkspaceError):
        ws.attach("p",bare)
    with pytest.raises(WorkspaceError):
        ws.push("p") # no commits yet
    with open(os.path.join(ws.path("p"),"a.txt"),"w",encoding="utf-8") as fh:
        fh.write("a")
    ws.commit("p","first")
    ws.push("p")
    assert git("log","--format=%s","main",cwd=bare) == "first"

    # a second clone pushes a change and a branch; the first pulls and fetches them
    other = ws.clone(bare,"other")
    with open(os.path.join(ws.path(other),"b.txt"),"w",encoding="utf-8") as fh:
        fh.write("b")
    ws.commit(other,"second")
    ws.push(other)
    assert ws.branch(other,"feature") is True
    ws.push(other)
    ws.pull("p")
    assert os.path.exists(os.path.join(ws.path("p"),"b.txt"))
    ws.fetch("p")
    current,local,remote = ws.branches("p")
    assert current == "main" and local == ["main"] and remote == ["feature","main"]
    assert ws.branch("p","feature") is False # tracking branch from origin
    assert ws.branches("p")[0] == "feature"
    assert ws.branch("p","main") is False
    assert ws.branch("p","main") is False # already current
    with pytest.raises(WorkspaceError):
        ws.branch("p","bad..name")
    ws.detach("p")
    assert ws.remote("p") is None

def test_pull_without_upstream(ws,tmp_path):
    bare = str(tmp_path/"remote.git")
    git("init","-q","--bare","-b","main",bare,cwd=tmp_path)
    source = make_repo(tmp_path/"seed")
    git("push","-q",bare,"main",cwd=source)
    ws.new("p")
    ws.attach("p",bare)
    ws.pull("p")
    assert os.path.exists(os.path.join(ws.path("p"),"README.md"))
    assert git("rev-parse","--abbrev-ref","@{upstream}",cwd=ws.path("p")) == "origin/main"

def test_git_error(ws):
    ws.new("p")
    ws.attach("p","/no/such/remote.git")
    with pytest.raises(GitError):
        ws.fetch("p")
