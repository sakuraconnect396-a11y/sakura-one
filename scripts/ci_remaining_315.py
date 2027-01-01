"""Disposable CI only. Public pinned static inputs, intercepted requests, no deployments."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.request import build_opener, HTTPRedirectHandler, Request
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright
import legacy_remaining_315 as pending
from stage_dual_origins_315 import stage, BETA, ROOT
from stage_external_315 import assemble


class StaticRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urlsplit(newurl)
        if newurl != BETA + '/offline' or u.query or u.fragment:
            raise ValueError('Unexpected static redirect')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def collect(target, line):
    digest, name = line.split('  ')
    if not re.fullmatch(r'[a-z0-9_.-]+', name) or name.startswith('.'):
        raise ValueError('Unexpected asset name')
    local = ROOT / name
    data = local.read_bytes() if local.is_file() and not local.is_symlink() else b''
    if sha256(data).hexdigest() != digest:
        url = BETA + ('/?v=314' if name == 'index.html' else '/' + name)
        request = Request(url, headers={'Accept-Encoding':'identity','User-Agent':'SAKURA-Beta-Static-Check/1.0'})
        with build_opener(StaticRedirect()).open(request, timeout=25) as response:
            data = response.read(4*1024*1024)
        if name.endswith('.html') and sha256(data).hexdigest() != digest:
            # Same optional managed HTML injection as check_beta_public_assets_v1.py.
            data = re.sub(rb'<script>\(function\(\)\{function c\(\)\{.*?__CF\$cv\$params.*?/cdn-cgi/challenge-platform/.*?</script>', b'', data, count=1, flags=re.S)
        if sha256(data).hexdigest() != digest:
            raise ValueError('Static digest mismatch')
    (target/name).write_bytes(data)


def main():
    if os.environ.get('GITHUB_ACTIONS') != 'true':
        raise SystemExit('CI only')
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        assets = work/'source'
        assets.mkdir()
        lines = (ROOT/'scripts/v1_rc314.sha256').read_text().splitlines()
        with ThreadPoolExecutor(max_workers=3) as pool:
            for line, task in [(line,pool.submit(collect,assets,line)) for line in lines]:
                try:
                    task.result()
                except Exception as exc:
                    print('HOLD static',line.split()[-1],type(exc).__name__,getattr(exc,'code',''))
                    return 1
        assemble(assets,work/'candidate')
        stage(work/'candidate',work/'review')
        pending.DIST = work/'review/production'
        pending.require_candidate()
        pending.python = Path(sys.executable)
        pending.env = {k:v for k,v in os.environ.items() if k in
                       ('HOME','LANG','PATH','PLAYWRIGHT_BROWSERS_PATH','LD_LIBRARY_PATH')}
        with sync_playwright() as pw:
            pending.env['SAKURA_TEST_CHROMIUM'] = pw.chromium.executable_path
        ok = True
        for engine in ('chromium','webkit'):
            checks = pending.check(engine)
            ok &= len(checks)==9 and set(checks.values())=={'PASS'}
        pending.require_candidate()
        print('LEGACY_PENDING_315', 'PASS' if ok else 'HOLD')
        return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
