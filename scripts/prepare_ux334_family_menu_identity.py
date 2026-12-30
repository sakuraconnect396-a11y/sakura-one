"""Reject ambiguous published menu identities without disabling independent attendance."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='b8ff79faa0b45a92118ed276c6c8c0448862e88853b56d6523889b254546e617':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(old,new):
 global x
 if x.count(old)!=1:raise ValueError('Unexpected menu identity anchor')
 x=x.replace(old,new)
replace("""     typeof menu.id!=='string'||typeof menu.detail!=='string'||!menu.detail.trim()||
     typeof menu.training_date!=='string'||menu.training_date<range[0]||menu.training_date>=range[1])continue;
  byId.set(menu.id,menu);""","""     typeof menu.detail!=='string'||!menu.detail.trim()||
     typeof menu.training_date!=='string'||menu.training_date<range[0]||menu.training_date>=range[1])continue;
  // The scoped target is unique per menu. Offset overlap can return two
  // versions of that menu. Never let the later row overwrite the former.
  if(typeof menu.id!=='string'||!menu.id.trim()||byId.has(menu.id)){
   const error=Error('公開済み練習メニューの取得結果が不整合です。');
   error.code='menu_identity_ux334';throw error;
  }
  byId.set(menu.id,menu);""")
replace("""    }).catch(()=>{if(valid()){menuState='error';filter('',true);}});""","""    }).catch(error=>{if(valid()){menuState=error?.code==='menu_identity_ux334'?'inconsistent':'error';filter('',true);}});""")
replace("""    menuRetry.hidden=menuState!=='error';""","""    menuRetry.hidden=menuState!=='error'&&menuState!=='inconsistent';""")
replace("""menuState==='error'?'練習メニューを取得できませんでした。出欠はそのまま回答できます。':!visible.length""","""menuState==='error'?'練習メニューを取得できませんでした。出欠はそのまま回答できます。':menuState==='inconsistent'?'練習メニューの取得中に内容が変わった可能性があります。再取得してください。出欠はそのまま回答できます。':!visible.length""")
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
