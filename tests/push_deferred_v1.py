"""Ver.1.0 device Push is deferred; keep in-app notifications and Auth email flows."""
from pathlib import Path
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sw = (root / "sw.js").read_text()
page = (root / "index.html").read_text()

def check(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit("NG " + message)

check(re.search(r"const PUSH_ENABLED\s*=\s*false\s*;", sw) is not None,
      "Service Worker Push flag must remain off in Ver.1.0")
check("/rest/v1/notifications?" in page and "unreadOnly" in page,
      "in-app notifications and unread filter must remain")
check("/auth/v1/signup" in page,
      "GoTrue signup flow that sends confirmation email must remain")
check("Notification.requestPermission" not in page and
      not re.search(r"pushManager\s*\.\s*subscribe\s*\(", page),
      "Ver.1.0 must not ask for device Push permission or subscribe")

harness = r"""
const fs=require('fs'),vm=require('vm');
const handlers=new Map();
let displayed=0,waited=0;
const self={
  location:{href:'https://example.invalid/sakura/'},
  addEventListener:(name,fn)=>handlers.set(name,fn),
  registration:{showNotification:()=>{displayed++;return Promise.resolve();}},
  clients:{claim:()=>Promise.resolve(),openWindow:()=>Promise.resolve()}
};
const context={self,URL,encodeURIComponent,fetch:()=>Promise.resolve(new Response()),
  caches:{open:()=>Promise.resolve({})},Response,Headers};
vm.runInNewContext(fs.readFileSync('sw.js','utf8'),context);
if(!handlers.has('push'))throw Error('existing Push handler was removed');
handlers.get('push')({waitUntil(){waited++;}});
if(displayed!==0||waited!==0)throw Error('disabled Push event was surfaced');
"""
result = subprocess.run(["node", "-e", harness], cwd=root, capture_output=True, text=True)
if result.returncode:
    print(result.stdout, end="")
    print(result.stderr, end="", file=sys.stderr)
    raise SystemExit("NG Service Worker Push disable simulation")
print("OK Push handler retained and inert")
print("OK in-app unread UI and Auth confirmation flow remain")
print("Ver.1.0 notification scope passed")
