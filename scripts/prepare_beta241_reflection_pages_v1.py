"""Exact beta240 -> beta241: paginate family reflection history consistently."""
import hashlib,sys
from pathlib import Path
root=Path(sys.argv[1]);page=root/'index.html';old=root/'reflection-app-052.mjs'
assert hashlib.sha256(page.read_bytes()).hexdigest()=='39ffa936cb55dc59475ceae35ce35f4395204c43c4204cc59fc7532769f3994d'
assert hashlib.sha256(old.read_bytes()).hexdigest()=='08eca509bbf6f9e26c56ea1d85041e018cf17436829c6838f53d06fe2553864e'
def rep(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
h=page.read_text();h=rep(h,'（更新240）','（更新241）');h=rep(h,"import('./reflection-app-052.mjs')","import('./reflection-app-241.mjs')")
s=old.read_text()
s=rep(s,'  const eventLabels=new Map();\n  msg.textContent=', '  msg.textContent=')
s=rep(s,'filterGeneration++;shown=0;entries.replaceChildren();eventLabels.clear();appendPage();','filterGeneration++;shown=0;entries.replaceChildren();appendPage();')
s=rep(s,'  const page=filtered.slice(shown,shown+(parent?filtered.length:30)), first=entries.childElementCount;', '''  // Keep the verified metadata index and filter semantics, but mount at most
  // 30 new cards on each action for every role, including guardians. Only
  // request event labels for the newly mounted cards; existing bodies and
  // labels remain intact until the user changes filter or refreshes access.
  const page=filtered.slice(shown,shown+30), first=entries.childElementCount;
  const eventLabels=new Map();''')
s=rep(s,":parent&&!narrowed?'':shown+'件／'+filtered.length+'件を表示'",":parent&&!narrowed&&filtered.length<=30?'':shown+'件／'+filtered.length+'件を表示'")
page.write_text(h);(root/'reflection-app-241.mjs').write_text(s)
