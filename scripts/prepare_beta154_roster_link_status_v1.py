"""Exact beta153 UI: coach roster link status, no write or schema changes."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='24f759962fc6e6d1aa28e057104d6810a09a4be9eebfd2c44406b5e2570888ba'
s=p.read_text()
def rep(old,new):
 global s
 assert s.count(old)==1,(old[:70],s.count(old));s=s.replace(old,new)
rep('<summary>学年・種目・在籍状況で絞り込む</summary>','<summary>学年・種目・在籍・アカウント連携で絞り込む</summary>')
rep('<p id="athleteCount30" role="status"></p>','<p id="athleteCount30" role="status"></p><p id="athleteLinkSummary154" role="status"></p>')
rep("  {key:'status',label:'在籍状況'}\n];","""  {key:'status',label:'在籍状況'},
  {key:'athleteLink154',label:'選手アカウント'},
  {key:'parentLink154',label:'保護者の紐付け'}
];
const linkLabels154={linked:'連携済み',unlinked:'未連携',unknown:'確認できない',pending:'確認中',former:'在籍外',disabled:'対象外'};
function paintRosterLinks154(){
 const active=athleteCards30.filter(x=>x.athlete.status==='active');
 const status=(key)=>active.filter(x=>x.athlete[key]==='linked').length;
 const unlinked=(key)=>active.filter(x=>x.athlete[key]==='unlinked').length;
 const text=(key,label)=>label+'：連携済み '+status(key)+'名 ／ 未連携 '+unlinked(key)+'名'+(active.length-status(key)-unlinked(key)?' ／ 確認中・未確認 '+(active.length-status(key)-unlinked(key))+'名':'');
 const parentEnabled=active.some(x=>x.athlete.parentLink154!=='disabled');
 $('athleteLinkSummary154').textContent='在籍 '+active.length+'名。'+text('athleteLink154','選手')+(parentEnabled?'。'+text('parentLink154','保護者と紐付いた選手'):'')+'。連携状況はログイン状況とは異なります。';
 for(const {athlete,linkBox} of athleteCards30){
  if(!linkBox)continue;
  linkBox.replaceChildren();
  if(!['active','paused'].includes(athlete.status))continue;
  for(const [key,label] of [['athleteLink154','選手'],['parentLink154','保護者']]){
   const value=athlete[key];if(value==='disabled')continue;
   const badge=document.createElement('span');badge.dataset.rosterLink154=value;badge.textContent=label+'：'+(linkLabels154[value]||'確認できない');linkBox.append(badge);
  }
 }
}
async function loadParentRoster154(team,current){
 if(teamSettings039.get(team)?.show_guardians===false)return;
 const rows=athleteCards30.map(x=>x.athlete),ids=new Set(rows.map(x=>x.id));
 try{
  const links=await scheduleRows037('parent_links',{select:'team_id,athlete_id',team_id:'eq.'+team,order:'athlete_id.asc,parent_user_id.asc'},current);
  if(!current())return;
  if(!Array.isArray(links)||links.some(x=>x?.team_id!==team||!ids.has(x.athlete_id)))throw Error('Unexpected parent link scope');
  const memberships=await request('/rest/v1/team_members?select=role,teams(id,name)&user_id=eq.'+encodeURIComponent(uid));
  if(!current())return;
  if(!Array.isArray(memberships)||!memberships.some(x=>x.role==='coach'&&x.teams?.id===team))throw Error('Coach scope unavailable');
  const linked=new Set(links.map(x=>x.athlete_id));
  for(const athlete of rows)if(['active','paused'].includes(athlete.status))athlete.parentLink154=linked.has(athlete.id)?'linked':'unlinked';
 }catch{if(!current())return;for(const athlete of rows)if(['active','paused'].includes(athlete.status))athlete.parentLink154='unknown';}
 if(current()){paintRosterLinks154();renderAthleteFilters30();}
}""")
rep("  $('athleteCount30').textContent='';\n}","  $('athleteCount30').textContent='';$('athleteLinkSummary154').textContent='';\n}")
rep("    const values=[...new Set(athleteCards30.map(({athlete})=>athlete[key]??''))];","""    const values=[...new Set(athleteCards30.map(({athlete})=>athlete[key]??''))];
    if(key==='parentLink154'&&values.every(v=>v==='disabled'||v==='former'))continue;""")
rep("      choice.append(control,value?(key==='status'?(labels21[value]??value):value):'未設定');","      choice.append(control,value?(key==='status'?(labels21[value]??value):key.endsWith('Link154')?(linkLabels154[value]??value):value):'未設定');")
rep("  status.textContent='取得中…';\n  try{\n    if(!team||!current())","  status.textContent='取得中…';$('athleteLinkSummary154').textContent='';\n  try{\n    if(!team||!current())")
rep("select:'id,name,grade,event,status,competition_category',team_id:'eq.'+team,order:'name.asc,id.asc'","select:'id,name,grade,event,status,competition_category,user_id,team_id',team_id:'eq.'+team,order:'name.asc,id.asc'")
rep("    status.textContent=rows.length?'':'登録済みの選手はいません。';","""    if(!Array.isArray(rows)||new Set(rows.map(x=>x?.id)).size!==rows.length||rows.some(x=>!x?.id||x.team_id!==team||typeof x.name!=='string'||!Object.hasOwn(labels21,x.status)))throw Error('Invalid roster response');
    status.textContent=rows.length?'':'登録済みの選手はいません。';""")
rep("    for(const athlete of rows){\n      const card=document.createElement('div');","""    for(const row of rows){
      const {user_id,...athlete}=row,eligible=['active','paused'].includes(athlete.status);
      athlete.athleteLink154=eligible?(user_id===null?'unlinked':typeof user_id==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(user_id)?'linked':'unknown'):'former';
      athlete.parentLink154=eligible?(teamSettings039.get(team)?.show_guardians===false?'disabled':'pending'):'former';
      const card=document.createElement('div');
      const linkBox=document.createElement('div');linkBox.className='roster-link154';""")
rep("card.append(name,edit,individual,inviteActions,inviteCodes,inviteStatus);appendAthleteLocations58","card.append(name,linkBox,edit,individual,inviteActions,inviteCodes,inviteStatus);appendAthleteLocations58")
rep("athleteCards30.push({athlete,card,inviteActions,inviteCodes,inviteStatus});","athleteCards30.push({athlete,card,inviteActions,inviteCodes,inviteStatus,linkBox});")
rep("    renderAthleteFilters30();\n  }catch{\n    if(!current())return;\n    list.replaceChildren();athleteCards30=[];","    paintRosterLinks154();renderAthleteFilters30();\n    if(rows.length)loadParentRoster154(team,current);\n  }catch{\n    if(!current())return;\n    $('athleteLinkSummary154').textContent='';list.replaceChildren();athleteCards30=[];")
rep('更新153）','更新154）')
css="""#cloud20 .roster-link154{display:flex;flex-wrap:wrap;gap:5px;margin:5px 0}
#cloud20 .roster-link154 span{padding:4px 8px;border-radius:8px;background:#f1f1f1;color:#4a4246;font-size:.82rem;overflow-wrap:anywhere}
#cloud20 .roster-link154 [data-roster-link154="linked"]{background:#e6f4ec;color:#24684d}
#cloud20 .roster-link154 [data-roster-link154="unlinked"]{background:#fff1df;color:#8b501b}
#cloud20 #athleteLinkSummary154{overflow-wrap:anywhere;font-size:.9rem}
"""
s=s.replace('</style>',css+'</style>',1);p.write_text(s);print(hashlib.sha256(p.read_bytes()).hexdigest())
