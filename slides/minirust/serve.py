"""Local server of the playground.   python3 serve.py [port]

The server answers on this machine only (127.0.0.1). It serves the files of
this folder and two requests of the playground:
    POST /check   {source, stage}   the verdict of one stage and its derivation record
    POST /rustc   {source}          the verdict of rustc on the translation to Rust
rustc compiles the translation and never runs it.
"""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote
import json, os, shutil, subprocess, sys, tempfile
from checkers.api import check_request
from checkers.parser import parse
from checkers.rust import rust_fn
from checkers.syntax import show
from tests.examples import FUNS

ROOT = Path(__file__).resolve().parent
# The fonts and MathJax of the pages, when the folder sits inside the course repository.
VENDOR = ROOT.parent / 'vendor'

def compare(q):
    rustc = shutil.which('rustc')
    if not rustc: return {'verdict': 'U', 'message': 'rustc is not installed on this machine.'}
    source = (''.join(rust_fn(n, *f) for n, f in FUNS.items())
              + 'fn main() { let _ = {\n' + show(parse(q['source'])) + '\n}; }\n')
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'case.rs'; p.write_text(source)
        r = subprocess.run([rustc, '--edition=2024', '--emit=metadata', '-o', str(p.with_suffix('.rmeta')), str(p)],
                           capture_output=True, text=True, timeout=20)
    return {'verdict': 'A' if r.returncode == 0 else 'R', 'message': r.stderr or 'rustc compiles the program.', 'source': source}

class Handler(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        prefix = '/vendor/'
        clean = unquote(path.split('?')[0].split('#')[0])
        if clean.startswith(prefix):
            target = (VENDOR / clean[len(prefix):]).resolve()
            if VENDOR.resolve() in target.parents: return str(target)
        return super().translate_path(path)

    def do_POST(self):
        if self.path not in ('/check', '/rustc'): self.send_error(404); return
        if self.headers.get('Origin') not in (None, f'http://{self.headers.get("Host")}'):
            self.send_error(403); return
        try:
            n = int(self.headers.get('Content-Length', 0))
            if not 0 < n <= 20000: raise ValueError('request too large')
            q = json.loads(self.rfile.read(n))
            result = check_request(q) if self.path == '/check' else compare(q)
        except (ValueError, KeyError, TypeError, RecursionError, subprocess.TimeoutExpired) as err:
            result = {'verdict': 'S', 'message': str(err), 'trace': []}
        body = json.dumps(result).encode()
        self.send_response(200); self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

    def log_message(self, *args): pass

if __name__ == '__main__':
    os.chdir(ROOT)
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    print(f'playground: http://127.0.0.1:{port}/playground/index.html\n'
          f'page:       http://127.0.0.1:{port}/index.html\nCtrl-C stops the server.', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
