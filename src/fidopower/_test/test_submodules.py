"""Tests of fidopower.submodules (local repositories as submodule sources)"""

import os
import pytest

from fidopower import Workspace, Submodules, WorkspaceError
from fidopower._test.conftest import git, make_repo

@pytest.fixture
def setup(tmp_path):
    source = make_repo(tmp_path/"src"/"library-a",{"app.py":"# notebook\n"})
    ws = Workspace(tmp_path/"projects")
    ws.new("p")
    return ws,Submodules(ws.path("p")),source

def test_not_repo(tmp_path):
    with pytest.raises(WorkspaceError):
        Submodules(tmp_path)

def test_add_updates_sync_remove(setup):
    ws,subs,source = setup
    assert subs.list() == {} and subs.find("library-a") is None
    assert subs.add(source) == "library-a"
    assert subs.list() == {"library-a":source}
    assert subs.find("other",source+"/") == "library-a"
    assert os.path.exists(os.path.join(subs.project,"library-a","app.py"))
    with pytest.raises(WorkspaceError):
        subs.add(source)
    assert subs.updates("library-a") == 0
    with open(os.path.join(source,"new.py"),"w",encoding="utf-8") as fh:
        fh.write("x")
    git("add","-A",cwd=source)
    git("commit","-q","-m","update",cwd=source)
    assert subs.updates("library-a") == 1
    subs.sync("library-a")
    assert subs.updates("library-a",fetch=False) == 0
    assert os.path.exists(os.path.join(subs.project,"library-a","new.py"))
    ws.commit("p","add library")
    subs.remove("library-a")
    assert subs.list() == {}
    assert not os.path.exists(os.path.join(subs.project,"library-a"))
    assert not os.path.exists(os.path.join(subs.project,".git","modules","library-a"))
    assert not os.path.exists(os.path.join(subs.project,".gitmodules"))
    assert ws.status("p") == ["D  .gitmodules","D  library-a"]
    for fn in (subs.remove,subs.sync,subs.updates):
        with pytest.raises(WorkspaceError):
            fn("library-a")

def test_add_checks(setup):
    _,subs,source = setup
    with pytest.raises(WorkspaceError):
        subs.add(source,"bad name")
    os.makedirs(os.path.join(subs.project,"library-a"))
    with pytest.raises(WorkspaceError):
        subs.add(source)

def test_clone_with_submodule(setup):
    ws,subs,source = setup
    subs.add(source)
    ws.commit("p","add library")
    name = ws.clone(ws.path("p"),"copy")
    copy = Submodules(ws.path(name))
    assert list(copy.list()) == ["library-a"]
    assert os.path.exists(os.path.join(copy.project,"library-a","app.py"))
