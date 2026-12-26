"""Activate only the verified ranking UI on exact beta111. No network; no deployment.
Prerequisite: guarded live beta database migration succeeded and catalog check passed.
"""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]).resolve();w=p.with_name('sw.js')
def h(path):return hashlib.sha256(path.read_bytes()).hexdigest()
assert h(p)=='4ae1c1dd0aeae139a80931a9409049e64c0b05406a1e417ce5a37784cec9c713'
assert h(w)=='f5d4a976191144b07969087361a4e5f3fb1f2ea52e15023aef0c29a61dc700e9'
assert h(p.with_name('ranking-share-v1.mjs'))=='5686e0614fc538babb831d49005ffe2ee687e3633a726aacbe6907582eb3ceee'
MOUNT="function mountRankingSectionV1(detail,scope,memberSession=null){\n let dispose=null,revision=0;const body=detail.lastElementChild;\n const clear=()=>{revision++;dispose?.();dispose=null;body.replaceChildren();detail.open=false;};\n clearParentView035.set(detail,clear);\n detail.addEventListener('toggle',async()=>{\n  const g=++revision;dispose?.();dispose=null;body.replaceChildren();\n  if(!detail.open||detail.hidden||!token)return;\n  const selected=scope(),session=token,auth=authRevision,membership=membershipGeneration22;\n  const current=()=>g===revision&&detail.isConnected&&detail.open&&!detail.hidden&&token===session&&auth===authRevision&&membership===membershipGeneration22&&(!memberSession||memberSession===session)&&selected.team===scope().team&&selected.athlete===scope().athlete&&selected.role===scope().role&&$('manage45').dataset.cloudTab==='records';\n  const call=(path,opts)=>{if(!current())throw Error('Inactive ranking scope');return request(path,opts);};\n  try{const {mountRankingShareV1}=await import('./ranking-share-v1.mjs');if(current())dispose=mountRankingShareV1(body,{...selected,call,current,card:rankingCardV1,list:rankingListV1,format:formatResult56,writePending:rankingSharePendingV1});}\n  catch{if(current())body.textContent='ランキングを開けませんでした。開き直してお試しください。';}\n });\n return clear;\n}\nconst clearRankingShareCoachV1=mountRankingSectionV1($('rankingShareCoachV1'),()=>({team:$('team21').value,role:'coach'}));\nfunction appendRankingShareV1(panel,team,athlete,role,session){\n const detail=document.createElement('details'),h=document.createElement('summary'),body=document.createElement('div');\n h.textContent=role==='parent'?'お子さんのランキング共有設定':'チームランキング・自分の共有設定';detail.append(h,body);panel.append(detail);\n mountRankingSectionV1(detail,()=>({team,athlete:athlete.id,role}),session);\n}\n"
s=p.read_text()
def replace(old,new):
 global s
 assert s.count(old)==1,(old[:100],s.count(old))
 s=s.replace(old,new)
replace('<p class="rank-menu-notice-v1">選手への公開設定：接続準備中。現時点では、この画面で公開・非公開を変更できません。</p>','<details id="rankingShareCoachV1"><summary>選手へのランキング公開設定</summary><div></div></details>')
replace(':not(#teamRanking68):not(#historicalRanking68)',':not(#teamRanking68):not(#rankingShareCoachV1):not(#historicalRanking68)')
replace('const clearParentView035=new WeakMap();','const clearParentView035=new WeakMap();\nlet rankingSharePendingV1=new Map();')
replace('function reset(){reflectionFeedbackPending052=','function reset(){rankingSharePendingV1=new Map();reflectionFeedbackPending052=')
replace("$('team21').onchange=()=>{","$('team21').onchange=()=>{clearRankingShareCoachV1();")
replace('  appendRankingPreference57(panel,team,athlete,session);','  appendRankingShareV1(panel,team,athlete,role,session);')
replace("""if(!panel.querySelector('[data-ranking-team="'+r.teams.id+'"]')){const holder=document.createElement('div');holder.dataset.rankingTeam=r.teams.id;panel.append(holder);appendSharedDistance035(holder,r.teams.id,session);}""",'')
replace("function clearMenus23(){\n  clearCompetitionRankingV1();","function clearMenus23(){\n  clearRankingShareCoachV1();\n  clearCompetitionRankingV1();")
replace("else if(tab!=='records'){clearCompetitionRankingV1();clearRanking41();}","else if(tab!=='records'){clearRankingShareCoachV1();clearCompetitionRankingV1();clearRanking41();}")
start=s.index('function appendSharedDistance035(');end=s.index('function appendCorrection55(',start)
s=s[:start]+MOUNT+s[end:]
assert 'rpc/shared_distance_ranking' not in s and 'appendRankingPreference57(' not in s and 'appendSharedDistance035(' not in s
replace('SAKURA ONE · β版 0.52（更新111）','SAKURA ONE · β版 0.52（更新112）')
t=w.read_text();assert t.count('-ui111')==1;t=t.replace('-ui111','-ui112')
p.write_text(s);w.write_text(t)
print(h(p),h(w))
