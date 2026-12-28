"""Extend only the verified beta107 synthetic loopback image candidate with scoped
chat and legacy room rehearsal. Never build or deploy against a real backend."""
import hashlib,shutil,sys,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
src=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
if out.exists() or out==src or src in out.parents:raise SystemExit('Use a new isolated output folder')
if digest(src/'index.html')!='c9d72fe4d60866a7f4de56d98f5cd4517c6b3f2f8406a9d43a6a6462979c532d':raise SystemExit('Unknown beta107 synthetic source')
page=(src/'index.html').read_text()
if re.search(r'https://[a-z0-9]{20}\.supabase\.co',page) or "const base='http://127.0.0.1:8765/fixture-supabase';" not in page or "const key='synthetic-key-not-valid';" not in page or "connect-src 'self'" not in page:raise SystemExit('Real backend or missing fixture guard')
if (src/'sw.js').read_text()!='// Synthetic image fixture: service worker disabled.\n':raise SystemExit('Unexpected service worker')
gate="function scopedChatRehearsalEnabledV1(){return document.documentElement.dataset.scopedChatRehearsal==='enabled'&&location.protocol==='http:'&&location.hostname==='127.0.0.1'&&Boolean(location.port);}"
html='<!doctype html>\n<html lang="ja">'
for anchor in [gate,html]:
 if page.count(anchor)!=1:raise SystemExit('Unknown entry point')
page=page.replace(html,'<!doctype html>\n<html lang="ja" data-scoped-chat-rehearsal="enabled" data-legacy-room-rehearsal="enabled">')
page=page.replace(gate,"function scopedChatRehearsalEnabledV1(){return document.documentElement.dataset.scopedChatRehearsal==='enabled'&&document.documentElement.dataset.legacyRoomRehearsal==='enabled'&&location.origin==='http://127.0.0.1:8765'&&base===location.origin+'/fixture-supabase'&&key==='synthetic-key-not-valid';}")
shutil.copytree(src,out);(out/'index.html').write_text(page)
for name in ['chat-scoped-rehearsal-v1.mjs','drafts/chat-contact-integration-v1.mjs','drafts/chat-beta-mount-v1.mjs','drafts/chat-room-view-v1.mjs','drafts/chat-room-controller-v1.mjs','drafts/chat-rest-v1.mjs']:
 p=out/name;p.parent.mkdir(exist_ok=True);shutil.copy2(root/name,p)
for original in src.rglob('*'):
 if original.is_file() and original.name!='index.html':assert digest(original)==digest(out/original.relative_to(src)),original
print('Synthetic scoped/legacy chat fixture only:',out)
