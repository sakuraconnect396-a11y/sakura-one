"""Run the published beta worker in an isolated browser and local HTTP fixture.
Only the pinned SITE origin is replaced for loopback. No real accounts/data or API.
Pass a directory containing the exact deployed sw.js + manifest/icons.
"""
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit
import hashlib,json,socket,struct,os,sys
from playwright.sync_api import sync_playwright,expect
ROOT=Path(sys.argv[1]).resolve()
ORIGIN='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
PREFIX='sakura-beta-ueyiqauadzsghsvwchhj-'

class State:
 mode='online'
 version=1
 counts={'navigation':0,'api':0,'worker':0}

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send(self,code,content,typ):
  self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(content)));self.end_headers();self.wfile.write(content)
 def do_GET(self):
  path=urlsplit(self.path).path
  if path=='/sw.js':
   State.counts['worker']+=1
   return self.send(200,self.server.worker,'text/javascript; charset=UTF-8')
  if path=='/api/fixture':
   State.counts['api']+=1
   if State.mode!='online':return self.send(503,b'{"fixture": "unavailable"}','application/json')
   return self.send(200,json.dumps({'fixture_version':State.version}).encode(),'application/json')
  if path in ('/','/index.html'):
   State.counts['navigation']+=1
   if State.mode=='unavailable':return self.send(503,b'gateway-fixture','text/plain')
   if State.mode=='disconnect':
    try:self.connection.shutdown(socket.SHUT_RDWR)
    except OSError:pass
    self.connection.close();return
   html='''<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><h1>架空オンライン版 %s</h1><p>架空の画面・個人情報なし</p><button id="start">worker</button><script>document.querySelector('#start').onclick=()=>navigator.serviceWorker.register('/sw.js');</script></html>'''%State.version
   return self.send(200,html.encode(),'text/html; charset=UTF-8')
  return self.send(404,b'not found','text/plain')

def run(b,base):
 State.mode='online';State.version=1
 c=b.new_context(viewport={'width':320,'height':780},is_mobile=True,has_touch=True)
 p=c.new_page();p.set_default_timeout(15000);p.goto(base+'/')
 expect(p.get_by_role('heading')).to_have_text('架空オンライン版 1')
 p.evaluate('''async prefix=>{const old=await caches.open(prefix+'old');await old.put('/index.html',new Response('架空の古い画面'));await old.put('/api/fixture',new Response('{\"stale\":true}'));await caches.open('unrelated-fixture');}''',PREFIX)
 p.locator('#start').click();p.wait_for_function('Boolean(navigator.serviceWorker.controller)')
 assert p.evaluate('caches.keys()')==['unrelated-fixture']
 api=p.evaluate("async()=>fetch('/api/fixture').then(r=>r.json())");assert api=={'fixture_version':1}
 State.mode='unavailable'
 api=p.evaluate("async()=>{const r=await fetch('/api/fixture');return [r.status,await r.json()];}");assert api==[503,{'fixture':'unavailable'}]
 response=p.goto(base+'/?fixture=1#notices');assert response.status==200
 expect(p.get_by_role('status')).to_have_text('インターネットに接続できません。')
 assert response.headers.get('cache-control')=='no-store'
 assert urlsplit(p.url).query==urlsplit(p.url).fragment==''
 expect(p.get_by_text('架空オンライン版',exact=False)).to_have_count(0)
 assert p.evaluate('caches.keys()')==['unrelated-fixture']
 State.mode='online';State.version=2;p.get_by_role('link',name='もう一度開く').click();expect(p.get_by_role('heading')).to_have_text('架空オンライン版 2')
 assert p.evaluate("fetch('/api/fixture').then(r=>r.json())")=={'fixture_version':2}
 State.mode='disconnect';response=p.goto(base+'/index.html?fixture=2#notices');assert response.status==200
 expect(p.get_by_role('status')).to_have_text('インターネットに接続できません。');assert response.headers.get('cache-control')=='no-store'
 assert urlsplit(p.url).query==urlsplit(p.url).fragment==''
 assert p.evaluate('caches.keys()')==['unrelated-fixture']
 State.mode='online';State.version=3;p.get_by_role('link',name='もう一度開く').click();expect(p.get_by_role('heading')).to_have_text('架空オンライン版 3')
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
 assert p.evaluate('caches.keys()')==['unrelated-fixture'];assert State.counts['api']>=3 and State.counts['navigation']>=5
 # The Linux WPE engine's set_offline(True) rejects the navigation before
 # even a minimal always-responding worker can handle it (documented control).
 # Do not claim that WPE's 503/disconnect check verifies device airplane mode.
 if b.browser_type.name=='chromium':
  c.set_offline(True);response=p.goto(base+'/?fixture=offline#notices');assert response.status==200
  expect(p.get_by_role('status')).to_have_text('インターネットに接続できません。')
  assert response.headers.get('cache-control')=='no-store' and p.evaluate('caches.keys()')==['unrelated-fixture']
  c.set_offline(False);State.version=4;p.get_by_role('link',name='もう一度開く').click();expect(p.get_by_role('heading')).to_have_text('架空オンライン版 4')
  print('PASS Chromium explicit offline-mode retry',flush=True)
 else:print('UNVERIFIED WebKit set_offline: independent minimal SW hits engine internal navigation error',flush=True)
 c.close();print('PASS',b.browser_type.name,'worker activated, only obsolete beta cache removed, API not substituted, 503/disconnect fallback, latest retry, no cached private page',flush=True)

def main():
 worker=(ROOT/'sw.js').read_text();assert worker.count(ORIGIN)==1
 m=json.loads((ROOT/'manifest.webmanifest').read_text());assert m['start_url']==m['scope']==m['id']=='./' and m['display']=='standalone'
 for icon in m['icons']:
  raw=(ROOT/icon['src']).read_bytes();assert raw[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',raw[16:24])==tuple(map(int,icon['sizes'].split('x')))
 print('Worker SHA256',hashlib.sha256((ROOT/'sw.js').read_bytes()).hexdigest(),flush=True)
 with ThreadingHTTPServer(('127.0.0.1',0),Handler) as server:
  base=f'http://127.0.0.1:{server.server_port}';server.worker=worker.replace(ORIGIN,base).encode();thread=Thread(target=server.serve_forever,daemon=True);thread.start()
  with sync_playwright() as pw:
   engine=sys.argv[2] if len(sys.argv)>2 else 'chromium'
   assert engine in ('chromium','webkit')
   opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
   with getattr(pw,engine).launch(**opts) as b:run(b,base)
  server.shutdown();thread.join()

if __name__=='__main__':main()
