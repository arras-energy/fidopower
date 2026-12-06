"""Tests of fidopower.catalog (no network: the REST API reader is replaced)"""

import pytest

from fidopower import catalog
from fidopower.catalog import find, parse_source, CatalogError, KINDS, DEFAULT_SOURCE
from fidopower._test.conftest import make_repo

def test_kinds():
    assert {k:v["prefix"] for k,v in KINDS.items()} == \
        {"library":"library-","data":"data-","analytics":"analytics-"}
    assert KINDS["analytics"]["empty"] == "No analysis repositories found."
    assert DEFAULT_SOURCE == "https://github.com/arras-energy"

def test_parse_source(tmp_path):
    assert parse_source(str(tmp_path)) == ("folder",str(tmp_path),"")
    assert parse_source("https://github.com/arras-energy/") == ("github","github.com","arras-energy")
    assert parse_source("https://gitlab.com/group/sub") == ("gitlab","gitlab.com","group/sub")
    for bad in ["","https://example.com/x","https://github.com/a/b","/no/such/folder"]:
        with pytest.raises(CatalogError):
            parse_source(bad)

def test_folder(tmp_path):
    make_repo(tmp_path/"library-b")
    make_repo(tmp_path/"library-a")
    make_repo(tmp_path/"data-x")
    (tmp_path/"library-notrepo").mkdir()
    repos = find(str(tmp_path),"library-")
    assert [r.name for r in repos] == ["library-a","library-b"]
    assert repos[0].url == str(tmp_path/"library-a")
    assert find(str(tmp_path),"analytics-") == []

def test_github(monkeypatch):
    calls = []
    def fake(url,**kwargs):
        calls.append(url)
        if "/orgs/" in url:
            return None # not an organization: falls back to the user API
        if url.endswith("&page=1"):
            return [{"name":f"data-{i:03d}","clone_url":f"https://github.com/u/data-{i:03d}.git"} for i in range(99)] \
                + [{"name":"other","clone_url":"x"}]
        return [{"name":"data-zz","html_url":"https://github.com/u/data-zz","description":"last"},
            {"name":"data-old","clone_url":"y","archived":True}]
    monkeypatch.setattr(catalog,"_fetch_json",fake)
    repos = find("https://github.com/u","data-")
    assert len(repos) == 100 and repos[-1].url == "https://github.com/u/data-zz.git"
    assert repos[-1].description == "last"
    assert any("/users/u/repos" in x and "page=2" in x for x in calls)

def test_github_missing(monkeypatch):
    monkeypatch.setattr(catalog,"_fetch_json",lambda url,**kw:None)
    with pytest.raises(CatalogError):
        find("https://github.com/nobody","library-")

def test_gitlab(monkeypatch):
    seen = {}
    def fake(url,**kwargs):
        seen.update(kwargs,url=url)
        return [{"path":"analytics-a","http_url_to_repo":"https://gitlab.com/g/analytics-a.git"},
            {"path":"x","http_url_to_repo":""}]
    monkeypatch.setenv("GITLAB_TOKEN","secret")
    monkeypatch.setattr(catalog,"_fetch_json",fake)
    repos = find("https://gitlab.com/g/sub","analytics-")
    assert [r.name for r in repos] == ["analytics-a"]
    assert "/groups/g%2Fsub/projects" in seen["url"] and seen["token"] == "secret"
    assert seen["header"] == "PRIVATE-TOKEN"

def test_unreachable(monkeypatch):
    def fail(url,**kwargs):
        raise CatalogError("cannot read")
    monkeypatch.setattr(catalog,"_fetch_json",fail)
    with pytest.raises(CatalogError):
        find("https://github.com/arras-energy","library-")
