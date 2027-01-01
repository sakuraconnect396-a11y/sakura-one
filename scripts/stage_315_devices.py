"""Build private, disconnected QA copies. Never publish or modify the release inputs."""
from pathlib import Path
import os
import re
import tempfile
from stage_dual_origins_315 import BETA, OLD, BREF, PREF, DIGEST, digest

ROOT = Path.home() / '.local/share/sakura-one-qa/315'
KEY = re.compile(r'sb_publishable_[\w-]+|eyJ[\w-]+\.[\w-]+\.[\w-]+')
HOST = re.compile(r'https://[a-z0-9-]+\.supabase\.co')
TEXT = {'.html','.js','.mjs','.css','.webmanifest'}


def prepare(name, files):
    if digest(files) != DIGEST[name]:
        raise ValueError('candidate mismatch')
    beta = name == 'beta'
    site, ref = (BETA,BREF) if beta else (OLD,PREF)
    qa = 'https://'+name+'.sakura-315.test'
    api = qa+'/gateway'
    out = {}
    for filename, data in files.items():
        if Path(filename).suffix in TEXT:
            s = data.decode().replace(site,qa)
            s = s.replace('https://'+ref+'.supabase.co',api)
            # Preserve disabled guards for other project IDs.
            s = HOST.sub('https://disabled.invalid',s)
            # Preserve the client prefix check. '!' excludes the sentinel from real key syntax.
            s = KEY.sub('sb_publishable_!fixture' if beta else 'isolated-fixture-only',s).replace(ref,'fixture315')
            if filename == 'index.html':
                s = s.replace('connect-src '+api+';', "connect-src 'self';")
                if "connect-src 'self';" not in s or "const base='"+api+"'" not in s:
                    raise ValueError('gateway binding')
            if any(x in s for x in (BETA,OLD,BREF,PREF,'.supabase.co')) or KEY.search(s):
                raise ValueError('live binding')
            if set(re.findall(r'https?://([\w.-]+)',s)) - {qa[8:],'disabled.invalid','www.w3.org'}:
                raise ValueError('unexpected host')
            data = s.encode()
        elif not filename.endswith('.png'):
            raise ValueError('unreviewed asset')
        out[filename] = data
    return qa,out


def stage():
    os.umask(0o077)
    output = Path(tempfile.mkdtemp(prefix='device-offline-',dir=ROOT))
    config = ['{\n admin off\n auto_https disable_redirects\n skip_install_trust\n}']
    for name in DIGEST:
        src = ROOT/'dual-review-315'/name
        files = {str(p.relative_to(src)):p.read_bytes() for p in src.rglob('*') if p.is_file()}
        qa,assets = prepare(name,files)
        dest = output/name
        if name == 'production':
            dest /= 'sakura-one'
        for filename, data in assets.items():
            p = dest/filename
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(data)
        print(name,len(assets),digest(assets))
        # Requires a private DNS mapping and trusted test TLS on a dedicated QA host.
        config.append(qa+''' {
 bind 127.0.0.1
 tls internal
 root * ./'''+name+'''
 header {
  Referrer-Policy "no-referrer"
  X-Robots-Tag "noindex"
  Content-Security-Policy "connect-src 'self'; form-action 'none'; frame-ancestors 'none'; object-src 'none'"
 }
 handle /gateway/* {
  respond "Isolated API not attached" 503
 }
 handle {
  file_server
 }
}''')
        route = qa+('/' if name=='beta' else '/sakura-one/')
        (output/(name+'.auth.example')).write_text(
            'GOTRUE_SITE_URL='+route+'\nGOTRUE_URI_ALLOW_LIST='+route+
            '\nAPI_EXTERNAL_URL='+qa+'/gateway/auth/v1\nGOTRUE_MAILER_AUTOCONFIRM=false\n'
            'GOTRUE_MAILER_URLPATHS_CONFIRMATION=/gateway/auth/v1/verify\n'
            'GOTRUE_MAILER_URLPATHS_RECOVERY=/gateway/auth/v1/verify\n'
            'GOTRUE_EXTERNAL_EMAIL_ENABLED=true\nGOTRUE_SMTP_HOST=127.0.0.1\nGOTRUE_SMTP_PORT=1025\n')
    (output/'Caddyfile').write_text('\n'.join(config)+'\n')
    (output/'recovery.html').write_bytes((Path(__file__).resolve().parents[1]/'tests/fixtures/recovery_otp_candidate.html').read_bytes())
    import subprocess, sys
    form = subprocess.check_output([sys.executable,'-B',str(Path(__file__).resolve().parents[1]/'tests/device_check_report.py'),'--template'],text=True)
    for name in DIGEST:
        for platform in ('iPhone-Safari','Android-Chrome'):
            sheet = form.replace('|  |  |  |','| '+platform+' | 未確認 |  |')
            (output/(name+'-'+platform+'.md')).write_text('# '+name+' / '+platform+'\n'+sheet)
    print(output)


if __name__ == '__main__':
    stage()
