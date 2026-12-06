# -*- coding: utf-8 -*-
"""手元で動かして確かめるための小さなサーバー。  python devserver.py  →  http://localhost:8765/

/sleep?ms=3000 は「指定した時間だけ待ってから返事をする」だけの口で、画面を撮る道具（shot.sh）が
アニメーションの終わりを待つのに使う。
"""
import functools
import http.server
import pathlib
import socketserver
import time
import urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent


class H(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == '/sleep':
            ms = min(60000, int(urllib.parse.parse_qs(u.query).get('ms', ['1000'])[0]))
            time.sleep(ms / 1000)
            self.send_response(200)
            self.send_header('Content-Type', 'image/gif')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(b'GIF89a\x01\x00\x01\x00\x00\x00\x00;')
            return
        super().do_GET()

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *a):
        pass


class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


if __name__ == '__main__':
    S(('127.0.0.1', 8765), functools.partial(H, directory=str(ROOT))).serve_forever()
