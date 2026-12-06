"""User settings: working folder and recent folders

Settings are kept per user in `~/.fidopower/settings.json` (or the file
named by the `FIDOPOWER_SETTINGS` environment variable):

  - `folder`: the current working folder;

  - `recent`: recently used working folders, most recent first (at most
    `MAX_RECENT`);

  - `sources`: the folder or URL last entered in each of the Libraries,
    Data and Analytics tabs.

The default working folder is the `arras` projects folder:
`$ARRAS_PROJECTS`, or `~/arras-projects`.

Examples
--------

    >>> from fidopower import settings
    >>> settings.use_folder("/tmp/ex/projects")
    '/tmp/ex/projects'
    >>> settings.load()["recent"][0]
    '/tmp/ex/projects'
"""

import os
import json
import logging

_logger = logging.getLogger(__file__)

MAX_RECENT = 10
"""Number of recent working folders kept"""

def settings_file() -> str:
    """Path of the settings file (`$FIDOPOWER_SETTINGS` or `~/.fidopower/settings.json`)"""
    return os.path.expanduser(os.environ.get("FIDOPOWER_SETTINGS")
        or os.path.join("~",".fidopower","settings.json"))

def default_folder() -> str:
    """Default working folder: `$ARRAS_PROJECTS` or `~/arras-projects`"""
    return os.path.abspath(os.path.expanduser(os.environ.get("ARRAS_PROJECTS")
        or os.path.join("~","arras-projects")))

def load() -> dict:
    """Read the settings, filling in defaults for missing entries"""
    try:
        with open(settings_file(),encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data,dict):
            data = {}
    except (OSError,ValueError):
        data = {}
    data.setdefault("folder",default_folder())
    recent = [x for x in data.get("recent",[]) if isinstance(x,str)]
    if data["folder"] not in recent:
        recent.insert(0,data["folder"])
    data["recent"] = recent[:MAX_RECENT]
    if not isinstance(data.get("sources"),dict):
        data["sources"] = {}
    return data

def save(data:dict):
    """Write the settings"""
    path = settings_file()
    os.makedirs(os.path.dirname(path),exist_ok=True)
    with open(path+".tmp","w",encoding="utf-8") as fh:
        json.dump(data,fh,indent=2)
    os.replace(path+".tmp",path)

def use_folder(folder:str) -> str:
    """Make `folder` the current working folder, move it to the top of the
    recent list, and return its absolute path"""
    folder = os.path.abspath(os.path.expanduser(folder))
    data = load()
    data["folder"] = folder
    data["recent"] = [folder]+[x for x in data["recent"] if x != folder][:MAX_RECENT-1]
    save(data)
    return folder

def set_source(kind:str,source:str):
    """Remember the source entered in the tab of `kind` (`library`, `data`, `analytics`)"""
    data = load()
    data["sources"][kind] = source
    save(data)
