"""Offline review fixture: exact public β272 -> β285 + pinned Codex #118 RC272.
No network, no DB, no publish. Never pass this output to a deployment tool.
"""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
RC272_INDEX = 'ec7af7ccc75ce8deac8ca69ea50ec9e7985a608f1da9e4979f8e195e7941a8e0'
MERGED_INDEX = 'f0a643298d077fe03b5c1b2cf6141a6fc22cf0081ee6ee16705f8d59222f61ea'

def digest(content):
    return hashlib.sha256(content).hexdigest()

def manifest(name):
    out = {}
    for line in (HERE/name).read_text().splitlines():
        value, file = line.split('  ', 1)
        if Path(file).name != file or file in out:
            raise ValueError('Invalid manifest entry')
        out[file] = value
    return out

def read(source, name, expected):
    file = source/name
    if file.is_symlink() or not file.is_file():
        raise ValueError(f'Missing/invalid input: {name}')
    data = file.read_bytes()
    if digest(data) != expected:
        raise ValueError(f'Unreviewed input: {name}')
    return data

def stage(public272, rc272, destination):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError('Choose a new review fixture directory')
    before = manifest('beta272_handoff_public.sha256')
    after = manifest('beta285_handoff_public.sha256')
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        work = Path(tmp)/'fixture'
        work.mkdir()
        for name, expected in before.items():
            data = read(public272, name, expected)
            read(rc272, name, RC272_INDEX if name=='index.html' else expected)
            (work/name).write_bytes(data)
        for v in range(273,286):
            scripts = list(HERE.glob(f'prepare_beta{v}_*.py'))
            if len(scripts)!=1:
                raise ValueError(f'Expected one reviewed patch for β{v}')
            subprocess.run([sys.executable, str(scripts[0]), str(work)],check=True)
        if set(after)!=set(f.name for f in work.iterdir()):
            raise ValueError('Unexpected output asset set')
        for name, expected in after.items():
            read(work,name,expected)
        # Because each Moko patch guards its exact public input, replay on the
        # public snapshot first. Keep the Codex overlay via an explicit three-way
        # merge, never by weakening either branch's hash guards.
        result = subprocess.run(['git','merge-file','-p','-L','Codex RC272',
                                 '-L','public beta272','-L','public beta285',
                                 str(rc272/'index.html'),str(public272/'index.html'),
                                 str(work/'index.html')],capture_output=True)
        if result.returncode or digest(result.stdout)!=MERGED_INDEX:
            raise ValueError('Unexpected three-way merge; stop for manual review')
        (work/'index.html').write_bytes(result.stdout)
        if result.stdout.count(b'data-coach-memo-v2="disabled"')!=1 or {
            f.name for f in work.glob('private-lesson*.mjs')
        }!={'private-lesson-memo-270.mjs'}:
            raise ValueError('Expected only disabled v2 private memo')
        os.rename(work,destination)
    print(f'PASS isolated review fixture: {len(after)} assets; index {MERGED_INDEX}')

if __name__=='__main__':
    if len(sys.argv)!=4:
        raise SystemExit('usage: stage_beta285_review_handoff.py PUBLIC272 CODEX_RC272 NEW_REVIEW_DIR')
    stage(*(Path(x) for x in sys.argv[1:]))
