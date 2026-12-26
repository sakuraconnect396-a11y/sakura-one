"""Exact beta141 reviewed exit UI. Publish only after guarded DB mutation API passes."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist'
for f,d in {'index.html':'10c5ad0c83de488e43d2b8eaad604ba78e6e37dce6e91175ca4ce1e806c74b10','former-athlete-archive-v1.mjs':'ad45e2bbf21d5371bf3cae5db1b3811ec6368bb359612659bb9b7329faaa5434','sw.js':'47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579'}.items():
 assert hashlib.sha256((dist/f).read_bytes()).hexdigest()==d,f
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace("const canWrite=()=>!formerReadLive141()&&location.hostname==='127.0.0.1'", "const canWrite=()=>formerReadLive141()||!formerReadLive141()&&location.hostname==='127.0.0.1'")
replace("const requestProof=(action,data)=>fixture.call(action,data,request);","""const requestProof=(action,data)=>formerReadLive141()?request('/rest/v1/rpc/'+
  (action==='prepare'?'prepare_former_athlete_exit_ticket_v1':'confirm_former_athlete_exit_ticket_v1'),{method:'POST',body:JSON.stringify(data)}):fixture.call(action,data,request);""")
replace("const button=inviteButton32(labels21[selected.kind]+'を確定（架空データ）',async()=>{","""const live=formerReadLive141(),checkbox=document.createElement('input');checkbox.type='checkbox';
  const button=inviteButton32(labels21[selected.kind]+(live?'を確定する':'を確定（架空データ）'),async()=>{""")
replace("if(!current()||!canWrite()||saving||proof!==selected)return;","if(!current()||!canWrite()||saving||proof!==selected||(live&&!checkbox.checked))return;")
replace(":labels21[result.status]+'を確定しました（架空データ）。';",":labels21[result.status]+(live?'手続きが完了しました。':'を確定しました（架空データ）。');")
replace("button.textContent='同じ確認で再試行（架空データ）';button.disabled=false;","button.textContent=live?'同じ確認で再試行する':'同じ確認で再試行（架空データ）';button.disabled=false;")
replace("  decision.append(button);\n }\n for(const kind of ['graduated','withdrawn'])","""  if(live){
   const label=document.createElement('label');label.className='historical-confirm-v1';label.append(checkbox,document.createTextNode('上の影響範囲を確認しました。本人の記録を残し、対象の保護者リンク・不要な所属・有効な招待を解除します。区分を確認して確定します。'));
   button.disabled=true;checkbox.onchange=()=>{if(current()&&!saving&&!selected.attempted)button.disabled=!checkbox.checked;};
   decision.append(label);
  }
  decision.append(button);
 }
 for(const kind of ['graduated','withdrawn'])""")
replace("notice.textContent=labels21[kind]+'の場合の事前確認です。'+(result.athlete_has_account?'本人のアカウントが紐付いています。':'本人のアカウントは未紐付けです。')+'所属・アカウント・記録は変更していません。';\n    if(formerReadLive141())notice.textContent+=' 確定処理の接続準備中です。';","notice.textContent=labels21[kind]+'の場合の事前確認です。'+(result.athlete_has_account?'本人のアカウントが紐付いています。':'本人のアカウントは未紐付けです。')+'まだ所属・アカウント・記録は変更していません。';")
# Disable terminal status choices in normal form; keep already-terminal
# current value for ordinary non-status edits. Server guard is authoritative.
replace("function athleteWriteControlsV1(){","let editingStatus142=null;\nfunction athleteWriteControlsV1(){")
replace("for(const field of $('form21').querySelectorAll('input,select'))field.disabled=!!pending;", """for(const field of $('form21').querySelectorAll('input,select'))field.disabled=!!pending;
 if(formerReadLive141()){
  const terminal=['graduated','withdrawn'].includes(editingStatus142),state=$('state21');
  for(const option of state.options)option.disabled=terminal?option.value!==editingStatus142:['graduated','withdrawn'].includes(option.value);
  state.disabled=!!pending||terminal;
 }""")
replace("editing=null;athleteWriteV1=null;$('form21').reset();","editing=null;editingStatus142=null;athleteWriteV1=null;$('form21').reset();")
replace("editing=athlete.id;\n        $('name21')","editing=athlete.id;editingStatus142=athlete.status;\n        $('name21')")
replace("$('state21').value=athlete.status;\n        $('save21')","$('state21').value=athlete.status;athleteWriteControlsV1();\n        $('save21')")
replace("if(!data.name)return;\n  if(!editing","if(!data.name)return;\n  if(formerReadLive141()&&((['graduated','withdrawn'].includes(data.status)&&data.status!==editingStatus142)||(['graduated','withdrawn'].includes(editingStatus142)&&data.status!==editingStatus142))){status.textContent='卒業・退会は選手カードの事前確認から手続きしてください。';return;}\n  if(!editing")
replace('</select></label><button class="primary" id="save21"', '</select></label><p class="muted">卒業・退会は選手カードの事前確認から手続きしてください。</p><button class="primary" id="save21"')
# Error with a pending ticket must not let users accidentally create fresh
# ticket before they check the original result; reset only after known expiry,
# scope change/logout or successful readback.
replace("}finally{lock(false);}\n  });\n  if(live)","}finally{lock(false);if(live&&proof===selected&&selected.attempted&&!button.disabled){for(const control of buttons.children)control.disabled=true;}}\n  });\n  if(live)")
replace('更新141','更新142')
p.write_text(s)
