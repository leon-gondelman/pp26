"""Comparison of stage 5 with rustc on the example programs.   python3 -m tests.differential
The same on the programs of the exercise sheet:                python3 -m tests.differential --exercises

Each example is translated to a Rust file (the functions of Σ that it calls,
then the program as the body of a function) and compiled without being run.
Stage 5 and rustc agree when both accept or both reject.
"""
import pathlib, shutil, subprocess, sys, tempfile
from tests.examples import *
from checkers.rust import rust_fn

def rust_source(e):
    return (''.join(rust_fn(n, *FUNS[n]) for n in e['sigs'])
            + rust_fn('example', ([], [], e['ret']), [], e['e']) + 'fn main() {}\n')

def rustc_accepts(rustc, source, folder):
    path = pathlib.Path(folder) / 'case.rs'
    path.write_text(source)
    r = subprocess.run([rustc, '--edition=2024', '--emit=metadata', '-o', str(path.with_suffix('.rmeta')), str(path)],
                       capture_output=True, text=True)
    return r.returncode == 0, r.stderr

def main():
    rustc = shutil.which('rustc')
    if not rustc:
        print('not run: rustc is not installed'); return 2
    programs, word = (EXERCISES, 'exercise programs') if '--exercises' in sys.argv else (EXAMPLES, 'examples')
    different = 0
    with tempfile.TemporaryDirectory() as folder:
        for e in programs:
            ok, stderr = rustc_accepts(rustc, rust_source(e), folder)
            mini = run(e, 5)['verdict']
            same = (mini == 'A') == ok
            print(f"{e['key']:20} stage 5: {mini}   rustc: {'A' if ok else 'R'}   {'agree' if same else 'DIFFERENT'}")
            if not same: different += 1; print(stderr)
    print(f'{len(programs) - different} of {len(programs)} {word} agree with rustc')
    return 1 if different else 0

if __name__ == '__main__':
    sys.exit(main())
