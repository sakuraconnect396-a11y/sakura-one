"""Offline review builds only. No deployment or connection to either backend."""
from hashlib import sha256
from pathlib import Path
import os
import re
import sys
import tempfile
from stage_external_315 import check_device_push_deferred, check_local_modules

ROOT = Path(__file__).resolve().parents[1]
BETA = 'https://sakura-one-beta.sproutingchicory65.chatgpt.site'
OLD = 'https://sakuraconnect396-a11y.github.io'
PATH = '/sakura-one/'
BREF = 'ueyiqauadzsghsvwchhj'
PREF = 'svpuclllwqcyqyvfsrse'
ENTRY = 'a52a16dfa4b6d296d1666f2e89f9798d31aab19f314825d610d8904f20a8d5a0'


DIGEST = {
    'beta': '7f0127d2ee205a36dca5987bea01a4503628a644da33da543c08eb6b820c5b89',
    'production': '4c2f46d2adc0d24f211d5872dae29b8bb7a49b559e6ad7914cfabb45c74a8d85',
}


def digest(data):
    return sha256(''.join(k+' '+sha256(data[k]).hexdigest()+'\n' for k in sorted(data)).encode()).hexdigest()


def replace(s, old, new, count=1):
    if s.count(old) != count:
        raise ValueError('Unexpected number of route or credential bindings')
    return s.replace(old, new)


def legacy(files):
    source = (ROOT / 'index.html').read_text()
    keys = re.findall(r"const base='https://" + PREF + r"\.supabase\.co';\s*const key='(sb_publishable_[A-Za-z0-9_-]+)';", source)
    if len(keys) != 1:
        raise ValueError('Missing project-specific public client configuration')
    html = files['index.html'].decode()
    key, = re.findall(r"const key='(eyJ[A-Za-z0-9_.-]+)';", html)
    html = replace(html, key, keys[0])
    # No image Edge Function on the legacy project. Keep text notes and audience checks.
    html = replace(html, '<script src="./note-image-edge-client-v1.js"></script>', '')
    binding, = re.findall(r"location\.origin==='[^']+'\?createNoteImageEdgeClientV1\([^\n]+?\):null", html)
    html = replace(html, binding, 'null')
    html = replace(html, 'location.origin !== "' + BETA + '"',
                   'location.origin !== "' + OLD + '" || !["/sakura-one/","/sakura-one/index.html"].includes(location.pathname)', 3)
    html = replace(html, "redirect_to:location.origin+'/'", 'redirect_to:"'+OLD+PATH+'"', 2)
    html = replace(html, 'redirect_to:"'+BETA+'/"', 'redirect_to:"'+OLD+PATH+'"')
    html = replace(html, "new URL('/',location.origin)", "new URL('"+OLD+PATH+"')")
    html = replace(html, BETA, OLD, 2)
    html = replace(html, BREF, PREF, 6)
    worker = replace(files['sw.js'].decode(), BETA, OLD)
    worker = replace(worker, 'sakura-beta-'+BREF+'-', 'sakura-legacy-'+PREF+'-')
    worker = replace(worker, 'self.location.origin!==SITE',
                     "self.location.origin!==SITE||self.location.pathname!=='/sakura-one/sw.js'")
    out = dict(files)
    del out['note-image-edge-client-v1.js']
    out.update({'index.html':html.encode(),'sw.js':worker.encode()})
    for data in out.values():
        if any(token.encode() in data for token in (BETA, BREF, key)):
            raise ValueError('Foreign client binding')
    return out


def stage(src, target):
    if target.exists() or target.is_symlink():
        raise FileExistsError(target)
    items = list(src.iterdir())
    if len(items)!=51 or any(f.is_symlink() or not f.is_file() for f in items):
        raise ValueError('Unexpected input')
    files = {p.name:p.read_bytes() for p in items}
    if digest(files) != DIGEST['beta'] or sha256(files['index.html']).hexdigest()!=ENTRY or any(PREF.encode() in v for v in files.values()):
        raise ValueError('Unverified beta source')
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        out = Path(tmp)/'review'
        for name, data in [('beta',files),('production',legacy(files))]:
            if digest(data) != DIGEST[name]:
                raise ValueError('Asset set changed')
            folder = out/name
            folder.mkdir(parents=True)
            for filename, value in data.items():
                (folder/filename).write_bytes(value)
            check_device_push_deferred(folder)
            check_local_modules(folder)
            print(name,len(data),sha256(data['index.html']).hexdigest())
        os.rename(out,target)


if __name__ == '__main__':
    stage(*map(Path,sys.argv[1:]))
