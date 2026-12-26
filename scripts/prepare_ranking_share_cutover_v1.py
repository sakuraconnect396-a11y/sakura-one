"""Create an isolated candidate, never apply to the live Site automatically.
Requires catalog-verified, separately approved and tested SQL cutover.
"""
from pathlib import Path
import sys, shutil
src=Path(sys.argv[1]).resolve();dst=Path(sys.argv[2]).resolve()
if src==dst or dst.exists(): raise SystemExit("Use a new isolated output directory")
if not (src/'index.html').is_file() or not (src/'ranking-share-v1.mjs').is_file():raise SystemExit("Missing source")
dst.mkdir()
for p in src.iterdir():
 if p.is_file() and p.suffix in ('.html','.mjs','.js','.png','.webmanifest','.svg','.css'):shutil.copy2(p,dst/p.name)
s=(dst/'index.html').read_text()
def replace(old,new):
 global s
 if s.count(old)!=1:raise SystemExit("Unexpected current source: "+old[:100])
 s=s.replace(old,new)
# Display coach settings separately and keep existing coach-only analytical rankings.
replace(':not(#teamRanking68):not(#historicalRanking68)',':not(#teamRanking68):not(#rankingShareCoachV1):not(#historicalRanking68)')
replace('<details id="teamRanking68">','<details id="rankingShareCoachV1"><summary>選手へのランキング公開設定</summary><div></div></details><details id="teamRanking68">')
replace('const clearParentView035=new WeakMap();','const clearParentView035=new WeakMap();\nlet rankingSharePendingV1=new Map();')
replace('function reset(){reflectionFeedbackPending052=','function reset(){rankingSharePendingV1=new Map();reflectionFeedbackPending052=')
replace("$('team21').onchange=()=>{","$('team21').onchange=()=>{clearRankingShareCoachV1();")
replace('function appendSharedDistance035(','''function mountRankingSectionV1(detail,scope,memberSession=null){
 let dispose=null,revision=0;const body=detail.lastElementChild;
 const clear=()=>{revision++;dispose?.();dispose=null;body.replaceChildren();detail.open=false;};
 clearParentView035.set(detail,clear);
 detail.addEventListener('toggle',async()=>{
  const g=++revision;dispose?.();dispose=null;body.replaceChildren();
  if(!detail.open||detail.hidden||!token)return;
  const selected=scope(),session=token,auth=authRevision,membership=membershipGeneration22;
  const current=()=>g===revision&&detail.isConnected&&detail.open&&!detail.hidden&&token===session&&auth===authRevision&&membership===membershipGeneration22&&(!memberSession||memberSession===session)&&selected.team===scope().team&&selected.athlete===scope().athlete&&selected.role===scope().role&&$('manage45').dataset.cloudTab==='records';
  const call=(path,opts)=>{if(!current())throw Error('Inactive ranking scope');return request(path,opts);};
  try{const {mountRankingShareV1}=await import('./ranking-share-v1.mjs');if(current())dispose=mountRankingShareV1(body,{...selected,call,current,card:rankingCardV1,list:rankingListV1,format:formatResult56,writePending:rankingSharePendingV1});}
  catch{if(current())body.textContent='ランキングを開けませんでした。開き直してお試しください。';}
 });
 return clear;
}
const clearRankingShareCoachV1=mountRankingSectionV1($('rankingShareCoachV1'),()=>({team:$('team21').value,role:'coach'}));
function appendRankingShareV1(panel,team,athlete,role,session){
 const detail=document.createElement('details'),h=document.createElement('summary'),body=document.createElement('div');
 h.textContent=role==='parent'?'お子さんのランキング共有設定':'チームランキング・自分の共有設定';detail.append(h,body);panel.append(detail);
 mountRankingSectionV1(detail,()=>({team,athlete:athlete.id,role}),session);
}
function appendSharedDistance035(''')
# Avoid JS initialization TDZ: mount is called where clearParentView035 is already defined.
replace('  appendRankingPreference57(panel,team,athlete,session);','  appendRankingShareV1(panel,team,athlete,role,session);')
# Match exact predecessor block, preserving member identity and all non-ranking behavior.
old="""if(!panel.querySelector('[data-ranking-team="'+r.teams.id+'"]')){const holder=document.createElement('div');holder.dataset.rankingTeam=r.teams.id;panel.append(holder);appendSharedDistance035(holder,r.teams.id,session);}"""
replace(old,'')
replace("function clearMenus23(){\n  clearCompetitionRankingV1();","function clearMenus23(){\n  clearRankingShareCoachV1();\n  clearCompetitionRankingV1();")
replace("else if(tab!=='records'){clearCompetitionRankingV1();clearRanking41();}","else if(tab!=='records'){clearRankingShareCoachV1();clearCompetitionRankingV1();clearRanking41();}")
# Remove retired entry points entirely rather than leaving callable UI helpers.
start=s.index('function appendSharedDistance035(')
end=s.index('function appendCorrection55(',start)
s=s[:start]+s[end:]
if 'rpc/shared_distance_ranking' in s or 'appendRankingPreference57(' in s or 'appendSharedDistance035(' in s:
 raise SystemExit('Legacy ranking path remains')
(dst/'index.html').write_text(s)
