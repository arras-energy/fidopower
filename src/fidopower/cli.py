"""Command line interface

See `fidopower` for the command syntax.

The command serves the main page (`fidopower/app.py`) in marimo run mode
on a local port, protected by a random access token, and opens it in a
browser. The page's Exit button stops this server: the command records its
process id in the environment variable `FIDOPOWER_SERVER_PID`, which the
page reads.

Examples
--------

    fidopower --folder ~/arras-projects --port 8090

outputs

    FIDOpower is at http://127.0.0.1:8090/?access_token=...
"""

import os
import sys
import secrets
import argparse
import logging
import warnings
import threading
import webbrowser

from fidopower import settings

_logger = logging.getLogger(__file__)

DEFAULT_PORT = 8090
"""Default port of the main page (arras uses 8070)"""

APP = os.path.join(os.path.dirname(__file__),"app.py")
"""Path of the main page notebook"""

def build(token:str):
    """@private The ASGI application serving the main page with access token `token`"""
    import marimo # pylint: disable=import-outside-toplevel
    return marimo.create_asgi_app(quiet=True,token=token).with_app(path="",root=APP).build()

def serve(host:str,port:int,token:str,browser:bool) -> int:
    """@private Serve the main page until it is stopped (Exit button, Ctrl-C, or SIGTERM)"""
    import uvicorn # pylint: disable=import-outside-toplevel
    os.environ["FIDOPOWER_SERVER_PID"] = str(os.getpid())
    url = f"http://{host}:{port}/?access_token={token}"
    print(f"FIDOpower is at {url}",flush=True)
    if browser:
        threading.Timer(1.5,webbrowser.open,args=(url,),kwargs={"new":2}).start()
    uvicorn.run(build(token),host=host,port=port,log_level="warning")
    return 0

def main(argv:list[str]|None=None) -> int:
    """Command line entry point

    Arguments
    ---------

      - `argv`: command line arguments (default `sys.argv[1:]`)

    Returns
    -------

      - `int`: exit code (0 on success)
    """
    parser = argparse.ArgumentParser(prog="fidopower",
        description="FIDOpower tool environment for Arras Energy",
        epilog="See https://github.com/arras-energy/fidopower for full documentation.")
    parser.add_argument("-f","--folder",help="working folder (default: last used, or $ARRAS_PROJECTS or ~/arras-projects)")
    parser.add_argument("-p","--port",type=int,default=DEFAULT_PORT,help=f"port of the main page (default {DEFAULT_PORT})")
    parser.add_argument("--host",default="127.0.0.1",help="host address to listen on (default 127.0.0.1)")
    parser.add_argument("--headless",action="store_true",help="do not open a browser")
    parser.add_argument("--edit",action="store_true",help="open the main page in marimo edit mode (development; Exit does not stop the server)")
    parser.add_argument("-V","--version",action="store_true",help="print the version and exit")
    parser.add_argument("-d","--debug",action="store_true",help="enable debug logging and traceback on exceptions")
    parser.add_argument("-w","--warning",action="store_true",help="enable warning messages from python")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.DEBUG if args.debug else logging.WARNING)
    if not args.warning:
        warnings.simplefilter("ignore")

    try:
        if args.version:
            from fidopower import __version__ # pylint: disable=import-outside-toplevel
            print(__version__)
            return 0
        if args.folder:
            folder = os.path.abspath(os.path.expanduser(args.folder))
            if os.path.exists(folder) and not os.path.isdir(folder):
                raise NotADirectoryError(f"{folder} is not a folder")
            settings.use_folder(folder)
        if args.edit:
            os.execv(sys.executable,[sys.executable,"-m","marimo","edit",APP,
                "--host",args.host,"--port",str(args.port)]+(["--headless"] if args.headless else []))
        return serve(args.host,args.port,secrets.token_urlsafe(16),not args.headless)
    except Exception as err: # pylint: disable=broad-exception-caught
        if args.debug:
            raise
        print(f"ERROR [fidopower]: {err}",file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
