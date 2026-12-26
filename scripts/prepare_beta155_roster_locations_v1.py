"""Beta154 -> roster location display and combined filter, no writes or schema changes."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='fa095bc321d26ae11eae2f7f8af1b1480826bea362c51e0e836ad31a4bd8ecf8'
s=p.read_text()
def rep(old,new):
 global s
 assert s.count(old)==1,(old[:70],s.count(old));s=s.replace(old,new)
rep('学年・種目・在籍・アカウント連携で絞り込む','学年・種目・在籍・所属拠点・アカウント連携で絞り込む')
rep("  {key:'status',label:'在籍状況'},","  {key:'status',label:'在籍状況'},\n  {key:'locations155',label:'所属拠点'},")
rep("const linkLabels154=",'''const siteLabel155=(key)=>athleteCards30.find(x=>Object.hasOwn(x.athlete.locationLabels155,key))?.athlete.locationLabels155[key]||'確認できない';
const locationState155={pending:'確認中',unknown:'確認できない',none:'未設定',former:'在籍外'};
function paintLocations155(){
 for(const {athlete,locationBox} of athleteCards30){
  locationBox.replaceChildren();
  if(!['active','paused'].includes(athlete.status))continue;
  const prefix=document.createElement('span');prefix.textContent='所属拠点：';locationBox.append(prefix);
  for(const key of athlete.locations155){
   const b=document.createElement('span');b.dataset.rosterLocation155=key;b.textContent=athlete.locationLabels155[key]||locationState155[key]||'確認できない';locationBox.append(b);
  }
 }
}
function createRosterLocationLoader155(team,current){
 let revision=0;
 return async()=>{
  if(!current())return;
  const id=++revision,valid=()=>current()&&id===revision;
  const rows=athleteCards30.map(x=>x.athlete),athletes=new Set(rows.map(x=>x.id));
  const eligible=rows.filter(x=>['active','paused'].includes(x.status));
  for(const a of eligible){a.locations155=['pending'];a.locationLabels155={pending:locationState155.pending};}
  paintLocations155();
  try{
   const [sites,links]=await Promise.all([
    scheduleRows037('team_locations',{team_id:'eq.'+team,select:'team_id,id,name,is_active',order:'id.asc'},valid),
    scheduleRows037('athlete_locations',{team_id:'eq.'+team,select:'team_id,athlete_id,location_id',order:'athlete_id.asc,location_id.asc'},valid)
   ]);
   if(!valid())return;
   if(!Array.isArray(sites)||new Set(sites.map(x=>x?.id)).size!==sites.length||sites.some(x=>x?.team_id!==team||typeof x.id!=='string'||!x.id||typeof x.name!=='string'||typeof x.is_active!=='boolean'))throw Error('Unexpected location scope');
   const map=new Map(sites.map(x=>[x.id,x]));
   if(!Array.isArray(links)||links.some(x=>x?.team_id!==team||!athletes.has(x.athlete_id)||!map.has(x.location_id)))throw Error('Unexpected assignment scope');
   const memberships=await request('/rest/v1/team_members?select=role,teams(id,name)&user_id=eq.'+encodeURIComponent(uid));
   if(!valid())return;
   if(!Array.isArray(memberships)||!memberships.some(x=>x.role==='coach'&&x.teams?.id===team))throw Error('Coach scope unavailable');
   const byAthlete=new Map();
   for(const r of links){if(!byAthlete.has(r.athlete_id))byAthlete.set(r.athlete_id,new Set());byAthlete.get(r.athlete_id).add(r.location_id);}
   for(const a of eligible){
    const locs=[...(byAthlete.get(a.id)||[])].map(k=>map.get(k)).sort((a,b)=>a.name.localeCompare(b.name,'ja'));
    a.locations155=locs.length?locs.map(x=>'site:'+x.id):['none'];
    a.locationLabels155=locs.length?Object.fromEntries(locs.map(x=>['site:'+x.id,x.name+(x.is_active?'':'（停止中）')])):{none:locationState155.none};
   }
  }catch{if(!valid())return;for(const a of eligible){a.locations155=['unknown'];a.locationLabels155={unknown:locationState155.unknown};}}
  if(valid()){paintLocations155();renderAthleteFilters30();}
 };
}
const linkLabels154=''')
rep("return !values.size||values.has(athlete[key]??'');","return !values.size||(key==='locations155'?athlete.locations155.some(v=>values.has(v)):values.has(athlete[key]??''));")
rep("const values=[...new Set(athleteCards30.map(({athlete})=>athlete[key]??''))];","const values=[...new Set(athleteCards30.flatMap(({athlete})=>key==='locations155'?athlete.locations155:[athlete[key]??'']))];")
rep("values.sort(collator.compare);","values.sort(key==='locations155'?(a,b)=>collator.compare(siteLabel155(a),siteLabel155(b)):collator.compare);")
rep("key.endsWith('Link154')?(linkLabels154[value]??value):value","key.endsWith('Link154')?(linkLabels154[value]??value):key==='locations155'?siteLabel155(value):value")
rep("async function appendAthleteLocations58(card,team,athlete,generation){","async function appendAthleteLocations58(card,team,athlete,generation,refreshRoster=()=>{}){")
rep("}finally{inputs.forEach(cb=>cb.disabled=false);}","}finally{inputs.forEach(cb=>cb.disabled=false);if(current())refreshRoster();}")
rep("    if(rows.length)athleteGroups30=createAthleteSections30(list);","    const refreshLocations155=createRosterLocationLoader155(team,current);\n    if(rows.length){athleteGroups30=createAthleteSections30(list);watchLocations58(list,team,refreshLocations155);}")
rep("const linkBox=document.createElement('div');linkBox.className='roster-link154';","const linkBox=document.createElement('div');linkBox.className='roster-link154';\n      const locationBox=document.createElement('div');locationBox.className='roster-location155';\n      const state=eligible?'pending':'former';athlete.locations155=[state];athlete.locationLabels155={[state]:locationState155[state]};")
rep("card.append(name,linkBox,edit,individual,inviteActions,inviteCodes,inviteStatus);appendAthleteLocations58(card,team,athlete,generation);","card.append(name,locationBox,linkBox,edit,individual,inviteActions,inviteCodes,inviteStatus);appendAthleteLocations58(card,team,athlete,generation,refreshLocations155);")
rep("inviteStatus,linkBox});","inviteStatus,linkBox,locationBox});")
rep("paintRosterLinks154();renderAthleteFilters30();\n    if(rows.length)loadParentRoster154(team,current);","paintRosterLinks154();paintLocations155();renderAthleteFilters30();\n    if(rows.length){loadParentRoster154(team,current);refreshLocations155();}")
rep('更新154）','更新155）')
css="""#cloud20 .roster-location155{display:flex;flex-wrap:wrap;align-items:center;gap:5px;margin:5px 0;font-size:.86rem}
#cloud20 .roster-location155 [data-roster-location155]{padding:3px 7px;border-radius:7px;background:#e8f2fa;color:#244f73;overflow-wrap:anywhere}
#cloud20 .roster-location155 [data-roster-location155="unknown"],#cloud20 .roster-location155 [data-roster-location155="pending"],#cloud20 .roster-location155 [data-roster-location155="none"]{background:#f1f1f1;color:#4a4246}
"""
s=s.replace('</style>',css+'</style>',1);p.write_text(s);print(hashlib.sha256(p.read_bytes()).hexdigest())
