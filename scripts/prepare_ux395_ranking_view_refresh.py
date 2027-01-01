"""Retain same-mounted athlete viewer filters only after fresh authorization."""
from pathlib import Path
from hashlib import sha256
import sys
dist=Path(sys.argv[1]);p=dist/'index.html';m=dist/'ranking-share-167.mjs';out=dist/'ranking-share-ux395.mjs'
if sha256(p.read_bytes()).hexdigest()!='22dd2f23f97798def60e8122be1fa24049f51eb239e991069f4bc1b1114b53ce' or sha256(m.read_bytes()).hexdigest()!='b7b36928dabbc531cd935fb329284ae16e9ed2e9f54aeab82382eb97c3b614ce' or out.exists():
    raise ValueError('Unexpected UX394 baseline; review integration first')
s=m.read_text()
def replace(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Unexpected ranking viewer anchor')
    s=s.replace(old,new,1)
replace(" let generation=0;const valid=g=>current()&&root.isConnected&&g===generation;",
""" let generation=0;const valid=g=>current()&&root.isConnected&&g===generation;
 // Scoped to this mounted viewer only; never persist filters or cache rows.
 let viewerDraftUx395=null,captureViewerUx395=null;
 const missingVenueUx395='__ux395_reselect_venue__';""")
replace("  if(!rows.length){body.append(el('p','選手に公開されているランキングはありません。'));",
"""  if(!rows.length){if(viewing)viewerDraftUx395=null;body.append(el('p','選手に公開されているランキングはありません。'));""")
replace("  const run=el('button','ランキングを表示');run.type='button';let query=0;",
"""  const run=el('button','ランキングを表示');run.type='button';let query=0;
  const draft=viewing?viewerDraftUx395:null;
  const retainedKind=!!draft&&[...kind.options].some(o=>o.value===draft.kind);
  if(draft){
   if(retainedKind){
    kind.value=draft.kind;
    for(const [select,key] of [[period,'period'],[gender,'gender'],[school,'school']]){
     if([...select.options].some(o=>o.value===draft[key]))select.value=draft[key];
    }
   }else{kind.add(new Option('ランキングを選択し直してください',''),0);kind.value='';}
  }
  let restoringUx395=retainedKind;
  const controlsUx395=[kind,event,period,gender,school,venue];
  if(restoringUx395)for(const select of controlsUx395)select.disabled=true;
  const canRunUx395=()=>!restoringUx395&&!!kind.value&&(kind.value==='competition'?!!event.value:venue.value!==missingVenueUx395);
  if(viewing)captureViewerUx395=()=>restoringUx395?draft:{
   kind:kind.value,event:event.value,period:period.value,gender:gender.value,school:school.value,venue:venue.value
  };""")
replace("  async function clear(options=true,initial=false){",
        "  async function clear(options=true,initial=false,preferredEventUx395=''){")
replace("run.disabled=!kind.value||race&&!event.value;","run.disabled=!canRunUx395();")
replace("if(race&&options){const previous=event.value;","if(race&&options){const previous=preferredEventUx395||event.value;")
replace("run.disabled=!event.value;","run.disabled=!canRunUx395();")
replace("  void (async()=>{try{const locs=await call('/rest/v1/team_locations?",
        "  const locationReadUx395=(async()=>{try{const locs=await call('/rest/v1/team_locations?")
replace("  run.onclick=async()=>{if(!valid(g)||run.disabled)return;",
        "  run.onclick=async()=>{if(!valid(g)||run.disabled||!canRunUx395())return;")
replace("finally{if(valid(g)&&q===query)run.disabled=false;}","finally{if(valid(g)&&q===query)run.disabled=!canRunUx395();}")
replace("  void clear(true,viewing).then(()=>{if(viewing&&valid(g)&&query===1&&!run.disabled)run.click();});",
"""  void (async()=>{
   // Keep the prior event only if it is in the newly authorized event options.
   // An explicitly cleared/removed event never silently becomes the first one.
   await clear(true,viewing&&!draft,retainedKind?draft.event:'');
   if(restoringUx395&&kind.value!=='competition'&&draft.venue)await locationReadUx395;
   if(!valid(g)||query!==1)return;
   if(draft&&!retainedKind){
    out.textContent='選択していたランキングは確認できません。ランキングを選択し直してください。';
    return;
   }
   if(restoringUx395){
    restoringUx395=false;
    for(const select of controlsUx395)select.disabled=false;
    if(kind.value!=='competition'&&draft.venue){
     if(draft.venue!==missingVenueUx395&&[...venue.options].some(o=>o.value===draft.venue))venue.value=draft.venue;
     else{
      venue.add(new Option('拠点を選択し直してください',missingVenueUx395),0);venue.value=missingVenueUx395;
      out.textContent='以前の拠点を確認できません。集計する拠点を選択し直してください。';
     }
    }
    if(kind.value==='competition'&&draft.event&&!event.value&&!out.textContent)
     out.textContent='以前の種目を確認できません。種目を選択し直してください。';
    run.disabled=!canRunUx395();
   }
   if(viewing&&!run.disabled)run.click();
  })();""")
replace("  const g=++generation;body.replaceChildren();reload.disabled=true;",
        "  const g=++generation;captureViewerUx395=null;body.replaceChildren();reload.disabled=true;")
replace(" reload.onclick=()=>load();void load();return ()=>{generation++;root.replaceChildren();};",
""" reload.onclick=()=>{
  if(viewing&&captureViewerUx395)viewerDraftUx395=captureViewerUx395();
  void load();
 };void load();return ()=>{generation++;viewerDraftUx395=null;captureViewerUx395=null;root.replaceChildren();};""")
ix=p.read_text();old="import('./ranking-share-167.mjs')"
if ix.count(old)!=1:raise ValueError('Unexpected module import anchor')
out.write_text(s);p.write_text(ix.replace(old,"import('./ranking-share-ux395.mjs')"))
print(sha256(p.read_bytes()).hexdigest(),sha256(out.read_bytes()).hexdigest())
