"""Patch exact public beta229 HTML for isolated history-rest edit candidate."""
from pathlib import Path
import hashlib,sys
src,dst=map(Path,sys.argv[1:3])
b=src.read_bytes()
assert hashlib.sha256(b).hexdigest()=='ce7d213eb6ad679c84b0aaf7ac503234b336bc5e77aa1bfdb3f66938d29b1915'
s=b.decode()
needle="""            const original=new Map([...fields.querySelectorAll('input')].map(input=>[input.dataset.metricId,input.value]));"""
addition="""            const restHint230=scheduleElement037('p','休養日は練習内容を空欄のまま保存できます。練習種別は休養、練習時間は0分となります。');
            restHint230.className='small';detail.before(restHint230);
            const syncRest230=()=>{const rest=sessionFields.data().p_session_kind==='rest';detail.required=!rest;detail.placeholder=rest?'休養日のメモ（任意）':'練習内容';restHint230.hidden=!rest;};
            form.addEventListener('change',syncRest230);syncRest230();feedback.tabIndex=-1;
"""
assert s.count(needle)==1
s=s.replace(needle,addition+needle)
old="""              ev.preventDefault();if(!current()||deleting||metricsLoading182||save.disabled||!detail.value.trim())return;
              save.disabled=true;cancel.disabled=true;"""
new="""              ev.preventDefault();if(!current()||deleting||metricsLoading182||save.disabled)return;
              const session230=sessionFields.data(),rest230=session230.p_session_kind==='rest';
              if(!rest230&&!detail.value.trim())return;
              if(rest230&&((category98.select.value&&category98.select.value!=='休養')||session230.p_duration!==0||(distance.value()??0)!==0||scores.values().intensity!=null)){
                feedback.textContent='休養日は練習種別を休養または指定なしにし、練習時間・距離は0または空欄、練習強度は未入力にしてください。入力内容は消していません。';feedback.focus();return;
              }
              if(rest230&&Number(row.duration_minutes??0)!==0&&sessionFields.nodes[1].querySelector('input').disabled){
                feedback.textContent='元の練習時間を編集できません。追加項目を再取得し、時間を0または空欄にしてから変更してください。';feedback.focus();return;
              }
              const body230=venue.detail(detail.value.trim()||(rest230?'休養日':''));
              const encoded230=rest230&&!category98.select.value?'【練習種別：休養】\\n'+body230:category98.encode(body230);
              save.disabled=true;cancel.disabled=true;"""
# If duration metadata is unavailable, existing nonzero duration cannot be silently erased.
assert s.count(old)==1
s=s.replace(old,new)
old="p_edit:true,...sessionFields.data(),p_team_id:team,p_athlete_id:athlete.id,p_request_id:row.id,p_environment:environment.values(),p_location_id:venue.value(),p_log_date:date.value,p_detail:feeling.combine(category98.encode(venue.detail(detail.value.trim())))"
new="p_edit:true,...session230,p_team_id:team,p_athlete_id:athlete.id,p_request_id:row.id,p_environment:environment.values(),p_location_id:venue.value(),p_log_date:date.value,p_detail:feeling.combine(encoded230)"
assert s.count(old)==1
s=s.replace(old,new)
if '--release230' in sys.argv[3:]:
    assert s.count('β版 0.52（更新229）')==1
    s=s.replace('β版 0.52（更新229）','β版 0.52（更新230）')
dst.write_text(s)
print(hashlib.sha256(dst.read_bytes()).hexdigest())
