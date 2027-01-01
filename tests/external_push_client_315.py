"""Inject the worker payload via CDP only, without APNs or real subscriptions."""
from pathlib import Path
import threading,os,json,http.server,socket,sys
from playwright.sync_api import sync_playwright
assert socket.if_nameindex()==[(1,'lo')]
dist=Path(os.environ['SAKURA_BETA_DIST'])
class Local(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  if self.path=='/sw.js':
   data=(dist/'sw.js').read_text().replace('https://sakura-one-beta.sproutingchicory65.chatgpt.site',base).encode()
   self.send_response(200);self.send_header('Content-Type','application/javascript');self.end_headers();self.wfile.write(data)
  elif self.path=='/':
   self.send_response(200);self.send_header('Content-Type','text/html');self.end_headers();self.wfile.write(b'<!doctype html><title>isolated</title>')
  elif self.path=='/icon-192.png':super().do_GET()
  else:self.send_error(404)
os.chdir(dist)
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),Local)
base='http://127.0.0.1:'+str(srv.server_port)
threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as pw:
 with pw.chromium.launch(executable_path=os.environ['SAKURA_TEST_CHROMIUM']) as browser:
  c=browser.new_context()
  c.grant_permissions(['notifications'],origin=base)
  p=c.new_page()
  s=c.new_cdp_session(p)
  registrations=[]
  s.on('ServiceWorker.workerRegistrationUpdated',lambda e:registrations.extend(e['registrations']))
  s.send('ServiceWorker.enable')
  p.goto(base)
  p.evaluate("async()=>{await navigator.serviceWorker.register('/sw.js');window.reg=await navigator.serviceWorker.ready}")
  p.wait_for_function('!!navigator.serviceWorker.controller')
  rid=next(r['registrationId'] for r in registrations if r['scopeURL']==base+'/')
  def push(data):s.send('ServiceWorker.deliverPushMessage',dict(origin=base,registrationId=rid,data=json.dumps(data)))
  push({'kind':'sakura-chat-new','extra':'example'})
  p.wait_for_timeout(900)
  assert p.evaluate("async()=>!(await reg.getNotifications()).some(n=>n.tag==='sakura-chat')")
  push(json.load(sys.stdin))
  for _ in range(100):
   notice=p.evaluate('''async()=> (await reg.getNotifications())
      .filter(n=>n.tag==='sakura-chat').map(n=>[n.title,n.body,n.data])''')
   if notice:break
   p.wait_for_timeout(50)
  assert notice==[['SAKURA ONE','新しいチャットが届きました。',{'kind':'sakura-chat'}]]
  print('PASS local Chromium delivered PushEvent, generic chat notification only, invalid extra payload ignored')
srv.shutdown()
