"""Tests of fidopower.settings and fidopower.launcher"""

import os
import sys
import time
import urllib.request
import pytest

from fidopower import settings, launcher

def test_defaults(tmp_path):
    data = settings.load()
    assert data["folder"] == str(tmp_path/"projects") == settings.default_folder()
    assert data["recent"] == [data["folder"]] and data["sources"] == {}

def test_recent(tmp_path):
    for i in range(settings.MAX_RECENT+3):
        settings.use_folder(str(tmp_path/f"f{i}"))
    data = settings.load()
    assert data["folder"] == str(tmp_path/f"f{settings.MAX_RECENT+2}")
    assert len(data["recent"]) == settings.MAX_RECENT and data["recent"][0] == data["folder"]
    settings.use_folder(str(tmp_path/"f5"))
    assert settings.load()["recent"][0] == str(tmp_path/"f5")
    assert settings.load()["recent"].count(str(tmp_path/"f5")) == 1
    settings.set_source("data","/x")
    assert settings.load()["sources"] == {"data":"/x"}

def test_corrupt_settings(tmp_path):
    with open(settings.settings_file(),"w",encoding="utf-8") as fh:
        fh.write("[1,2")
    assert settings.load()["folder"] == settings.default_folder()

def test_command():
    cmd = launcher.command("edit","/tmp/x",1234)
    assert cmd[:3] == [sys.executable,"-m","marimo"] and "edit" in cmd and "1234" in cmd
    assert cmd[-2:] == ["--token-password-file","-"] # the token is passed on standard input
    with pytest.raises(ValueError):
        launcher.command("export","/tmp/x",1)

def test_launch_errors(tmp_path):
    with pytest.raises(ValueError):
        launcher.launch("export",str(tmp_path))
    with pytest.raises(FileNotFoundError):
        launcher.launch("run",str(tmp_path/"missing"))

def test_launch_run(tmp_path):
    with open(tmp_path/"app.py","w",encoding="utf-8") as fh:
        fh.write("import marimo\napp = marimo.App()\n\n@app.cell\ndef _():\n    return\n")
    url = launcher.launch("run",str(tmp_path))
    try:
        assert url.startswith("http://127.0.0.1:") and "access_token=" in url
        assert launcher.launch("run",str(tmp_path)) == url # reused
        assert launcher.running() == [("run",str(tmp_path),url)]
        for _ in range(60):
            try:
                with urllib.request.urlopen(url,timeout=2) as response:
                    assert response.status == 200
                    break
            except OSError:
                time.sleep(0.5)
        else:
            pytest.fail("marimo run server did not answer")
    finally:
        launcher.stop_all()
    assert launcher.running() == []
