"""Exact beta124 -> next actual beta: roster counts only. Push candidate remains unpublished."""
import hashlib,sys,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1];dist=Path(sys.argv[1])/'dist'
for f,h in {'index.html':'d4c69630cab2fd1d6336eeee8961542f95a2fe4c8c6ee8aa1f5e113771e3ceb4','sw.js':'6079dbe13d9abc5e1359413d75773fef2f26dafc27c29d71495b3ce00fb70fa7','chat-scoped-foreground-v1.mjs':'441f17143d28d25a850ba2f57acc94da395a3962697d385e03c333687580905e','parent-inbox-v1.mjs':'f8e5f5d1b5de2813747f462a9b16c148d699b9f203461dd4b7b2a0b700a6f238'}.items():assert hashlib.sha256((dist/f).read_bytes()).hexdigest()==h,f
for f in ['chat-scoped-foreground-v1.mjs','chat-recipient-roster-v1.mjs']:shutil.copyfile(root/f,dist/f)
p=dist/'index.html';s=p.read_text()
assert s.count('更新124')==1;s=s.replace('更新124','更新125')
assert s.count('</head>')==1;s=s.replace('</head>','''<style>
.chat-recipient-roster-v1:not([hidden]){display:grid;gap:6px;padding:10px 12px;margin:4px 0 10px;border:1px solid #e3c6d6;border-radius:12px;background:#fff5f9;font-size:.9rem;line-height:1.45;overflow-wrap:anywhere}
.chat-recipient-roster-v1 span{font-weight:700;color:#7b2046}
.chat-recipient-roster-v1 small{font-size:.8rem;color:#695563}
.chat-recipient-roster-v1[hidden]{display:none!important}
</style></head>''')
p.write_text(s)
p=dist/'sw.js';s=p.read_text();assert s.count('ui124')==1;p.write_text(s.replace('ui124','ui125'))
