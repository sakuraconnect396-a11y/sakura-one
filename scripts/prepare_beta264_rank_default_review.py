"""Generate isolated UI candidate. DO NOT deploy without reviewed DB migration/consent gate."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1]);p=dist/'index.html';m=dist/'ranking-share-167.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='8087922271c377a2da01ea1d1c8fbdde5140b87f6d4317a954a2ad92e1d2dbb4'
assert hashlib.sha256(m.read_bytes()).hexdigest()=='b7b36928dabbc531cd935fb329284ae16e9ed2e9f54aeab82382eb97c3b614ce'
h=m.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:90],h.count(a))
 h=h.replace(a,b)
rep(' let busy=false;', ''' const primary264=k=>k==='distance'||k==='competition';
 function checkedChoice264(x){
  if(!x||typeof x.decided!=='boolean'||typeof x.allowed!=='boolean'||typeof x.enabled!=='boolean'||(!x.decided&&x.allowed))throw Error('Invalid choice');
  return x;
 }
 const ownChoice264=(k,v=null,expected=null)=>rpc('ranking_own_choice_v2',{t:team,a:athlete,k,v,expected}).then(checkedChoice264);
 async function addChoices264(rows){
  return Promise.all(rows.map(async r=>{
   if(!primary264(r.ranking_key))return r;
   let choice;
   try{choice=await ownChoice264(r.ranking_key);}catch{return r;} // older server: retain existing safe explicit consent control
   if(choice.allowed!==r.allowed||choice.enabled!==r.enabled)throw Error('Choice changed');
   return {...r,choice264:choice};
  }));
 }
 const sameChoice264=(a,b)=>a.decided===b.decided&&a.allowed===b.allowed&&a.enabled===b.enabled;
 let busy=false;''')
rep("  const base=consent?r.allowed:r.enabled,k=r.ranking_key,key=keyFor(k),unfinished=pending.get(key);","  const base=consent?r.allowed:r.enabled,k=r.ranking_key,key=keyFor(k),unfinished=pending.get(key),choice=consent?r.choice264:null,initial=choice&&!choice.decided;")
rep("  if(consent&&!r.enabled){select.options[1].disabled=true;state.textContent='現在、チーム内で非公開です。';}", """  if(choice){
   select.options[0].textContent='非公開にする';
   select.options[1].textContent=role==='parent'?'お子さんの名前・記録をチーム内公開することに同意':'自分の名前・記録をチーム内で公開する';
   if(initial){select.value=r.enabled?'true':'false';state.textContent='初回設定（未保存）。公開が初期選択です。保存するまでは名前や記録は公開されません。';}
  }
  if(consent&&!r.enabled){select.options[1].disabled=true;select.value='false';state.textContent='現在、チーム内で非公開です。';}""")
rep("  const save=el('button','変更を保存');save.type='button';save.disabled=true;select.disabled=!!unfinished;", "  const save=el('button','変更を保存');save.type='button';save.disabled=!initial||!!unfinished;select.disabled=!!unfinished;")
rep("  select.onchange=()=>{save.disabled=busy||pending.has(key)||select.value===String(base);};","  select.onchange=()=>{save.disabled=busy||pending.has(key)||(!initial&&select.value===String(base));};")
rep("const desired=select.value==='true',op={role,team,athlete:athlete??null,k,consent,base,desired,busy:true};","const desired=select.value==='true',op={role,team,athlete:athlete??null,k,consent,base,desired,choice264:choice,busy:true};")
rep("    const before=await exactSetting(k,consent);if(!valid(g))return;\n    if(before!==base)", "    const before=choice?await ownChoice264(k):await exactSetting(k,consent);if(!valid(g))return;\n    if(choice?!sameChoice264(before,choice):before!==base)")
rep("    if(consent&&desired){const fresh=", "    if(consent&&desired&&!choice){const fresh=")
rep("    try{acknowledged=await rpc(consent?'ranking_own_consent_v1':'ranking_set_visibility_v1',{t:team,...(consent?{a:athlete}:{}),k,v:desired})===desired;}catch{/* only read below */}", """    try{
     if(choice){const saved=await ownChoice264(k,desired,choice.decided?choice.allowed:null);acknowledged=saved.decided&&saved.allowed===desired;}
     else acknowledged=await rpc(consent?'ranking_own_consent_v1':'ranking_set_visibility_v1',{t:team,...(consent?{a:athlete}:{}),k,v:desired})===desired;
    }catch{/* only read below */}""")
rep("    const after=await exactSetting(k,consent);if(!valid(g)||pending.get(key)!==op)return;\n    if(after!==desired)", "    const after=choice?await ownChoice264(k):await exactSetting(k,consent);if(!valid(g)||pending.get(key)!==op)return;\n    if(choice?(!after.decided||after.allowed!==desired):after!==desired)")
rep("    const value=await exactSetting(op.k,op.consent);if(!valid(g))return [];", "    const value=op.choice264?await ownChoice264(op.k):await exactSetting(op.k,op.consent);if(!valid(g))return [];")
rep("    messages.push(value===op.desired?", "    messages.push((op.choice264?value.decided&&value.allowed===op.desired:value===op.desired)?")
rep("   const got=await readSettings(role==='parent'||ownOnly);if(!valid(g))return;\n   const own=role==='athlete'&&athlete&&!viewing&&!ownOnly?await readSettings(true):[];if(!valid(g))return;", """   const readingOwn=role==='parent'||ownOnly;
   let got=await readSettings(readingOwn);if(!valid(g))return;
   if(readingOwn)got=await addChoices264(got);if(!valid(g))return;
   let own=role==='athlete'&&athlete&&!viewing&&!ownOnly?await readSettings(true):[];if(!valid(g))return;
   if(own.length)own=await addChoices264(own);if(!valid(g))return;""")
rep('初期設定はコーチのみ。選手に公開しても、名前と記録の共有に同意した現役選手だけが対象です。','チーム内で選手に公開するランキングを選べます。名前・記録は本人と紐付く保護者が共有に同意した場合のみ掲載します。')
rep('公開されたランキングに自分の名前と記録を載せるかを選びます。共有しなくても閲覧できます。','チーム内ランキングに自分の名前・記録を載せるか、いつでも変更できます。非公開でも閲覧できます。')
# Keep legacy access and privacy labels intact until the SQL candidate is connected.
(dist/'ranking-share-264-review.mjs').write_text(h)
ix=p.read_text().replace("import('./ranking-share-167.mjs')","import('./ranking-share-264-review.mjs')").replace('（更新263）','（更新264・隔離確認候補）')
p.write_text(ix)
print('isolated candidate only',hashlib.sha256(p.read_bytes()).hexdigest(),hashlib.sha256((dist/'ranking-share-264-review.mjs').read_bytes()).hexdigest())
