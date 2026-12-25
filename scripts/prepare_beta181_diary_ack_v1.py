"""Beta180 -> 181: recover a new diary write without a second request ID."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='bb91b7c276c8849661e5065dff3253fa5312d57f31feb0cfb622f814135d53ce'
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:120],s.count(a))
 s=s.replace(a,b)
rep('（更新180）','（更新181）')
a=s.index('async function saveDiaryOnce42(payload){')
b=s.index('function diaryScores64',a)
s=s[:a]+"""function syncDiaryPending181(){for(const section of document.querySelectorAll('.family-diary-v1'))section.diaryWriteSync181?.();}
async function saveDiaryOnce42(intent){
 const result=await request('/rest/v1/rpc/save_training_session_039',{method:'POST',body:JSON.stringify({...intent.payload,p_request_id:intent.id})});
 if(result!==intent.id)throw new Error('保存した日誌のIDが一致しません。');
 return result;
}
async function diaryReceipt181(intent){
 const {p_team_id:team,p_athlete_id:athlete,p_log_date:day}=intent.payload;
 const rows=await request('/rest/v1/training_logs?'+new URLSearchParams({id:'eq.'+intent.id,team_id:'eq.'+team,athlete_id:'eq.'+athlete,select:'id,team_id,athlete_id,log_date',limit:'2'}));
 if(!Array.isArray(rows))throw new Error('保存状況を確認できません。');
 if(rows.length===0)return false;
 if(rows.length!==1||rows[0].id!==intent.id||rows[0].team_id!==team||rows[0].athlete_id!==athlete||rows[0].log_date!==day)throw new Error('保存状況を確認できません。');
 return true;
}
"""+s[b:]
rep("  let loaded=false,loading=false;\n  section.addEventListener('toggle',async()=>{","""  let loaded=false,loading=false;
  const diaryKey181=JSON.stringify([uid,team,athlete.id]);
  const receipt181=document.createElement('button'),retryWrite181=document.createElement('button');
  receipt181.type=retryWrite181.type='button';receipt181.className=retryWrite181.className='soft';
  receipt181.textContent='保存状況を確認';retryWrite181.textContent='同じ内容で再試行';
  receipt181.hidden=retryWrite181.hidden=true;
  form.append(receipt181,retryWrite181);
  const pending181=()=>diaryRetryIds42.get(diaryKey181);
  function syncWrite181(){
    if(!current())return;
    const intent=pending181();
    save.disabled=!loaded||!!intent;
    receipt181.hidden=!intent;receipt181.disabled=!!intent?.busy;
    retryWrite181.hidden=!intent||!intent.retryAllowed;retryWrite181.disabled=!!intent?.busy;
  }
  function payload181(){
    const metrics={};
    for(const input of fields.querySelectorAll('input')){
      if(input.value==='')continue;
      if(!input.validity.valid||!Number.isFinite(Number(input.value)))return null;
      metrics[input.dataset.metricId]=Number(input.value);
    }
    return {p_edit:false,...sessionFields.data(),p_team_id:team,p_athlete_id:athlete.id,p_log_date:date.value,p_detail:feeling.combine(category98.encode(venue.detail(detail.value.trim()))),p_metrics:metrics,p_environment:environment.values(),p_location_id:venue.value(),p_scores:{...scores.values(),distance_km:distance.value()}};
  }
  async function completeDiary181(intent){
    if(!current()||pending181()!==intent)return;
    diaryRetryIds42.delete(diaryKey181);
    refreshLogs92();
    if(JSON.stringify(payload181())===intent.fingerprint){
      dirty=false;writeHeading.textContent='練習日誌を書く';scores.clear();distance.clear();environment.clear();sessionFields.clear();category98.select.value='';detail.value='';feeling.input.value='';for(const input of fields.querySelectorAll('input'))input.value='';
      feedback.textContent='保存しました。同じ日の次の練習は、時間帯を選んで続けて入力できます。';
    }else{
      feedback.textContent='先ほどの日誌は保存済みです。現在の入力は残しています。履歴を確認してから次の日誌を保存してください。';
    }
    ensureOwnTrend();await Promise.all([load(),loadTotals(),loadGraph()]);
  }
  async function checkDiary181(intent){
    intent.retryAllowed=false;
    try{
      const found=await diaryReceipt181(intent);
      if(!current()||pending181()!==intent)return;
      if(found){await completeDiary181(intent);return;}
      intent.retryAllowed=true;
      feedback.textContent='前回の日誌の保存をまだ確認できません。同じ内容で再試行するか、保存状況を確認してください。新しい内容の送信は確認後にできます。';
    }catch(e){
      if(current()&&pending181()===intent)feedback.textContent='前回の日誌の保存状況を確認できませんでした。通信・所属をご確認のうえ、保存状況を確認してください。';
    }
  }
  async function runDiary181(intent,write){
    if(!current()||pending181()!==intent||intent.busy)return;
    intent.busy=true;form.inert=true;syncWrite181();
    try{
      if(write){
        try{await saveDiaryOnce42(intent);}
        catch(e){
          if(!current()||pending181()!==intent)return;
          // On the first attempt, explicit Postgres validation/permission errors
          // are transaction rejections, not ambiguous receipts. A subsequent
          // retry cannot establish whether the first request committed.
          if(!intent.ambiguous&&['22023','23514','42501','23503','22P02'].includes(e.code)){
            diaryRetryIds42.delete(diaryKey181);
            feedback.textContent='日誌を保存できませんでした。入力内容や所属をご確認ください。';
            return;
          }
          intent.ambiguous=true;await checkDiary181(intent);return;
        }
        await completeDiary181(intent);
      }else await checkDiary181(intent);
    }finally{
      intent.busy=false;form.inert=false;syncDiaryPending181();
    }
  }
  receipt181.onclick=()=>{const intent=pending181();if(intent)void runDiary181(intent,false);};
  retryWrite181.onclick=()=>{const intent=pending181();if(intent?.retryAllowed)void runDiary181(intent,true);};
  section.diaryWriteSync181=syncWrite181;syncWrite181();
  section.addEventListener('toggle',async()=>{
    syncWrite181();
    if(section.open&&pending181()&&!pending181().busy)feedback.textContent='前回の日誌の保存状況を確認してください。';""")
rep("      loaded=true;save.disabled=false;\n    }catch(e){if(current())feedback.textContent='集計項目を取得できませんでした。'+e.message;}","      loaded=true;syncWrite181();\n    }catch(e){if(current())feedback.textContent='集計項目を取得できませんでした。'+e.message;}")
a=s.index("  form.onsubmit=async ev=>{\n    ev.preventDefault();if(!current()||save.disabled||!loaded||!detail.value.trim())return;",s.index('const diaryKey181='))
b=s.index('  feedback.tabIndex=-1;let dirty=false;',a)
s=s[:a]+"""  form.onsubmit=async ev=>{
    ev.preventDefault();if(!current()||save.disabled||!loaded||pending181()||!detail.value.trim())return;
    const payload=payload181();if(!payload)return;
    const intent={id:crypto.randomUUID(),payload,fingerprint:JSON.stringify(payload),busy:false,ambiguous:false,retryAllowed:false};
    diaryRetryIds42.set(diaryKey181,intent);
    await runDiary181(intent,true);
  };
"""+s[b:]
# Do not overwrite a draft with another calendar day while a write is unresolved,
# even if the current form instance was reconstructed and has no local dirty flag.
rep("    if(dirty){\n      feedback.textContent='未保存の入力があります。保存してから予定を選び直してください。';","    if(dirty||pending181()){\n      feedback.textContent=pending181()?'前回の日誌の保存状況を確認してから予定を選び直してください。':'未保存の入力があります。保存してから予定を選び直してください。';")
p.write_text(s)
