"""Preserve uncertain athlete-goal requests until a scoped readback."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
if hashlib.sha256(p.read_bytes()).hexdigest()!='d955c81127b0cfb4bcda71c5858175542dcad7cfd1ef2e4ebae6db957694e402':
 raise ValueError('Unexpected base; review current source before integration')
x=p.read_text()
def replace(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',a[:100]))
 x=x.replace(a,b)
replace('competitionPending66.clear();competitionDraft302.clear();clearCompetition56();','competitionPending66.clear();competitionDraft302.clear();goalPendingUx332.clear();clearCompetition56();')
replace('const developmentLoads282=new WeakMap();','''const developmentLoads282=new WeakMap();
// Session-only pending goal submissions, separated by authenticated user/team/athlete.
const goalPendingUx332=new Map();''')
replace(" const own=athlete.status==='active'&&athlete.user_id===uid;\n const query=(table,select,order,extra={})=>scheduleRows037(table,{team_id,athlete_id,select,order,...extra},current);",
""" const own=athlete.status==='active'&&athlete.user_id===uid;
 const goalKeyUx332=JSON.stringify([uid,team,athlete.id]);
 const goalReadUx332=goalPendingUx332.get(goalKeyUx332);
 const goalVerifyUx332=goalReadUx332?.state==='unknown';
 const query=(table,select,order,extra={})=>scheduleRows037(table,{team_id,athlete_id,select,order,...extra},current);""")
replace("""  if(own)developmentTargetForm146(goalBox,[...eventFields,['deadline','達成期限','date',true]],async raw=>{
   await developmentWrite038('athlete_goals',{...identity,...developmentClean038(raw,['target'])});if(current())reload();
  },'目標を登録');""","""  if(own){
   const pendingPanel=scheduleElement037('div');pendingPanel.dataset.goalPendingUx332='';pendingPanel.hidden=true;
   const valid=()=>current()&&own&&athlete.user_id===uid;
   const form=developmentTargetForm146(goalBox,[...eventFields,['deadline','達成期限','date',true]],async (raw,status)=>{
    if(!valid()||goalPendingUx332.has(goalKeyUx332))return;
    // Missing/duplicate goal IDs cannot establish a readback baseline.
    const ids=new Set(goals.map(g=>g.id));
    if(ids.size!==goals.length||goals.some(g=>typeof g.id!=='string'||!g.id.trim())){
     status.textContent='目標一覧を更新してから登録してください。';return;
    }
    const payload={...identity,...developmentClean038(raw,['target'])};
    const attempt={payload,ids,state:'busy'};
    goalPendingUx332.set(goalKeyUx332,attempt);paint(false);
    try{
     await developmentWrite038('athlete_goals',payload);
     if(goalPendingUx332.get(goalKeyUx332)!==attempt)return;
     goalPendingUx332.delete(goalKeyUx332);if(valid())reload();
    }catch(error){
     if(goalPendingUx332.get(goalKeyUx332)!==attempt)return;
     if(error?.isAccessError||error?.isKnownAuthError||
        ['23505','23503','23514','22P02','40001'].includes(error?.code)){
      goalPendingUx332.delete(goalKeyUx332);
      if(valid()){paint(false);throw error;}return;
     }
     attempt.state='unknown';if(valid())paint(false);
    }
   },'目標を登録');
   goalBox.append(pendingPanel);
   function paint(verified){
    if(!valid())return;
    pendingPanel.replaceChildren();const attempt=goalPendingUx332.get(goalKeyUx332);
    form.hidden=!!attempt;pendingPanel.hidden=!attempt;
    if(!attempt)return;
    const {payload}=attempt;
    pendingPanel.append(scheduleElement037('strong',payload.event+' ／ '+developmentMark038(payload.target,payload.unit)),
     scheduleElement037('p','期限：'+payload.deadline));
    const status=scheduleElement037('p');status.setAttribute('role','status');pendingPanel.append(status);
    if(attempt.state==='busy')status.textContent='目標の登録処理中です。続けて送信しないでください。';
    else status.textContent='登録結果が確認できません。再送せず、登録内容を確認してください。';
    const check=scheduleButton037('登録内容を確認',()=>{if(valid())reload();});check.style.minHeight='44px';pendingPanel.append(check);
    if(!verified||attempt.state!=='unknown')return;
    const allIds=new Set(goals.map(g=>g.id));
    if(allIds.size!==goals.length||goals.some(g=>typeof g.id!=='string'||!g.id.trim())){
     status.textContent='目標一覧に不整合があります。再取得して確認してください。';return;
    }
    const matches=goals.filter(g=>!attempt.ids.has(g.id)&&g.team_id===team&&g.athlete_id===athlete.id&&g.event===payload.event&&g.unit===payload.unit&&Number(g.target)===payload.target&&g.deadline===payload.deadline);
    if(matches.length===1){
     goalPendingUx332.delete(goalKeyUx332);
     form.hidden=false;pendingPanel.hidden=false;pendingPanel.replaceChildren();
     const done=scheduleElement037('p','同じ内容の新しい目標が確認できました。');done.setAttribute('role','status');pendingPanel.append(done);return;
    }
    status.textContent=matches.length?'同じ内容の新しい目標が複数あります。再登録せずコーチに確認してください。':'同じ内容の新しい目標は確認できませんでした。通信状況によっては反映が遅れることがあります。';
    if(!matches.length){
     const restore=scheduleButton037('入力に戻る（再登録は手動）',()=>{
      if(!valid()||goalPendingUx332.get(goalKeyUx332)!==attempt||!confirm('登録状況を確認しましたか？ 入力に戻っても自動送信されません。'))return;
      goalPendingUx332.delete(goalKeyUx332);
      for(const name of ['event','unit','target','deadline'])form.elements[name].value=String(payload[name]);
      form.elements.unit.dispatchEvent(new Event('change'));paint(false);
     });restore.style.minHeight='44px';pendingPanel.append(restore);
    }
   }
   paint(goalVerifyUx332&&goalPendingUx332.get(goalKeyUx332)===goalReadUx332);
  }""")
p.write_text(x)
print(hashlib.sha256(p.read_bytes()).hexdigest())
