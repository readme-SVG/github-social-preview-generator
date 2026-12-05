"""Serve RepoCard Studio with conservative static-file and browser policies."""

from __future__ import annotations

import argparse
import logging
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

HOST = "0.0.0.0"
PORT = 8000
ROOT_DIR = Path(__file__).resolve().parent

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)


def is_public_path(request_path: str, resolved_path: Path) -> bool:
    """Return whether a resolved request path belongs to the public app tree."""
    decoded_path = unquote(urlsplit(request_path).path)
    if any(part.startswith(".") for part in decoded_path.split("/")):
        return False

    try:
        relative_path = resolved_path.resolve().relative_to(ROOT_DIR)
    except ValueError:
        return False
    return not any(part.startswith(".") for part in relative_path.parts)


class AppRequestHandler(SimpleHTTPRequestHandler):
    """Serve public project files while keeping repository metadata private."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT_DIR), **kwargs)

    def _is_allowed_path(self) -> bool:
        """Reject hidden paths, directory traversal, and symlinks outside the app."""
        path = urlsplit(self.path).path
        candidate = Path(super().translate_path(path))
        return is_public_path(self.path, candidate)

    def send_head(self):
        if not self._is_allowed_path():
            self.send_error(404, "File not found")
            return None
        return super().send_head()

    def list_directory(self, path):
        self.send_error(404, "Directory listing is disabled")
        return None

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; "
            "base-uri 'self'; "
            "form-action 'self'; "
            "object-src 'none'; "
            "connect-src 'self' https://api.github.com; "
            "img-src 'self' data: blob:; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "font-src 'self' data:",
        )
        super().end_headers()

    def log_message(self, format, *args):
        logger.info("%s - %s", self.client_address[0], format % args)


def run() -> None:
    parser = argparse.ArgumentParser(description="Serve RepoCard Studio locally.")
    parser.add_argument(
        "--host",
        default=HOST,
        help=f"Address to bind the server (default: {HOST})",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=PORT,
        help=f"Port to bind the server (default: {PORT})",
    )
    args = parser.parse_args()

    if not 1 <= args.port <= 65535:
        parser.error("Port must be between 1 and 65535")

    try:
        server = ThreadingHTTPServer((args.host, args.port), AppRequestHandler)
    except OSError as error:
        parser.exit(1, f"Could not start the server: {error}\n")

    logger.info("Serving RepoCard Studio at http://%s:%s", args.host, args.port)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Server shutdown requested.")
    finally:
        server.server_close()
        logger.info("Server stopped.")


if __name__ == "__main__":
    run()
