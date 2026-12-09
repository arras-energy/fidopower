"""Tests of the main page notebook and the command line (no browser)"""

import os
import pytest

from fidopower import Workspace, cli
from fidopower._test.conftest import make_repo

def test_notebook_runs(tmp_path):
    """The notebook runs as a script and renders the tabs for a working folder"""
    ws = Workspace(tmp_path/"projects")
    ws.new("demo")
    ws.new("other")
    ws.archive("other")
    make_repo(tmp_path/"projects"/"library-x") # also a project, and a library source below
    from fidopower import settings # pylint: disable=import-outside-toplevel
    settings.set_source("library",str(tmp_path/"projects"))
    from fidopower.app import app # pylint: disable=import-outside-toplevel
    _,defs = app.run()
    projects = defs["projects_view"].text
    assert "demo" in projects and "Archived projects" in projects and "other" in projects
    assert "library-x" in defs["library_view"].text
    assert "No data repositories found." in defs["data_view"].text \
        or "fp-error" in defs["data_view"].text # GitHub may be unreachable
    assert "Select a project" in defs["library_view"].text
    assert "Repositories from</span><span class=\"fp-grow\">" in defs["library_view"].text # label, input, Refresh on one line
    assert "FIDO" in defs["topbar"].text
    assert '<span class="fp-label">Working folder</span>' in defs["topbar"].text

def test_cli_version(capsys):
    assert cli.main(["-V"]) == 0
    assert capsys.readouterr().out.strip()

def test_cli_bad_folder(tmp_path,capsys):
    (tmp_path/"file").write_text("x")
    assert cli.main(["-f",str(tmp_path/"file"),"--headless"]) == 1
    assert "not a folder" in capsys.readouterr().err

def test_cli_serve(monkeypatch,tmp_path):
    calls = {}
    monkeypatch.setattr(cli,"serve",lambda host,port,token,browser:calls.update(
        host=host,port=port,token=token,browser=browser) or 0)
    assert cli.main(["-f",str(tmp_path/"work"),"-p","8123","--headless"]) == 0
    assert calls["port"] == 8123 and calls["browser"] is False and len(calls["token"]) > 10
    from fidopower import settings # pylint: disable=import-outside-toplevel
    assert settings.load()["folder"] == str(tmp_path/"work")

def test_build_app():
    assert callable(cli.build("token"))
    assert os.path.exists(cli.APP)
