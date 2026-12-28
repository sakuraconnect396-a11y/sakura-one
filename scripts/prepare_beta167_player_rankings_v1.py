"""Beta166 -> dedicated athlete ranking viewer at top of Records, independent consent controls."""
from pathlib import Path
import sys,hashlib
d=Path(sys.argv[1])/'dist'
p=d/'index.html';mod=d/'ranking-share-v1.mjs';new=d/'ranking-share-167.mjs'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='45853d6a53d8790a1c94ae9f79c8e37b4e9c4d791953e425f2a103f5bae84256'
assert not new.exists()
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
replace('<details id="historicalMember139" class="item" hidden>', '<section id="athleteRankingHub167" class="item" hidden aria-labelledby="athleteRankingTitle167"><h2 id="athleteRankingTitle167">チームランキング</h2><p class="rank-v1-caption">公開されたランキングを見られます。自分の記録の共有は別に設定できます。</p><div id="athleteRankingGroups167"></div></section><details id="historicalMember139" class="item" hidden>')
replace('function reset(){competitionIntent166=null;', 'function reset(){clearAthleteRankingHub167();competitionIntent166=null;')
replace('async function membership22(){\n closeHistorical139();','async function membership22(){\n clearAthleteRankingHub167();closeHistorical139();')
replace("else for(const a of list.filter(a=>a.user_id===uid)){appendMemberAthlete035(panel,r.teams.id,a,r.role,session);}",
"else for(const a of list.filter(a=>a.user_id===uid)){appendMemberAthlete035(panel,r.teams.id,a,r.role,session,r.teams.name);}")
replace("function appendMemberAthlete035(panel,team,athlete,role,session){","function appendMemberAthlete035(panel,team,athlete,role,session,teamName=''){")
replace("""  appendRankingShareV1(panel,team,athlete,role,session);
  markMemberRecordQuickV1(panel.lastElementChild,'ranking',team,athlete,role);""",
"""  appendRankingShareV1(panel,team,athlete,role,session,teamName);""")
replace("function mountRankingSectionV1(detail,scope,memberSession=null){","function mountRankingSectionV1(detail,scope,memberSession=null,mode='combined'){")
replace("const {mountRankingShareV1}=await import('./ranking-share-v1.mjs');if(current())dispose=mountRankingShareV1(body,{...selected,call,current,card:rankingCardV1,list:rankingListV1,format:formatResult56,writePending:rankingSharePendingV1});",
"const {mountRankingShareV1}=await import('./ranking-share-167.mjs');if(current())dispose=mountRankingShareV1(body,{...selected,mode,call,current,card:rankingCardV1,list:rankingListV1,format:formatResult56,writePending:rankingSharePendingV1});")
replace("""function appendRankingShareV1(panel,team,athlete,role,session){
 const detail=document.createElement('details'),h=document.createElement('summary'),body=document.createElement('div');
 h.textContent=role==='parent'?'お子さんのランキング共有設定':'チームランキング・自分の共有設定';detail.append(h,body);panel.append(detail);
 mountRankingSectionV1(detail,()=>({team,athlete:athlete.id,role}),session);
}""",
"""function closeAthleteRankingHub167(){
 const hub=$('athleteRankingHub167');hub.hidden=true;
 for(const detail of $('athleteRankingGroups167').querySelectorAll('details[data-athlete-ranking167]'))clearParentView035.get(detail)?.();
}
function clearAthleteRankingHub167(){
 closeAthleteRankingHub167();$('athleteRankingGroups167').replaceChildren();
}
function showAthleteRankingHub167(tab){
 const hub=$('athleteRankingHub167'),groups=$('athleteRankingGroups167');
 if(tab!=='records'||!token||!groups.childElementCount){closeAthleteRankingHub167();return;}
 hub.hidden=false;
}
function appendRankingShareV1(panel,team,athlete,role,session,teamName=''){
 if(role==='athlete'&&athlete.user_id===uid){
  const groups=$('athleteRankingGroups167'),group=document.createElement('section');
  group.className='athleteRankGroup167';group.append(scheduleElement037('h3',teamName||'所属チーム'));
  for(const [mode,title,help] of [['viewer','ランキングを見る','競技記録・練習量など'],['settings','自分の記録の共有設定','ランキングに自分の名前・記録を載せるか']]){
   const detail=document.createElement('details'),h=document.createElement('summary'),body=document.createElement('div');
   detail.dataset.athleteRanking167=mode;detail.dataset.athleteRankTeam167=team;
   h.append(scheduleElement037('span',title),scheduleElement037('small',help));detail.append(h,body);group.append(detail);
   detail.addEventListener('toggle',()=>{if(detail.open)for(const other of groups.querySelectorAll('details[data-athlete-ranking167]'))if(other!==detail&&other.open)clearParentView035.get(other)?.();});
   mountRankingSectionV1(detail,()=>({team,athlete:athlete.id,role}),session,mode);
  }
  groups.append(group);return;
 }
 if(role!=='parent')return;
 const detail=document.createElement('details'),h=document.createElement('summary'),body=document.createElement('div');
 h.textContent='お子さんのランキング共有設定';detail.append(h,body);panel.append(detail);
 mountRankingSectionV1(detail,()=>({team,athlete:athlete.id,role}),session);
 markMemberRecordQuickV1(detail,'ranking',team,athlete,role);
}""")
replace(" updateMemberTab035($('member22'),tab);\n renderRecordQuickV1(tab,coach);"," updateMemberTab035($('member22'),tab);\n showAthleteRankingHub167(tab);\n renderRecordQuickV1(tab,coach);")
# Historical menu was repositioned after recordQuickV1 at every render; keep athlete hub top.
replace(" $('recordQuickV1').after($('historicalMember139'));"," $('recordQuickV1').after($('historicalMember139'));\n if(tab==='records'&&!$('athleteRankingHub167').hidden)$('manage45').prepend($('athleteRankingHub167'));")
replace('</head>', '''<style id="athleteRankingStyle167">
#cloud20 #athleteRankingHub167{margin:0 0 14px;padding:14px;background:#fff0f6;border:1px solid #ead0df;border-radius:14px;min-width:0}
#athleteRankingHub167 h2{margin:0;color:#841344;font-size:1.18rem}
#athleteRankingHub167 h3{margin:12px 0 6px;font-size:1rem;overflow-wrap:anywhere}
#athleteRankingHub167 .athleteRankGroup167{border-top:1px solid #ead0df;padding:8px 0 0;margin-top:8px;min-width:0}
#athleteRankingHub167 details{margin:8px 0;border:1px solid #e2c4d2;border-radius:12px;background:#fae9f1;min-width:0;overflow:hidden}
#athleteRankingHub167 details>summary{min-height:56px;padding:12px;color:#841344;font-weight:750;cursor:pointer;overflow-wrap:anywhere}
#athleteRankingHub167 details>summary small{display:block;font-weight:400;color:#604653;margin-top:4px}
#athleteRankingHub167 details>div{padding:10px;min-width:0;background:#fff5f9}
#athleteRankingHub167 [data-athlete-ranking167=viewer]>summary{background:#f7dce9;border-left:5px solid #b21a56}
#athleteRankingHub167 [data-athlete-ranking167=settings]>summary{background:#fff0f6}
#athleteRankingHub167 :is(button,select){min-height:44px;max-width:100%;box-sizing:border-box;white-space:normal;overflow-wrap:anywhere}
</style></head>''')
replace('更新166','更新167')
p.write_text(s)
s=mod.read_text()
replace("export function mountRankingShareV1(root,{role,team,athlete,call,current,card,list,format,writePending,now=()=>new Date()}){",
"export function mountRankingShareV1(root,{role,team,athlete,mode='combined',call,current,card,list,format,writePending,now=()=>new Date()}){")
replace("const reload=el('button','公開設定を更新','soft');", "const viewing=role==='athlete'&&mode==='viewer',ownOnly=role==='athlete'&&mode==='settings';\n const reload=el('button',viewing?'ランキングを更新':'公開設定を更新','soft');")
replace("if(!rows.length){body.append(el('p','選手に公開されているランキングはありません。'));return;}",
"if(!rows.length){body.append(el('p','選手に公開されているランキングはありません。'));if(viewing)body.append(el('p','コーチが公開すると、ここから確認できるようになります。','rank-v1-caption'));return;}")
replace("  async function clear(options=true){","  async function clear(options=true,initial=false){")
replace("     event.value=[...event.options].some(o=>o.value===previous)?previous:'';",
"     event.value=previous&&[...event.options].some(o=>o.value===previous)?previous:initial&&entries.length?event.options[1].value:'';")
replace("     if(!entries.length)out.textContent='表示できる競技記録がありません。';run.disabled=!event.value;",
"     if(!entries.length)out.textContent='表示できる競技記録がありません。';run.disabled=!event.value;")
# The two preceding lines' second is intentionally unchanged; auto-run after initial options load.
replace("  void clear(true);\n  // Existing location read policy", "  // Existing location read policy")
replace("    if(filtered.length<3){out.textContent='表示できる記録がありません。';return;}",
"    if(filtered.length<3){out.textContent='表示できる記録がありません。';if(viewing)out.append(el('p','公開対象の記録がないか、対象が3人未満のため順位が非表示です。期間や絞り込みも確認してください。','rank-v1-caption'));return;}")
replace("   }catch{if(valid(g)&&q===query)out.textContent='公開されていないか、全件取得できませんでした。公開設定を更新してください。';}",
"   }catch{if(valid(g)&&q===query)out.textContent=viewing?'公開されていないか、全件取得できませんでした。ランキングを更新してください。':'公開されていないか、全件取得できませんでした。公開設定を更新してください。';}")
replace("out.textContent='種目を取得できません。公開設定を更新してください。';", "out.textContent=viewing?'種目を取得できません。ランキングを更新してください。':'種目を取得できません。公開設定を更新してください。';")
replace("  };\n }\n async function load(note=''){","  };\n  void clear(true,viewing).then(()=>{if(viewing&&valid(g)&&query===1&&!run.disabled)run.click();});\n }\n async function load(note=''){")
replace("status.textContent='公開設定を取得中…';", "status.textContent=viewing?'ランキングの公開状況を確認中…':'公開設定を取得中…';")
replace("   const messages=await reconcile(g);if(!valid(g))return;\n   const got=await readSettings(role==='parent');if(!valid(g))return;\n   const own=role==='athlete'&&athlete?await readSettings(true):[];if(!valid(g))return;",
"""   const messages=viewing?[]:await reconcile(g);if(!valid(g))return;
   const got=await readSettings(role==='parent'||ownOnly);if(!valid(g))return;
   const own=role==='athlete'&&athlete&&!viewing&&!ownOnly?await readSettings(true):[];if(!valid(g))return;""")
replace("""   }else if(role==='athlete'){
    playerView(got,g);if(athlete)body.append(el('h4','自分の記録の共有'),...own.map(r=>settingsRow(r,true,g)));
   }else""",
"""   }else if(role==='athlete'){
    if(viewing)playerView(got,g);
    else if(ownOnly){body.append(el('p','公開されたランキングに自分の名前と記録を載せるかを選びます。共有しなくても閲覧できます。','rank-v1-caption'));if(!got.length)body.append(el('p','共有設定できるランキングはまだありません。'));for(const r of got)body.append(settingsRow(r,true,g));}
    else{playerView(got,g);if(athlete)body.append(el('h4','自分の記録の共有'),...own.map(r=>settingsRow(r,true,g)));}
   }else""")
replace("status.textContent='公開設定を取得できません。もう一度更新してください。';", "status.textContent=viewing?'ランキングの公開状況を確認できません。ランキングを更新してください。':'公開設定を取得できません。もう一度更新してください。';")
new.write_text(s)
