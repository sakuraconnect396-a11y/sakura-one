"""Read-only integrity check of the exact beta's public runtime dependency graph.
Does not follow links out of the fixed beta Origin or request API/auth endpoints.
Takes a previously checked-out Sites dist. No credentials/real data.
"""
from pathlib import Path,PurePosixPath
from urllib.parse import urljoin,urlsplit
from urllib.request import Request,build_opener,HTTPRedirectHandler
from html.parser import HTMLParser
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,re,struct,sys
# Integrity checks below rely on assertions, including redirect restrictions.
if not __debug__:
 raise SystemExit('Asset verification requires Python assertions. Disable -O and PYTHONOPTIMIZE.')
ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
ROOT=Path(sys.argv[1]).resolve()
BETA=int(sys.argv[2])
CF_BOOTSTRAP=re.compile(rb'<script>\(function\(\)\{function c\(\)\{.*?__CF\$cv\$params.*?/cdn-cgi/challenge-platform/.*?</script>',re.S)
# These optional loopback/build-flag-only rehearsal modules are intentionally
# absent from the published beta and must not be added to the live bundle.
OPTIONAL={'chat-scoped-rehearsal-v1.mjs','drafts/chat-contact-integration-v1.mjs'}
class HTMLRefs(HTMLParser):
 def __init__(self):super().__init__();self.refs=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if tag in ('script','img','source') and d.get('src'):self.refs.append(d['src'])
  if tag=='link' and d.get('href'):self.refs.append(d['href'])

def href(ref,base):
 if not ref.startswith(('./','../')):return None
 u=urlsplit(urljoin(ORIGIN+'/'+base,ref));assert (u.scheme,u.netloc)==('https',urlsplit(ORIGIN).netloc)
 path=u.path.lstrip('/');assert path and all(p not in ('..','.') for p in PurePosixPath(path).parts)
 return path+('?' +u.query if u.query else '')

def local(ref):
 path=ROOT/urlsplit(ref).path
 assert ROOT in path.resolve().parents and path.is_file(),ref
 return path

def discover():
 html=(ROOT/'index.html').read_text();assert f'更新{BETA}' in html
 # Exact current build guards: fail rather than silently omit a module if changed.
 assert 'location.hostname===\'127.0.0.1\'' in html and "const combined=scopedChatRehearsalEnabledV1()&&document.documentElement.dataset.legacyRoomRehearsal==='enabled';" in html
 assert "document.documentElement.dataset.betaChatV1!=='enabled'" in html and 'data-beta-chat-v1=' not in html and 'data-scoped-chat-rehearsal=' not in html
 assert "if((!live&&!scopedChatRehearsalEnabledV1())||!token)return;" in html
 queue=['index.html','sw.js','manifest.webmanifest','offline.html'];seen=set();missing=set()
 patterns=[r'''\bimport\s*\(\s*["'](\.?\.?/[^"']+)["']\s*\)''',r'''\b(?:import|export)\s+[^;\n]*?\bfrom\s*["'](\.?\.?/[^"']+)["']''',r'''\bimport\s*["'](\.?\.?/[^"']+)["']''',r'''\bnew URL\(\s*["'](\.?\.?/[^"']+)["']''',r'''url\(\s*["']?(\.?\.?/[^\s"')]+)''']
 while queue:
  ref=queue.pop()
  if ref in seen:continue
  path=urlsplit(ref).path
  if path in OPTIONAL and not (ROOT/path).exists():missing.add(path);continue
  f=local(ref);seen.add(ref)
  if f.suffix in ('.html','.js','.mjs','.css'):
   s=f.read_text();refs=[]
   if f.suffix=='.html':p=HTMLRefs();p.feed(s);refs+=p.refs
   for pattern in patterns:refs+=re.findall(pattern,s)
   for r in refs:
    if r in ('./','../'):continue
    resolved=href(r,path)
    if resolved:queue.append(resolved)
  elif f.suffix=='.webmanifest':
   manifest=json.loads(f.read_text());assert manifest['id']==manifest['start_url']==manifest['scope']=='./' and manifest['display']=='standalone'
   for icon in manifest['icons']:
    item=href('./'+icon['src'],path);raw=local(item).read_bytes();assert raw[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',raw[16:24])==tuple(map(int,icon['sizes'].split('x')));queue.append(item)
 assert missing==OPTIONAL,missing
 return sorted(seen)

class SameOrigin(HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):
  u=urlsplit(newurl);assert u.scheme=='https' and u.netloc==urlsplit(ORIGIN).netloc and not u.username and not u.password
  assert not u.path.startswith(('/api/','/auth/','/rest/','/functions/'))
  return super().redirect_request(req,fp,code,msg,headers,newurl)

def check(ref):
 f=local(ref);raw=f.read_bytes();address=ORIGIN+('/?v='+str(BETA) if ref=='index.html' else '/'+ref)
 with build_opener(SameOrigin()).open(Request(address,headers={'User-Agent':'SAKURA-Beta-Static-Check/1.0','Accept-Encoding':'identity','Cache-Control':'no-cache'}),timeout=25) as r:
  data=r.read(len(raw)+1024*64);mime=r.headers.get_content_type();cache=r.headers.get('cache-control','');assert r.status==200
 if f.suffix=='.html':data,n=CF_BOOTSTRAP.subn(b'',data);assert n<=1
 else:n=0
 expected={'.html':{'text/html'},'.js':{'text/javascript','application/javascript'},'.mjs':{'text/javascript','application/javascript'},'.css':{'text/css'},'.png':{'image/png'},'.webmanifest':{'application/manifest+json','application/json'}}[f.suffix]
 assert mime in expected,(ref,mime)
 assert data==raw,(ref,hashlib.sha256(raw).hexdigest(),hashlib.sha256(data).hexdigest(),len(raw),len(data))
 # Revalidation prevents stale HTML/worker/current modules on reinstall. Static images can cache safely.
 if f.suffix in ('.html','.js','.mjs','.css','.webmanifest'):assert 'max-age=0' in cache or 'no-cache' in cache or 'no-store' in cache,(ref,cache)
 return {'path':ref,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'mime':mime,'cf_bootstrap_removed':n}

if __name__=='__main__':
 refs=discover();print('runtime assets',len(refs),flush=True)
 if '--list' in sys.argv:print('\n'.join(refs));sys.exit(0)
 with ThreadPoolExecutor(max_workers=4) as pool:
  result=list(pool.map(check,refs))
 print(json.dumps(result,ensure_ascii=False,indent=2));print('PASS exact public runtime graph',len(result),'assets',sum(r['bytes'] for r in result),'bytes',flush=True)
