"""Combined local beta236: linked-child home picker plus safe calendar initial read retry."""
from pathlib import Path
import hashlib,sys
assert len(sys.argv)==3
src,dst=map(Path,sys.argv[1:]);raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='77c5fb3cc05562fb83efdce80ad0be9dda22684dfd2abc6de394e58c26e7c11e','Rebase newer source explicitly.'
s=raw.decode()
def replace(old,new):
 global s
 assert s.count(old)==1,old[:150]
 s=s.replace(old,new)
replace("""async function openSchedule037(){
 const session=token,body=$('seasonScheduleBody037'),root=document.createElement('div');
 body.replaceChildren(root);root.textContent='取得中…';
 const current=()=>session===token&&root.isConnected;""","""async function openSchedule037(){
 const session=token,owner=uid,revision=authRevision,memberGeneration=membershipGeneration22,body=$('seasonScheduleBody037'),root=document.createElement('div');
 body.replaceChildren(root);root.textContent='予定を読み込み中…';
 const current=()=>!!session&&session===token&&owner===uid&&revision===authRevision&&memberGeneration===membershipGeneration22&&root.isConnected;
 function scheduleStartError236(target,text,valid,retry){
  if(!valid())return;
  const status=scheduleElement037('p',text+' 通信状況を確認して、もう一度読み込んでください。');
  status.setAttribute('role','status');
  const button=scheduleButton037('予定を再読み込み',()=>{
   if(!valid()||!button.isConnected||button.disabled||$('seasonSchedule037').hidden)return;
   button.disabled=true;void retry();
  });
  button.dataset.calendarStartRetry236='';button.style.cssText='width:100%;min-height:44px;box-sizing:border-box';
  target.replaceChildren(status,button);
 }""")
replace("""   const view=document.createElement('div');work.replaceChildren(view);view.textContent='取得中…';
   try{
    const [allAthletes,links,locations,affiliations]=await Promise.all([
     scheduleRows037('athletes',{team_id,select:'id,name,status,user_id',order:'id'}),
     roles.has('parent')?scheduleRows037('parent_links',{team_id,parent_user_id:'eq.'+uid,select:'athlete_id',order:'athlete_id'}):[],
     scheduleRows037('team_locations',{team_id,select:'id,name,is_active,practice_days',order:'name,id'}),
     scheduleRows037('athlete_locations',{team_id,select:'athlete_id,location_id',order:'athlete_id,location_id'})
    ]);
    if(!current()||!view.isConnected)return;""","""   const view=document.createElement('div');work.replaceChildren(view);view.textContent='予定を読み込み中…';
   const viewCurrent=()=>current()&&view.isConnected&&teamControl.select.value===team;
   try{
    const [allAthletes,links,locations,affiliations]=await Promise.all([
     scheduleRows037('athletes',{team_id,select:'id,name,status,user_id',order:'id'},viewCurrent),
     roles.has('parent')?scheduleRows037('parent_links',{team_id,parent_user_id:'eq.'+owner,select:'athlete_id',order:'athlete_id'},viewCurrent):[],
     scheduleRows037('team_locations',{team_id,select:'id,name,is_active,practice_days',order:'name,id'},viewCurrent),
     scheduleRows037('athlete_locations',{team_id,select:'athlete_id,location_id',order:'athlete_id,location_id'},viewCurrent)
    ]);
    if(!viewCurrent())return;""")
replace("""    renderSchedule037(view,{team,coach,athletes,locations,affiliations,current:()=>current()&&view.isConnected});
   }catch(e){if(current()&&view.isConnected){view.textContent='予定の表示に必要な情報を取得できませんでした。';const intent=panel.raceIntent202;if(intent?.team===team)cancelRace202(intent);}}""","""    renderSchedule037(view,{team,coach,athletes,locations,affiliations,current:viewCurrent});
   }catch(e){if(viewCurrent()){
    const intent=panel.raceIntent202;if(intent?.team===team)cancelRace202(intent);
    scheduleStartError236(view,'予定の表示に必要な情報を取得できませんでした。',viewCurrent,selectTeam);
   }}""")
replace(""" }catch(e){if(current()){delete $('seasonSchedule037').raceIntent202;root.textContent='所属情報を取得できませんでした。';}}
}""",""" }catch(e){if(current()){
  delete $('seasonSchedule037').raceIntent202;
  scheduleStartError236(root,'所属情報を取得できませんでした。',current,openSchedule037);
 }}
}""")
dst.write_text(s);print(hashlib.sha256(dst.read_bytes()).hexdigest())
