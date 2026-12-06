"""Repository catalogs for the Libraries, Data and Analytics tabs

`find()` lists the repositories of a source whose names start with a
prefix: `library-` for libraries, `data-` for data, and `analytics-` for
analytics (see `KINDS`). A source is one of:

  - a local or network folder: its subfolders that are git repositories;

  - a GitHub organization or user URL, e.g. `https://github.com/arras-energy`
    (read with the GitHub REST API; set `GITHUB_TOKEN` to raise the
    unauthenticated limit of 60 requests per hour);

  - a GitLab group or user URL, e.g. `https://gitlab.com/GROUP` (read with
    the GitLab REST API v4 of that host; set `GITLAB_TOKEN` for private
    groups).

Examples
--------

    >>> from fidopower.catalog import find
    >>> [r.name for r in find("/tmp/ex/src","library-")]
    ['library-weather']

where `/tmp/ex/src` holds the git repositories `library-weather` and
`data-loads`. A GitHub source is given the same way, e.g.
`find("https://github.com/arras-energy","data-")`.

Caveats
-------

  - Results are not cached by this module; the application caches them per
    source and kind until the user asks for a refresh.

  - Archived GitHub repositories are left out.
"""

import os
import re
import json
import logging
import urllib.parse
import urllib.request
import urllib.error
from dataclasses import dataclass

from fidopower import _git

_logger = logging.getLogger(__file__)

DEFAULT_SOURCE = "https://github.com/arras-energy"
"""Default source of the Libraries, Data and Analytics tabs"""

KINDS = {
    "library": {"prefix":"library-","title":"Libraries","empty":"No library repositories found."},
    "data": {"prefix":"data-","title":"Data","empty":"No data repositories found."},
    "analytics": {"prefix":"analytics-","title":"Analytics","empty":"No analysis repositories found."},
}
"""Repository kinds: name prefix, tab title, and the message shown when none is found"""

TIMEOUT = 20
"""Seconds before a catalog request is abandoned"""

class CatalogError(Exception):
    """Raised when a source cannot be read"""

@dataclass
class Repository:
    """A repository listed by a catalog"""

    name:str
    """Repository name (also the submodule folder name in a project)"""

    url:str
    """Clone URL (or absolute path for a local folder)"""

    description:str=""
    """Repository description, when the source provides one"""

def _fetch_json(url:str,token:str|None=None,header:str="Authorization",scheme:str="Bearer"):
    """@private Read a JSON document from `url` (replaced by tests)"""
    request = urllib.request.Request(url,headers={"Accept":"application/json",
        "User-Agent":"fidopower"})
    if token:
        request.add_header(header,f"{scheme} {token}".strip())
    try:
        with urllib.request.urlopen(request,timeout=TIMEOUT) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        if err.code == 404:
            return None
        raise CatalogError(f"{url}: HTTP {err.code} {err.reason}") from err
    except (urllib.error.URLError,TimeoutError,OSError) as err:
        raise CatalogError(f"cannot read {url}: {getattr(err,'reason',err)}") from err
    except ValueError as err:
        raise CatalogError(f"{url} did not return JSON") from err

def _pages(url:str,**kwargs) -> list|None:
    """@private Read every page of a paginated list API (`per_page=100&page=N`)

    Returns `None` when the first page is not found (HTTP 404).
    """
    result = []
    sep = "&" if "?" in url else "?"
    for page in range(1,101):
        data = _fetch_json(f"{url}{sep}per_page=100&page={page}",**kwargs)
        if data is None:
            return None if page == 1 else result
        if not isinstance(data,list):
            raise CatalogError(f"unexpected response from {url}")
        result.extend(data)
        if len(data) < 100:
            break
    return result

def parse_source(source:str) -> tuple[str,str,str]:
    """Classify a source

    Returns
    -------

      - `str`: `folder`, `github`, or `gitlab`

      - `str`: the folder path, or the URL host

      - `str`: the owner path (organization, user, or group; empty for folders)

    Exceptions
    ----------

      - `CatalogError`: the source is not an existing folder or a GitHub or GitLab URL
    """
    source = (source or "").strip()
    path = os.path.expanduser(source)
    if source and os.path.isdir(path):
        return "folder",os.path.abspath(path),""
    match = re.match(r"^https?://([^/]+)/(.+?)/*$",source)
    if match:
        host,owner = match.groups()
        host = host.lower()
        if host in ("github.com","www.github.com") and "/" not in owner:
            return "github","github.com",owner
        if "gitlab" in host:
            return "gitlab",host,owner
    raise CatalogError(f"'{source}' is not a folder or a GitHub organization or GitLab group URL")

def _find_folder(folder:str,prefix:str) -> list[Repository]:
    result = []
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder,name)
        if name.startswith(prefix) and _git.is_repository(path):
            result.append(Repository(name,path))
    return result

def _find_github(owner:str,prefix:str) -> list[Repository]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    quoted = urllib.parse.quote(owner)
    repos = _pages(f"https://api.github.com/orgs/{quoted}/repos?type=public",token=token)
    if repos is None:
        repos = _pages(f"https://api.github.com/users/{quoted}/repos",token=token)
    if repos is None:
        raise CatalogError(f"GitHub organization or user '{owner}' not found")
    return [Repository(x["name"],x.get("clone_url") or x["html_url"]+".git",x.get("description") or "")
        for x in repos if x.get("name","").startswith(prefix) and not x.get("archived")]

def _find_gitlab(host:str,owner:str,prefix:str) -> list[Repository]:
    token = os.environ.get("GITLAB_TOKEN")
    kwargs = {"token":token,"header":"PRIVATE-TOKEN","scheme":""}
    api = f"https://{host}/api/v4"
    quoted = urllib.parse.quote(owner,safe="")
    repos = _pages(f"{api}/groups/{quoted}/projects?archived=false",**kwargs)
    if repos is None:
        repos = _pages(f"{api}/users/{quoted}/projects?archived=false",**kwargs)
    if repos is None:
        raise CatalogError(f"GitLab group or user '{owner}' not found on {host}")
    return [Repository(x["path"],x.get("http_url_to_repo",""),x.get("description") or "")
        for x in repos if x.get("path","").startswith(prefix)]

def find(source:str,prefix:str) -> list[Repository]:
    """Repositories of `source` whose names start with `prefix`, sorted by name

    Arguments
    ---------

      - `source`: a folder, a GitHub organization or user URL, or a GitLab
        group or user URL (see `parse_source()`)

      - `prefix`: repository name prefix, e.g. `library-`

    Exceptions
    ----------

      - `CatalogError`: the source cannot be classified or read
    """
    kind,where,owner = parse_source(source)
    if kind == "folder":
        repos = _find_folder(where,prefix)
    elif kind == "github":
        repos = _find_github(owner,prefix)
    else:
        repos = _find_gitlab(where,owner,prefix)
    return sorted(repos,key=lambda x:x.name.lower())
