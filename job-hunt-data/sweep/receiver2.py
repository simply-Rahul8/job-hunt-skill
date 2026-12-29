import json, os, re, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OUT = os.environ.get('JH_INGEST') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ingest')
os.makedirs(OUT, exist_ok=True)
DONE = b"<!doctype html><meta charset=utf-8><title>saved</title><body style='font:16px system-ui'>%s<script>setTimeout(function(){history.back()},120)</script>"

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def handle_one_request(self):          # same as the stdlib, but accepts request lines up to 4 MB
        try:
            self.raw_requestline = self.rfile.readline(4_000_000)
            if not self.raw_requestline:
                self.close_connection = True; return
            if not self.parse_request(): return
            getattr(self, 'do_' + self.command)()
            self.wfile.flush()
        except Exception:
            self.close_connection = True

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        if u.path != '/ingest':
            self.send_response(200); self.send_header('Content-Type', 'text/html'); self.end_headers(); self.wfile.write(DONE % b'receiver ready'); return
        q = urllib.parse.parse_qs(u.query, keep_blank_values=True)
        name = re.sub(r'[^A-Za-z0-9_.-]', '_', (q.get('name') or ['unnamed'])[0])
        data = (q.get('d') or [''])[0]
        try:
            json.loads(data)
            open(os.path.join(OUT, name + '.json'), 'w', encoding='utf-8').write(data)
            msg = ('saved %s (%d chars)' % (name, len(data))).encode()
        except Exception as e:
            msg = ('bad payload for %s: %s' % (name, e)).encode()
        self.send_response(200); self.send_header('Content-Type', 'text/html'); self.end_headers(); self.wfile.write(DONE % msg)

ThreadingHTTPServer(('127.0.0.1', 8767), H).serve_forever()
