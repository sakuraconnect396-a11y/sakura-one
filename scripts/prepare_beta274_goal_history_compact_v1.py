"""Exact Beta273: keep active goals visible; collapse complete/expired goal cards."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='09cea1813f1ae0adc5d54f3ed6f21bf0ec7af08e9f6e95df640e8a906a04b4e7'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep("  for(const goal of goalRows)appendGoalCard146(goalBox,goal,records,today);", """  // Keep the same sorted goal cards and exact state calculation; only group the display.
  for(const goal of goalRows.filter(active))appendGoalCard146(goalBox,goal,records,today);
  const pastGoals=goalRows.filter(goal=>!active(goal));
  if(pastGoals.length){
   if(!activeGoals.size)goalBox.append(scheduleElement037('p','現在挑戦中の目標はありません。'));
   const past=scheduleElement037('details');past.dataset.goalHistory274='';
   past.append(scheduleElement037('summary','過去・達成済みの目標（'+pastGoals.length+'件）'));
   for(const goal of pastGoals)appendGoalCard146(past,goal,records,today);
   goalBox.append(past);
  }""")
rep('</style><style id="diaryEnvironment273">','''</style><style id="goalHistory274">
#cloud20 [data-goal-history274]{border:1px solid #e7cbd9;border-radius:12px;background:#fcecf3;margin:.6rem 0;padding:0 .55rem;min-width:0}
#cloud20 [data-goal-history274]>summary{min-height:44px;padding:.45rem 0;align-content:center;color:#851b4b;cursor:pointer;overflow-wrap:anywhere}
#cloud20 [data-goal-history274][open]{padding-bottom:.45rem}
</style><style id="diaryEnvironment273">''')
rep('更新273','更新274')
p.write_text(x)
