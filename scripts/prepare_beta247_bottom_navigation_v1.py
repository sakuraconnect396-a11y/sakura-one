"""Exact beta246 -> beta247: coherent icon set and text scaling in bottom nav."""
import hashlib,sys
from pathlib import Path
page=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(page.read_bytes()).hexdigest()=='ab53045ffe859ce21c93f2520a3a582c50554d1dcaebd4649c3d1e626a5c1c4d'
def rep(s,a,b):
 assert s.count(a)==1,(a[:100],s.count(a));return s.replace(a,b)
h=page.read_text();h=rep(h,'（更新246）','（更新247）')
a=h.index('<nav id="cloudNav49"');b=h.index('</nav>',a)+6
nav=h[a:b]
icons={
 '⌂':'<path d="M3 10.5 12 3l9 7.5M5 9.5V21h5v-7h4v7h5V9.5"/>',
 '▦':'<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 3v4m10-4v4M3 10h18m-13 5h1m6 0h1m-8 3h1m6 0h1"/>',
 '▥':'<rect x="5" y="3" width="15" height="18" rx="2"/><path d="M3 7h4m-4 5h4m-4 5h4m4-9h5m-5 4h5m-5 4h4"/>',
 '✉':'<rect x="3" y="5" width="18" height="14" rx="2"/><path d="m3.5 7 8.5 7 8.5-7"/>',
 '▤':'<circle cx="9" cy="8" r="3"/><path d="M3 19v-1a6 6 0 0 1 12 0v1m2-12a3 3 0 0 1 0 6m0 2a4 4 0 0 1 4 4"/>',
 '☰':'<path d="M4 6h16M4 12h16M4 18h16"/>'
}
for old,shape in icons.items():
 svg='<span aria-hidden="true" class="nav-icon247"><svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" focusable="false">'+shape+'</svg></span>'
 nav=rep(nav,'<span aria-hidden="true">'+old+'</span>',svg)
for label in ('ホーム','予定','記録','連絡','管理'):
 nav=rep(nav,'</svg></span>'+label,'</svg></span><span class="nav-label247">'+label+'</span>')
nav=rep(nav,'id="joinNavLabel193"','id="joinNavLabel193" class="nav-label247"')
h=h[:a]+nav+h[b:]
h=rep(h,'</style></head>','''</style><style id="navReadability247Style">
#cloud20 #account20 #cloudNav49{padding:5px 4px calc(5px + env(safe-area-inset-bottom));align-items:stretch;gap:2px}
#cloud20 #account20 #cloudNav49 button{display:flex;flex:1 1 0;min-width:0;max-width:100%;min-height:60px;align-items:center;justify-content:flex-start;flex-direction:column;gap:3px;padding:.4rem 1px;margin:0;white-space:normal;font-size:.875rem;line-height:1.2;touch-action:manipulation}
#cloud20 #account20 #cloudNav49 button[hidden]{display:none!important}
#cloud20 #account20 #cloudNav49 .nav-icon247{display:flex;align-items:center;justify-content:center;flex:none;line-height:1;color:inherit}
#cloud20 #account20 #cloudNav49 .nav-icon247 svg{display:block;width:1.35rem;height:1.35rem;max-width:100%}
#cloud20 #account20 #cloudNav49 .nav-label247{display:block;font-size:inherit;line-height:inherit;width:100%;min-width:0;text-align:center;overflow-wrap:anywhere;word-break:normal}
#cloud20 #account20 #cloudNav49 button[aria-pressed=true]{color:#a51250;font-weight:750;background-color:#f9e1ed;border-radius:12px}
#cloud20 #account20{padding-bottom:calc(7rem + env(safe-area-inset-bottom))}
</style></head>''');page.write_text(h)
