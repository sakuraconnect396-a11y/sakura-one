"""β218 -> β219: rest day explicit choice, optional free text and validation."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='293acda02c204e6a91b9fc155b91a9ec13a7416025a167da0835be5e57308d39'
s=p.read_text().replace('（更新218）','（更新219）')
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
rep("  const diaryLinks=document.createElement('div'),pastLink=", """  const restHint219=scheduleElement037('p','休養日は練習内容を空欄のまま保存できます。練習種別は休養、練習時間は0分となります。');
  restHint219.className='small';restHint219.hidden=true;detail.before(restHint219);
  function syncRest219(){
    const rest=sessionFields.data().p_session_kind==='rest';
    detail.required=!rest;restHint219.hidden=!rest;detail.placeholder=rest?'休養日のメモ（任意）':'練習内容';
  }
  const diaryLinks=document.createElement('div'),pastLink=""")
rep("    syncDiscard218();\n  }\n  function payload181(){", """    syncRest219();syncDiscard218();
  }
  function payload181(){""")
rep("    return {p_edit:false,...sessionFields.data(),p_team_id:team,p_athlete_id:athlete.id,p_log_date:date.value,p_detail:feeling.combine(category98.encode(venue.detail(detail.value.trim()))),p_metrics:metrics,p_environment:environment.values(),p_location_id:venue.value(),p_scores:{...scores.values(),distance_km:distance.value()}};", """    const session=sessionFields.data(),rest=session.p_session_kind==='rest';
    // The existing RPC requires nonblank detail. An explicitly selected
    // rest day is a real recorded event, not an inferred workout.
    const body=venue.detail(detail.value.trim()||(rest?'休養日':''));
    const encoded=rest&&!category98.select.value?'【練習種別：休養】\\n'+body:category98.encode(body);
    return {p_edit:false,...session,p_team_id:team,p_athlete_id:athlete.id,p_log_date:date.value,p_detail:feeling.combine(encoded),p_metrics:metrics,p_environment:environment.values(),p_location_id:venue.value(),p_scores:{...scores.values(),distance_km:distance.value()}};""")
rep("    ev.preventDefault();if(!current()||save.disabled||!loaded||pending181()||!detail.value.trim())return;\n    const payload=payload181();if(!payload)return;", """    ev.preventDefault();if(!current()||save.disabled||!loaded||pending181())return;
    const session=sessionFields.data(),rest=session.p_session_kind==='rest';
    if(!rest&&!detail.value.trim())return;
    if(rest&&((category98.select.value&&category98.select.value!=='休養')||session.p_duration!==0||(distance.value()??0)!==0||scores.values().intensity!=null)){
      feedback.textContent='休養日は練習種別を休養または指定なしにし、練習時間・距離は0または空欄、練習強度は未入力にしてください。入力内容は消していません。';feedback.focus();return;
    }
    let payload;
    try{payload=payload181();}catch(e){feedback.textContent=e.message;return;}
    if(!payload)return;""")
rep("  function markDiary218(){dirty=true;closeDiscard218();syncDiscard218();}", "  function markDiary218(){dirty=true;closeDiscard218();syncRest219();syncDiscard218();}")
p.write_text(s)
