"""marimo servers for the Run and Edit buttons

`launch()` starts `marimo run FOLDER` or `marimo edit FOLDER` as a
separate local server for a submodule folder and returns its URL. One
server is kept per mode and folder: pressing the button again returns the
running server. `stop_all()` stops every server started here; the
application calls it when it exits.

Each server listens on `127.0.0.1` on a free port and requires a random
access token, which is part of the returned URL.

Examples
--------

    >>> from fidopower import launcher
    >>> url = launcher.launch("run","/tmp/ex/projects/demo/library-weather")
    >>> url.split("?")[0]
    'http://127.0.0.1:49847/'
    >>> launcher.stop_all()

(the port is chosen when the server starts)
"""

import os
import sys
import socket
import secrets
import subprocess
import logging
import atexit

_logger = logging.getLogger(__file__)

MODES = ("run","edit")
"""marimo commands the launcher can start"""

_servers:dict[tuple[str,str],tuple[subprocess.Popen,str]] = {}

def _free_port() -> int:
    """@private A TCP port that is free on 127.0.0.1"""
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1",0))
        return sock.getsockname()[1]

def command(mode:str,folder:str,port:int) -> list[str]:
    """The command line that `launch()` runs (the access token is written to its standard input)"""
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, not '{mode}'")
    return [sys.executable,"-m","marimo","-q",mode,folder,"--host","127.0.0.1",
        "--port",str(port),"--headless","--token-password-file","-"]

def launch(mode:str,folder:str) -> str:
    """Start (or reuse) a marimo server in `mode` for `folder` and return its URL

    Arguments
    ---------

      - `mode`: `run` or `edit`

      - `folder`: folder holding the marimo notebooks

    Exceptions
    ----------

      - `ValueError`: `mode` is not `run` or `edit`

      - `FileNotFoundError`: `folder` does not exist
    """
    folder = os.path.abspath(folder)
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, not '{mode}'")
    if not os.path.isdir(folder):
        raise FileNotFoundError(f"{folder} is not a folder")
    key = (mode,folder)
    if key in _servers:
        process,url = _servers[key]
        if process.poll() is None:
            return url
        del _servers[key]
    port = _free_port()
    token = secrets.token_urlsafe(16)
    process = subprocess.Popen(command(mode,folder,port),cwd=folder, # pylint: disable=consider-using-with
        stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,text=True)
    process.stdin.write(token)
    process.stdin.close()
    url = f"http://127.0.0.1:{port}/?access_token={token}"
    _servers[key] = (process,url)
    _logger.debug("started marimo %s for %s on port %d (pid %d)",mode,folder,port,process.pid)
    return url

def running() -> list[tuple[str,str,str]]:
    """Servers still running as `(mode, folder, url)` tuples"""
    return [(mode,folder,url) for (mode,folder),(process,url) in _servers.items()
        if process.poll() is None]

def stop(mode:str,folder:str):
    """Stop the server started for `mode` and `folder`, if any"""
    item = _servers.pop((mode,os.path.abspath(folder)),None)
    if item:
        process = item[0]
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(5)
            except subprocess.TimeoutExpired:
                process.kill()

def stop_all():
    """Stop every server started by `launch()`"""
    for mode,folder in list(_servers):
        stop(mode,folder)

atexit.register(stop_all)
