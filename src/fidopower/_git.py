"""@private Git command runner

All git calls of the package go through `run()`, so they share the same
environment (no terminal prompts) and the same error type.
"""

import os
import subprocess
import logging

_logger = logging.getLogger(__file__)

TIMEOUT = 600
"""Seconds before a git command is stopped (clones and pushes can be slow)"""

class GitError(Exception):
    """Raised when a git command fails; the message is git's own error text"""

def run(*args:str,cwd:str|None=None,check:bool=True,timeout:float=TIMEOUT) -> str:
    """Run `git ARGS...` and return its standard output, stripped

    Arguments
    ---------

      - `args`: git arguments (e.g. `"status","--porcelain"`)

      - `cwd`: folder in which git runs

      - `check`: raise `GitError` when git exits with a nonzero code; when
        false, a failed command returns an empty string

      - `timeout`: seconds before the command is stopped

    Returns
    -------

      - `str`: standard output with surrounding whitespace removed

    Exceptions
    ----------

      - `GitError`: git failed (and `check` is true), was not found, or timed out
    """
    env = dict(os.environ)
    env["GIT_TERMINAL_PROMPT"] = "0" # never wait for a password on a terminal
    env.setdefault("GIT_ASKPASS","echo") # credential helpers still work
    cmd = ["git",*args]
    _logger.debug("running %s in %s",cmd,cwd)
    try:
        result = subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,
            text=True,timeout=timeout,check=False)
    except FileNotFoundError as err:
        raise GitError("git is not installed or not on the PATH") from err
    except subprocess.TimeoutExpired as err:
        raise GitError(f"git {args[0]} timed out after {timeout} seconds") from err
    if check and result.returncode != 0:
        message = (result.stderr or result.stdout).strip()
        raise GitError(message or f"git {' '.join(args)} failed with code {result.returncode}")
    return result.stdout.strip() if result.returncode == 0 else ""

def is_repository(path:str) -> bool:
    """Check whether `path` is the top folder of a git repository (has `.git`)"""
    return os.path.isdir(path) and os.path.exists(os.path.join(path,".git"))
