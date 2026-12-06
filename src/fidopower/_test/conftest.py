"""Shared test setup

Every test runs with its own settings file (`FIDOPOWER_SETTINGS`) and
default working folder (`ARRAS_PROJECTS`) in a temporary folder, and with a
git identity, so tests never read or change the user's own settings or
projects.
"""

import os
import subprocess
import pytest

@pytest.fixture(autouse=True)
def isolated(tmp_path,monkeypatch):
    """Point settings, the default working folder, and git's global config at `tmp_path`"""
    monkeypatch.setenv("FIDOPOWER_SETTINGS",str(tmp_path/"settings.json"))
    monkeypatch.setenv("ARRAS_PROJECTS",str(tmp_path/"projects"))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL",str(tmp_path/"gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM","1")
    for key in ["GITHUB_TOKEN","GH_TOKEN","GITLAB_TOKEN"]:
        monkeypatch.delenv(key,raising=False)
    with open(tmp_path/"gitconfig","w",encoding="utf-8") as fh:
        fh.write("[user]\n\tname = Test\n\temail = test@example.com\n"
            "[init]\n\tdefaultBranch = main\n[commit]\n\tgpgsign = false\n")
    return tmp_path

def git(*args,cwd):
    """Run git in `cwd` and return its output"""
    return subprocess.run(["git",*args],cwd=cwd,check=True,capture_output=True,text=True).stdout.strip()

def make_repo(path,files=None,commit=True):
    """Create a git repository at `path` with `files` ({name: text}) committed"""
    os.makedirs(path,exist_ok=True)
    git("init","-q","-b","main",cwd=path)
    for name,text in (files or {"README.md":"# test\n"}).items():
        with open(os.path.join(path,name),"w",encoding="utf-8") as fh:
            fh.write(text)
    if commit:
        git("add","-A",cwd=path)
        git("commit","-q","-m","initial",cwd=path)
    return str(path)
