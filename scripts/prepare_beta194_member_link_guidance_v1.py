"""Beta193 -> 194: role-aware guidance for a visible team with no linked record.
No new backend calls, role modifications, or access expansion.
"""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='35beae328f1e995d2b9035e9a41799a0d8872b29e91e087649e5c811198e4978'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:95],s.count(a))
 s=s.replace(a,b)
rep('（更新193）','（更新194）')
rep(""" const members=$('member22');
 if(parent&&!coach&&!athlete&&members.querySelector('[data-parent-access-v1]')&&!members.querySelector('[data-parent-athlete]')){
  appendParentAccessHelpV1(group,token);
  return;
 }""",""" const members=$('member22'),missingParents194=[...members.querySelectorAll('[data-parent-access-v1]')],missingAthletes194=[...members.querySelectorAll('[data-athlete-access194]')];
 const ownAthlete194=!!members.querySelector('[data-home-diary-owner-v1=athlete]');
 if(parent&&!coach&&!athlete&&missingParents194.length&&!members.querySelector('[data-parent-athlete]')){
  for(const help of missingParents194)appendParentAccessHelpV1(group,token,help.missingTeam194);
  return;
 }""")
rep(""" if(athlete){
  diary(true);attendance();""",""" const missingGuides194=()=>{
  if(athlete)for(const help of missingAthletes194)appendAthleteAccessHelp194(group,session,help.missingTeam194);
  if(parent)for(const help of missingParents194)appendParentAccessHelpV1(group,session,help.missingTeam194);
 };
 if(athlete){
  if(missingAthletes194.length&&!ownAthlete194){missingGuides194();contact();return;}
  diary(true);attendance();""")
rep("best('自己ベストを入力');contact();\n  // A mixed", "best('自己ベストを入力');contact();missingGuides194();\n  // A mixed")
rep("diary(false);best('お子さんの自己ベストを確認');contact();","diary(false);best('お子さんの自己ベストを確認');contact();missingGuides194();")
# Do not expose a false record form when a pure athlete has no own linked
# athlete record. Keep team schedule/contact and historical sections.
rep(""" const parentOnly=ordinaryRoles.has('parent')&&!ordinaryRoles.has('athlete')&&!coach;
 const devTitle""",""" const parentOnly=ordinaryRoles.has('parent')&&!ordinaryRoles.has('athlete')&&!coach;
 const missingOwn194=!coach&&!ordinaryRoles.has('parent')&&ordinaryRoles.has('athlete')&&$('member22').querySelector('[data-athlete-access194]')&&!$('member22').querySelector('[data-home-diary-owner-v1=athlete]');
 if(missingOwn194){dev.open=false;dev.hidden=true;}
 const devTitle""")
# Keep parent linked/team closure and member notices. Avoid fetching practice
# menus for the one scope in which there is no linked record from which to
# choose the intended team/athlete. (Historical/paused own record unchanged.)
rep(""" const parentHome=teamNotesMembership052.some(m=>m.role==='parent')&&!teamNotesMembership052.some(m=>['coach','athlete'].includes(m.role));
 if(parentHome){""",""" const parentHome=teamNotesMembership052.some(m=>m.role==='parent')&&!teamNotesMembership052.some(m=>['coach','athlete'].includes(m.role));
 const memberPanel194=$('member22');
 if(!coach103&&teamNotesMembership052.some(m=>m.role==='athlete')&&memberPanel194.querySelector('[data-athlete-access194]')&&!memberPanel194.querySelector('[data-home-diary-owner-v1=athlete], [data-parent-athlete]'))return;
 if(parentHome){""")
rep("""function appendParentAccessHelpV1(panel,session){
 const help=document.createElement('div');help.className='item';help.dataset.parentAccessV1='';""","""function appendParentAccessHelpV1(panel,session,teamName=''){
 const help=document.createElement('div');help.className='item';help.dataset.parentAccessV1='';help.missingTeam194=teamName;""")
rep(""" help.append(title,guide,action);panel.append(help);
}
function appendParentAthletes035""",""" if(teamName)help.append(scheduleElement037('p','チーム：'+teamName));
 help.append(title,guide,action);panel.append(help);
}
function appendAthleteAccessHelp194(panel,session,teamName=''){
 const help=document.createElement('div');help.className='item';help.dataset.athleteAccess194='';help.missingTeam194=teamName;
 const revision=authRevision,generation=membershipGeneration22;
 if(teamName)help.append(scheduleElement037('p','チーム：'+teamName));
 const title=scheduleElement037('h4','選手情報が表示されません'),guide=scheduleElement037('p','所属チームは確認できましたが、選手情報が表示されません。未使用の選手用招待コードがあれば、このアカウントのまま入力してください。参加済みの場合はコーチに確認し、連携後にログインし直してください。');
 const action=scheduleButton037('選手用招待コードの入力へ',()=>{
  if(!session||session!==token||revision!==authRevision||generation!==membershipGeneration22||!help.isConnected)return;
  chooseCloudTab49('manage');$('join22').scrollIntoView({block:'center'});$('code22').focus({preventScroll:true});
 });action.style.minHeight='44px';
 help.append(title,guide,action);panel.append(help);
}
function appendParentAthletes035""")
rep("for(const help of document.querySelectorAll('[data-parent-access-v1]'))help.remove();","for(const help of document.querySelectorAll('[data-parent-access-v1],[data-athlete-access194]'))help.remove();")
rep("const panel=$('member22'),emptyParentTeams=[];panel.replaceChildren();","const panel=$('member22'),emptyParentTeams=[],emptyAthleteTeams194=[];panel.replaceChildren();")
rep("""else{const placeholder=document.createElement('div');panel.append(placeholder);emptyParentTeams.push(placeholder);}
 }else for(const a of list.filter(a=>a.user_id===uid)){appendMemberAthlete035(panel,r.teams.id,a,r.role,session,r.teams.name);}""","""else{const placeholder=document.createElement('div');panel.append(placeholder);emptyParentTeams.push({placeholder,teamName:r.teams.name});}
 }else{
  const own=list.filter(a=>a.user_id===uid);
  for(const a of own)appendMemberAthlete035(panel,r.teams.id,a,r.role,session,r.teams.name);
  if(r.role==='athlete'&&!own.length){const placeholder=document.createElement('div');panel.append(placeholder);emptyAthleteTeams194.push({placeholder,teamName:r.teams.name});}
 }""")
rep("for(const placeholder of emptyParentTeams)appendParentAccessHelpV1(placeholder,session);","""for(const {placeholder,teamName} of emptyParentTeams)appendParentAccessHelpV1(placeholder,session,teamName);
 for(const {placeholder,teamName} of emptyAthleteTeams194)appendAthleteAccessHelp194(placeholder,session,teamName);""")
p.write_text(s)
