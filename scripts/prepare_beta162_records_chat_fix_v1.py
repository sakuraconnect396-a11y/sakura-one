"""Beta161 -> 162: keep record menus closed initially, name-only athlete choices, fix global header leakage."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist';p=dist/'index.html';m=dist/'chat-scoped-foreground-161.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='e9ea05ffd06d21753c4f064c0920841f89d113322614ab0f4978524ab285b367'
assert hashlib.sha256(m.read_bytes()).hexdigest()=='d6b60458f29e29794bbc5104573e43a90268260ba3ea70aaa62d99d6cb5289d6'
s=m.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:90],s.count(a));s=s.replace(a,b)
replace("const header=el('header')","const header=el('div')")
replace("historyTop=el('header')","historyTop=el('div')")
new=dist/'chat-scoped-foreground-162.mjs';assert not new.exists();new.write_text(s)
s=p.read_text()
# The black sticky demo bar was leaking to nested authenticated content.
replace('header{background:#171318;color:white;','body>header{background:#171318;color:white;')
replace('@media(max-width:600px){header{padding:10px}','@media(max-width:600px){body>header{padding:10px}')
replace("import('./chat-scoped-foreground-161.mjs')","import('./chat-scoped-foreground-162.mjs')")
replace('<details id="rankingMenuV1" open>','<details id="rankingMenuV1">')
replace(""" if(tab==='records')$('rankingMenuV1').open=true;
 else{diaryOpenIntent136=null;if($('diary39').open)$('diary39').open=false;}""",""" if(tab!=='records'){$('rankingMenuV1').open=false;diaryOpenIntent136=null;if($('diary39').open)$('diary39').open=false;}""")
replace('function reset(){closeHistorical139();','function reset(){$(\'rankingMenuV1\').open=false;closeHistorical139();')
replace("picker.add(new Option('選手を選択',''));for(const a of rows)picker.add(new Option([a.name,a.grade,a.event].filter(Boolean).join(' ／ '),a.id));","""picker.add(new Option('選手を選択',''));
  const counts=new Map(),seen=new Map();
  for(const a of rows){const name=competitionNameKey56(a.name);counts.set(name,(counts.get(name)||0)+1);}
  for(const a of rows){const name=competitionNameKey56(a.name),n=(seen.get(name)||0)+1;seen.set(name,n);
   // Names only for normal rows; same-name entries get an ordinal instead
   // of exposing unrelated grade/event text in the native select.
   picker.add(new Option(a.name+(counts.get(name)>1?'（同姓同名 '+n+'/'+counts.get(name)+'）':''),a.id));
  }""")
replace("</head>","""<style id="recordsChatFix162">
#scopedChatV1 .chatTitle161,#scopedChatV1 .chatHistoryTop161{background:transparent;color:#281b23;position:static;z-index:auto;padding:0;box-shadow:none}
#scopedChatV1 .chatTitle161{border-bottom:1px solid #eed8e3;padding-bottom:8px}
#scopedChatV1 .chatSetting161>summary::-webkit-details-marker{display:none}
</style></head>""")
replace('更新161','更新162');p.write_text(s)
