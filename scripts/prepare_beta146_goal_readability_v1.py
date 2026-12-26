"""Patch the exact beta145 app, presentation and input only."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='5967e0360cef160fe148380f8b4581c1e8d9471a83876c68aef294a2c0dce9f0'
s=raw.decode()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:100],s.count(a))
 s=s.replace(a,b)
replace('更新145）','更新146）')
replace('function developmentField038(spec){', '''// beta146: goal targets use the same stored numeric units, with readable input and deadline state.
function developmentTarget146(value,unit){
 const text=String(value??'').normalize('NFKC').trim();
 if(!Object.hasOwn(developmentUnits038,unit)||!text)return null;
 let parts=text.split(':');
 if(unit==='seconds'){
  const jp=text.match(/^(?:(\\d+)時間)?(?:(\\d+)分)?(\\d+(?:\\.\\d{1,3})?)秒$/);
  if(jp){if(jp[1]!=null&&jp[2]==null)return null;parts=jp[1]!=null?[jp[1],jp[2],jp[3]]:jp[2]!=null?[jp[2],jp[3]]:[jp[3]];}
  if(parts.length>3||parts.some((v,i)=>!(i===parts.length-1?/^\\d+(\\.\\d{1,3})?$/:/^\\d+$/).test(v)||i>0&&Number(v)>=60))return null;
 }else if(parts.length!==1||!/^\\d+(\\.\\d{1,3})?$/.test(text))return null;
 const n=parts.reduce((sum,v)=>sum*60+Number(v),0);
 return Number.isFinite(n)&&n>=.001&&n<=999999999?n:null;
}
function developmentGoalState146(records,goal,today){
 const pb=developmentProgress038(records,goal,null,today),deadline=developmentProgress038(records,goal,null,goal.deadline<today?goal.deadline:today);
 const achieved=deadline.best!==null&&deadline.gap===0;
 const expired=goal.deadline<today;
 return {pb,deadline,achieved,expired,state:achieved?'期限内達成':expired?(pb.best===null?'期限終了・記録なし':pb.gap===0?'期限後達成':'期限終了・未達成'):pb.best===null?'記録待ち':'挑戦中'};
}
function appendGoalCard146(root,goal,records,today){
 const {pb,deadline,state,achieved,expired}=developmentGoalState146(records,goal,today);
 const row=scheduleElement037('article');row.className='goal-card146';row.dataset.goalState=state;
 const head=scheduleElement037('div');head.className='goal-head146';
 head.append(scheduleElement037('strong',goal.event+' ／ '+developmentMark038(goal.target,goal.unit)),scheduleElement037('span',state));
 row.append(head,scheduleElement037('p','期限：'+goal.deadline));
 if(pb.best===null){row.append(scheduleElement037('p','比較できる公認・承認済み記録はありません。'));}
 else{
  row.append(scheduleElement037('p','自己ベスト：'+developmentMark038(pb.best,goal.unit)));
  row.append(scheduleElement037('p',pb.gap===0?'目標記録を達成':'目標まであと '+developmentMark038(pb.gap,goal.unit)));
  const bar=document.createElement('progress');bar.max=100;bar.value=pb.ratio;bar.setAttribute('aria-label','現在の達成率 '+Math.floor(pb.ratio)+'%');
  row.append(bar,scheduleElement037('small','現在の達成率 '+Math.floor(pb.ratio)+'%'));
  if(expired&&!achieved)row.append(scheduleElement037('p',deadline.best===null?'期限内の対象記録なし':'期限内のベスト：'+developmentMark038(deadline.best,goal.unit)));
 }
 root.append(row);
}
function developmentTargetForm146(root,specs,action,label){
 const form=developmentForm038(root,specs,async(raw,status,form)=>{
  const target=developmentTarget146(raw.target,raw.unit);
  if(target===null){status.textContent='記録の形式・数値を確認してください。下の入力例を参考にしてください。';form.elements.target.focus();return;}
  await action({...raw,target:String(target)},status,form);
 },label);
 const target=form.elements.target,unit=form.elements.unit;
 const hint=scheduleElement037('small');hint.id='target-hint146-'+label;
 target.setAttribute('aria-describedby',hint.id);target.parentElement.append(hint);
 const update=()=>{
  const time=unit.value==='seconds';
  target.inputMode=time?'text':'decimal';target.placeholder=time?'例：4:30.00':unit.value==='meters'?'例：6.50':'例：5500';
  hint.textContent=time?'秒（270）、分:秒（4:30.00）、4分30秒、時:分:秒（2:30:00）で入力できます。':unit.value==='meters'?'メートルの数値を入力してください。':'点数の数値を入力してください。';
 };
 unit.addEventListener('change',update);update();return form;
}
function developmentField038(spec){''')
start=s.index("  for(const goal of [...goals].reverse()){",s.index("goalBox.append(scheduleElement037('h3','目標記録・達成率'))"))
end=s.index("  if(!goals.length)",start)
s=s[:start]+'''  const today=trainingToday039();
  const states=goals.map(g=>developmentGoalState146(records,g,today));
  const activeGoals=new Set(goals.filter((g,i)=>!states[i].achieved&&!states[i].expired));
  const active=g=>activeGoals.has(g);
  const goalRows=[...goals].sort((a,b)=>Number(active(b))-Number(active(a))||(active(a)?a.deadline.localeCompare(b.deadline):b.deadline.localeCompare(a.deadline)));
  if(goalRows.length)goalBox.append(scheduleElement037('p','挑戦中・記録待ち '+states.filter(x=>!x.expired&&!x.achieved).length+'件 ／ 期限内達成 '+states.filter(x=>x.achieved).length+'件 ／ その他 '+states.filter(x=>x.expired&&!x.achieved).length+'件'));
  for(const goal of goalRows)appendGoalCard146(goalBox,goal,records,today);
'''+s[end:]
replace("['target','目標・標準の数値','number',true,.001,999999999]","['target','目標・標準の記録','text',true,0,32]")
replace("if(own)developmentForm038(goalBox,","if(own)developmentTargetForm146(goalBox,")
replace("if(coach)developmentForm038(standardBox,","if(coach)developmentTargetForm146(standardBox,")
replace('</style>','''.goal-card146{border:1px solid #e6c7d5;border-radius:12px;padding:12px;margin:10px 0;background:white;min-width:0;overflow-wrap:anywhere}
.goal-card146 p{margin:6px 0}.goal-card146 progress{width:100%;accent-color:#a00050}.goal-head146{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.goal-head146 span{font-size:.8rem;border-radius:7px;color:#80234d;background:#fcecf3;padding:4px 8px;font-weight:700}
.goal-card146[data-goal-state="期限内達成"] .goal-head146 span{background:#e4f3ea;color:#146443}
.goal-card146[data-goal-state="期限終了・未達成"] .goal-head146 span,.goal-card146[data-goal-state="期限後達成"] .goal-head146 span{background:#eee;color:#444}
</style>''') if s.count('</style>')==1 else None
# append to first style of document if multi styles
if '.goal-card146{border:' not in s:
 s=s.replace('</style>','.goal-card146{border:1px solid #e6c7d5;border-radius:12px;padding:12px;margin:10px 0;background:white;min-width:0;overflow-wrap:anywhere}.goal-card146 p{margin:6px 0}.goal-card146 progress{width:100%;accent-color:#a00050}.goal-head146{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.goal-head146 span{font-size:.8rem;border-radius:7px;color:#80234d;background:#fcecf3;padding:4px 8px;font-weight:700}.goal-card146[data-goal-state="期限内達成"] .goal-head146 span{background:#e4f3ea;color:#146443}.goal-card146[data-goal-state="期限終了・未達成"] .goal-head146 span,.goal-card146[data-goal-state="期限後達成"] .goal-head146 span{background:#eee;color:#444}</style>',1)
p.write_text(s)
print(hashlib.sha256(p.read_bytes()).hexdigest())
