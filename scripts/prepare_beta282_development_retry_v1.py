"""Exact beta281: recover development and health display locally after read failure."""
import sys,hashlib
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='e25f1b7e33ace8fa58629d00bc7f5b953b585429585c2967944c80e59beb41dd'
x=p.read_text()
def rep(a,b):
 global x
 assert x.count(a)==1,(a[:100],x.count(a))
 x=x.replace(a,b)
rep("""async function loadDevelopmentAthlete038(root,team,athlete,coach,current,summary,healthView,parentGrowth267=false){
 root.textContent='育成記録を取得中…';healthView.textContent='健康情報を取得中…';""","""const developmentLoads282=new WeakMap();
async function loadDevelopmentAthlete038(root,team,athlete,coach,scopeCurrent,summary,healthView,parentGrowth267=false){
 if(!scopeCurrent()||!root.isConnected||!healthView.isConnected)return;
 const generation={};developmentLoads282.set(root,generation);
 const current=()=>scopeCurrent()&&root.isConnected&&healthView.isConnected&&developmentLoads282.get(root)===generation;
 const reload=()=>{if(current())return loadDevelopmentAthlete038(root,team,athlete,coach,scopeCurrent,summary,healthView,parentGrowth267);};
 root.textContent='育成記録を取得中…';healthView.textContent='健康情報を取得中…';
 if(summary)summary.textContent='記録を確認中…';""")
rep("const query=(table,select,order,extra={})=>scheduleRows037(table,{team_id,athlete_id,select,order,...extra});","const query=(table,select,order,extra={})=>scheduleRows037(table,{team_id,athlete_id,select,order,...extra},current);")
rep("query('athlete_goals','*','created_at,id'),scheduleRows037('meet_standards',{team_id,select:'*',order:'fiscal_year.desc,meet,id'}),","query('athlete_goals','*','created_at,id'),scheduleRows037('meet_standards',{team_id,select:'*',order:'fiscal_year.desc,meet,id'},current),")
rep("  const reload=()=>loadDevelopmentAthlete038(root,team,athlete,coach,current,summary,healthView,parentGrowth267);\n","")
rep("}catch(e){if(current()){root.textContent='育成記録を取得できませんでした。';healthView.textContent='健康情報を取得できませんでした。';}}","""}catch(e){if(current()){
  const failure=(place,message,label)=>{
   const status=scheduleElement037('p',message);status.setAttribute('role','status');
   const retry=scheduleButton037(label,reload);retry.className='soft';retry.style.minHeight='44px';
   place.replaceChildren(status,retry);
  };
  failure(root,'育成記録を取得できませんでした。','育成記録を再取得');
  failure(healthView,'健康情報を取得できませんでした。','健康情報を再取得');
  if(summary)summary.textContent='記録を確認できませんでした。育成記録を再取得してください。';
 }}""")
rep('更新281','更新282')
p.write_text(x)
