"""Jednostavno lokalno pokretanje. Render koristi Gunicorn."""
import argparse
from decimal import InvalidOperation
import sqlite3
from threading import Timer
import webbrowser

from werkzeug.serving import make_server

from .app import create_app


def main():
    parser = argparse.ArgumentParser(description="Pokreni Čistu Podgoricu lokalno.")
    parser.add_argument("--port", type=int, default=5000)
    parser.add_argument("--bez-browsera", action="store_true")
    parser.add_argument("--bez-pauze", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Port mora biti između 1 i 65535.")
    try:
        server = make_server("127.0.0.1", args.port, create_app(), threaded=True)
    except (ValueError, InvalidOperation, OSError, sqlite3.Error) as error:
        parser.exit(1, f"Pokretanje nije uspjelo: {error}\n")
    address = f"http://127.0.0.1:{args.port}"
    print(f"Čista Podgorica radi na {address} (Ctrl+C za kraj).", flush=True)
    if not args.bez_browsera:
        opener = Timer(.25, webbrowser.open, args=(address,))
        opener.daemon = True
        opener.start()
    try:
        server.serve_forever()
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
