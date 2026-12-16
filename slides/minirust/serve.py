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
import json, os, re, shutil, subprocess, sys, tempfile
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
        r = subprocess.run([rustc, '--edition=2024', '-A', 'warnings', '--emit=metadata', '-o', str(p.with_suffix('.rmeta')), str(p)],
                           capture_output=True, text=True, timeout=20)
    return {'verdict': 'A' if r.returncode == 0 else 'R', 'message': r.stderr or 'rustc compiles the program.', 'source': source}

# A page served from this machine by another server (a deck, the lab page) may ask for a verdict too.
LOCAL_ORIGIN = re.compile(r'^https?://(localhost|127\.0\.0\.1)(:\d+)?$')
PORTS = (8000, 8001, 8002)      # the playground looks for the server on these, in this order

class Handler(SimpleHTTPRequestHandler):
    def allowed(self):
        origin = self.headers.get('Origin')
        return origin is None or bool(LOCAL_ORIGIN.match(origin))

    def cors(self):
        if self.headers.get('Origin'):
            self.send_header('Access-Control-Allow-Origin', self.headers['Origin']); self.send_header('Vary', 'Origin')

    def do_OPTIONS(self):
        if self.path not in ('/check', '/rustc') or not self.allowed(): self.send_error(403); return
        self.send_response(204); self.cors()
        self.send_header('Access-Control-Allow-Methods', 'POST'); self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Content-Length', '0'); self.end_headers()

    def translate_path(self, path):
        prefix = '/vendor/'
        clean = unquote(path.split('?')[0].split('#')[0])
        if clean.startswith(prefix):
            target = (VENDOR / clean[len(prefix):]).resolve()
            if VENDOR.resolve() in target.parents: return str(target)
        return super().translate_path(path)

    def do_POST(self):
        if self.path not in ('/check', '/rustc'): self.send_error(404); return
        if not self.allowed(): self.send_error(403); return
        try:
            n = int(self.headers.get('Content-Length', 0))
            if not 0 < n <= 20000: raise ValueError('request too large')
            q = json.loads(self.rfile.read(n))
            result = check_request(q) if self.path == '/check' else compare(q)
        except (ValueError, KeyError, TypeError, RecursionError, subprocess.TimeoutExpired) as err:
            result = {'verdict': 'S', 'message': str(err), 'trace': []}
        result['server'] = 'mini-rust'      # the playground accepts an answer of this server only
        body = json.dumps(result).encode()
        self.send_response(200); self.send_header('Content-Type', 'application/json'); self.cors()
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

    def log_message(self, *args): pass

if __name__ == '__main__':
    os.chdir(ROOT)
    # Without an argument: the first free port of PORTS, so that a port taken by another program is no obstacle.
    for port in ([int(sys.argv[1])] if len(sys.argv) > 1 else PORTS):
        try: server = ThreadingHTTPServer(('127.0.0.1', port), Handler); break
        except OSError: print(f'port {port} is taken by another program', flush=True)
    else: sys.exit('no free port: give one, as in  python3 serve.py 8010')
    print(f'playground: http://127.0.0.1:{port}/playground/index.html\n'
          f'page:       http://127.0.0.1:{port}/index.html\nCtrl-C stops the server.', flush=True)
    server.serve_forever()
