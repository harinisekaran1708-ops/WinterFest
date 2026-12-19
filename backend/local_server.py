"""Local development API (no AWS needed).  Run:  python local_server.py"""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlparse

os.environ.setdefault("APP_MODE", "local")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import config, localutil  # noqa: E402
from common.router import make_handler  # noqa: E402

API = make_handler(localutil.all_routes())
MAX_BODY = 6 * 1024 * 1024


class Server(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type,Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,PUT,DELETE,OPTIONS")

    def _file_path(self, url):
        key = url.path[len("/local-files/"):]
        full = os.path.abspath(os.path.join(config.LOCAL_FILES_DIR, key))
        return full if full.startswith(os.path.abspath(config.LOCAL_FILES_DIR)) else None

    def _api(self):
        url = urlparse(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            self.send_response(413); self._cors(); self.end_headers(); return
        raw = self.rfile.read(length) if length else b""
        body = raw.decode("utf-8", "replace") if raw else None
        if url.path.startswith("/local-files/"):
            full = self._file_path(url)
            if not full:
                self.send_response(400); self._cors(); self.end_headers(); return
            if self.command == "PUT":
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "wb") as f:
                    f.write(raw)
                self.send_response(200); self._cors(); self.end_headers(); return
            if os.path.exists(full):
                self.send_response(200); self._cors()
                self.send_header("Content-Type", "image/" + full.rsplit(".", 1)[-1]); self.end_headers()
                self.wfile.write(open(full, "rb").read()); return
            self.send_response(404); self._cors(); self.end_headers(); return
        event = {"httpMethod": self.command, "path": url.path, "headers": dict(self.headers), "body": body,
                 "queryStringParameters": dict(parse_qsl(url.query)) or None}
        res = API(event)
        data = res["body"].encode()
        self.send_response(res["statusCode"])
        for k, v in res["headers"].items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = do_PUT = do_DELETE = do_OPTIONS = _api

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.command, self.path))


if __name__ == "__main__":
    if localutil.seed():
        print("Seeded demo data. Demo password for every account: " + localutil.DEMO_PASSWORD)
    port = int(os.environ.get("PORT", "8000"))
    print(f"WinterFest local API on http://localhost:{port}  (APP_MODE=local)")
    ThreadingHTTPServer(("0.0.0.0", port), Server).serve_forever()
