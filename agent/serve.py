#!/usr/bin/env python3
"""Serves the show, read-only, on port 8080. Folder listings and dotfiles stay hidden."""
import http.server, os, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "show")
class H(http.server.SimpleHTTPRequestHandler):
    part = None
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".glb": "model/gltf-binary", ".js": "text/javascript", ".mp3": "audio/mpeg", ".wav": "audio/wav"}
    def __init__(self, *a): super().__init__(*a, directory=ROOT)
    def list_directory(self, path): self.send_error(404)
    def send_head(self):
        if "/." in self.path or "%2e" in self.path.lower(): self.send_error(404); return None
        return super().send_head()
    def send_response(self, code, message=None):      # Safari only plays sound from servers that can send part of a file
        path = self.translate_path(self.path); m = re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range", "") if getattr(self, "headers", None) else "")
        self.part = None
        if code == 200 and m and any(m.groups()) and os.path.isfile(path):
            size = os.path.getsize(path); a, b = m.groups(); lo = int(a) if a else max(0, size - int(b)); hi = min(int(b), size - 1) if a and b else size - 1
            if lo <= hi: self.part = (lo, hi, size); code = 206
        super().send_response(code, message)
    def send_header(self, k, v):
        if self.part and k.lower() == "content-length": v = str(self.part[1] - self.part[0] + 1); super().send_header("Content-Range", "bytes %d-%d/%d" % self.part)
        super().send_header(k, v)
    def copyfile(self, src, out):
        if not self.part: return super().copyfile(src, out)
        src.seek(self.part[0]); left = self.part[1] - self.part[0] + 1
        while left and (b := src.read(min(left, 65536))): out.write(b); left -= len(b)
    def end_headers(self):
        self.send_header("Accept-Ranges", "bytes"); self.send_header("Cache-Control", "no-cache" if self.path.split("?")[0].endswith(("/", ".json", ".html", ".js", ".css")) else "public, max-age=86400"); self.send_header("X-Content-Type-Options", "nosniff"); super().end_headers()
    def log_message(self, *a): pass
if __name__ == "__main__": http.server.ThreadingHTTPServer(("0.0.0.0", 8080), H).serve_forever()
