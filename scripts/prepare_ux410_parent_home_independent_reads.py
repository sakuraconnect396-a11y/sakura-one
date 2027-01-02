"""Independent review only: do not block verified joint schedules on closure reads."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='a04b4b2e2b87567f8f9b968cddcd55a0dc433e9df765fd624c427137ad677178':
    raise ValueError('Unexpected UX409 baseline')
s=raw.decode('utf-8')
def patch(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Ambiguous parent home anchor')
    s=s.replace(old,new,1)
patch('''  for(let i=0;i<teams.length;i+=2){
   if(!current())return;
   await Promise.all(teams.slice(i,i+2).map(loadClosuresUx357));
  }''','''  // Separate the two existing verified-read pipelines. A slow closure
  // cannot prevent linked families from seeing confirmed joint sessions.
  // Both preserve their original team/child checks and generation guard.
  await Promise.all([loadClosureHomeUx410(),loadJointHomeUx410()]);
  return;
  async function loadClosureHomeUx410(){
  for(let i=0;i<teams.length;i+=2){
   if(!current())return;
   await Promise.all(teams.slice(i,i+2).map(loadClosuresUx357));
  }''')
patch('''  }else if(!card.querySelector('.break100'))card.hidden=true;
  // Keep access to team holidays independent of the joint roster service.
  const jointRowsUx315=[],jointFailuresUx315=[];''','''  }else if(!card.querySelector('.break100'))card.hidden=true;
  }
  async function loadJointHomeUx410(){
  // Keep access to team holidays independent of the joint roster service.
  const jointRowsUx315=[],jointFailuresUx315=[];''')
patch('''  if(jointFailuresUx315.length){
   const warning=scheduleElement037('p','合同練習を確認できません。予定画面で再取得してください。'+(teams.length>1?' 未取得：'+jointFailuresUx315.map(teamLabel).join(' ／ '):''));
   warning.setAttribute('role','status');warning.style.overflowWrap='anywhere';root.append(warning);
  }

  return;
 }''','''  if(jointFailuresUx315.length){
   const warning=scheduleElement037('p','合同練習を確認できません。予定画面で再取得してください。'+(teams.length>1?' 未取得：'+jointFailuresUx315.map(teamLabel).join(' ／ '):''));
   warning.setAttribute('role','status');warning.style.overflowWrap='anywhere';root.append(warning);
  }
  }
 }''')
p.write_bytes(s.encode('utf-8'))
print(sha256(p.read_bytes()).hexdigest())
