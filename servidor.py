# Mini servidor local para a cópia offline. Só precisa do Python 3 (sem pacotes extras).
# Uso: python servidor.py   (porta padrão 8000; mude com a variável PORT)
import json
import os
import re
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("PORT", "8000"))

with open(os.path.join(ROOT, "_meta.json"), encoding="utf-8") as f:
    META = json.load(f)
START = META.get("startPath") or "/"
FILES = META["files"]


def lookup(p):
    if p in FILES:
        return FILES[p]
    if len(p) > 1 and p.endswith("/") and p[:-1] in FILES:
        return FILES[p[:-1]]
    return None


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def _not_found(self, p):
        body = ("Não salvo offline: " + p).encode("utf-8")
        self.send_response(404)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _serve(self):
        p = unquote(urlparse(self.path).path) or "/"

        if p == "/" and START != "/":
            self.send_response(302)
            self.send_header("Location", START)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return

        entry = lookup(p)
        if not entry and "text/html" in (self.headers.get("Accept") or ""):
            entry = lookup(START)  # rotas de SPA
        if not entry:
            return self._not_found(p)

        file_path = os.path.join(ROOT, entry["file"])
        if not os.path.isfile(file_path):
            return self._not_found(p)

        size = os.path.getsize(file_path)
        start, end, status = 0, size - 1, 200
        m = re.match(r"^bytes=(\d*)-(\d*)$", self.headers.get("Range") or "")
        if m and (m.group(1) or m.group(2)):
            if m.group(1) == "":
                start = max(0, size - int(m.group(2)))
            else:
                start = int(m.group(1))
                if m.group(2):
                    end = min(int(m.group(2)), size - 1)
            if start > end or start >= size:
                self.send_response(416)
                self.send_header("Content-Range", "bytes */%d" % size)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            status = 206

        length = end - start + 1
        self.send_response(status)
        self.send_header("Content-Type", entry.get("type") or "application/octet-stream")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Accept-Ranges", "bytes")
        if status == 206:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.send_header("Content-Length", str(length))
        self.end_headers()
        if self.command == "HEAD":
            return
        with open(file_path, "rb") as fh:
            fh.seek(start)
            remaining = length
            while remaining > 0:
                chunk = fh.read(min(65536, remaining))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    break
                remaining -= len(chunk)

    do_GET = _serve
    do_HEAD = _serve
    do_POST = _serve


if __name__ == "__main__":
    url = "http://localhost:%d" % PORT
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print("Site offline rodando em %s  (Ctrl+C para parar)" % url)
    threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
