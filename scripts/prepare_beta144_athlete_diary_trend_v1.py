"""Beta143 -> beta144: use standard self diary trend in existing stats section."""
from pathlib import Path
import hashlib,sys,shutil
root=Path(__file__).resolve().parents[1];dist=Path(sys.argv[1])/'dist'
for f,d in {'index.html':'d7d5cc421c0164967e04858b10b992e8815c848c0fc41e07a3905d83dcbc3abb','sw.js':'47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579','coach-diary-trend-v143.mjs':'8be72c30d5f14ffdf18127288962a102ec3b1b1f31409a8e29e4bccae4bf76aa'}.items():
 assert hashlib.sha256((dist/f).read_bytes()).hexdigest()==d,f
p=dist/'index.html';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
replace("void import('./coach-diary-trend-v143.mjs').then(({mountCoachDiaryTrend143})=>{\n    if(current())view.trend=mountCoachDiaryTrend143(trend,{request,team,athlete:athlete.id,user:uid,today:trainingToday039(),current});","void import('./diary-trend-v144.mjs').then(({mountDiaryTrend144})=>{\n    if(current())view.trend=mountDiaryTrend144(trend,{request,team,athlete:athlete.id,user:uid,today:trainingToday039(),current,role:'coach'});")
replace("statsPanel.append(statsSummary,periodLabel,totals,metricLabel,graph);",'''statsPanel.append(statsSummary,periodLabel,totals,metricLabel,graph);
  const ownTrendRoot=document.createElement('section'),ownUser=uid,ownRevision=authRevision,ownMembership=membershipGeneration22;
  const ownTrendEligible=role==='athlete'&&athlete.user_id===uid&&athlete.status==='active';
  let ownTrend=null,ownTrendTurn=0,ownTrendOpening=false;
  const ownTrendCurrent=()=>ownTrendEligible&&uid===ownUser&&authRevision===ownRevision&&membershipGeneration22===ownMembership&&historyCurrent()&&statsPanel.open&&$('manage45').dataset.cloudTab==='records';
  function pauseOwnTrend(){
    ownTrendTurn++;ownTrendOpening=false;
    ownTrend?.dispose();ownTrend=null;ownTrendRoot.replaceChildren();
  }
  function ensureOwnTrend(){
    if(!ownTrendCurrent())return;
    if(ownTrend){ownTrend.reload();return;}
    if(ownTrendOpening)return;ownTrendOpening=true;const turn=++ownTrendTurn;
    ownTrendRoot.textContent='集計の準備中…';
    void import('./diary-trend-v144.mjs').then(({mountDiaryTrend144})=>{
      if(turn===ownTrendTurn&&ownTrendCurrent())ownTrend=mountDiaryTrend144(ownTrendRoot,{request,team,athlete:athlete.id,user:ownUser,today:trainingToday039(),current:ownTrendCurrent,role:'athlete'});
    }).catch(()=>{if(turn===ownTrendTurn&&ownTrendCurrent())ownTrendRoot.textContent='集計を読み込めません。集計パネルを開き直してください。';}).finally(()=>{if(turn===ownTrendTurn)ownTrendOpening=false;});
  }
  if(ownTrendEligible){
    const custom=document.createElement('details'),customSummary=document.createElement('summary');customSummary.textContent='チーム独自の集計・グラフ';
    custom.append(customSummary,periodLabel,totals,metricLabel,graph);statsPanel.append(ownTrendRoot,custom);
    statsPanel.addEventListener('toggle',()=>{if(statsPanel.open)ensureOwnTrend();else pauseOwnTrend();});
  }''')
replace("const pause=()=>{viewGeneration++;historyGeneration++;historyBusy=false;history.inert=false;if(!editOpen())resetHistory();syncHistoryActions();};","const pause=()=>{pauseOwnTrend();viewGeneration++;historyGeneration++;historyBusy=false;history.inert=false;if(!editOpen())resetHistory();syncHistoryActions();};")
replace("section.addEventListener('toggle',()=>{if(section.open)load();});","section.addEventListener('toggle',()=>{if(section.open){load();ensureOwnTrend();}});")
# Refresh only while visible after existing successful edits, saves or deletes; no extra writes.
assert s.count("await Promise.all([load(),loadTotals(),loadGraph()]);")==2
s=s.replace("await Promise.all([load(),loadTotals(),loadGraph()]);","ensureOwnTrend();await Promise.all([load(),loadTotals(),loadGraph()]);")
replace("syncHistoryActions();return Promise.all([load(),loadTotals(),loadGraph()]);","syncHistoryActions();ensureOwnTrend();return Promise.all([load(),loadTotals(),loadGraph()]);")
replace("section.writer89={team,id:athlete.id,open,reload:()=>Promise.all([load(),loadTotals(),loadGraph()])};","section.writer89={team,id:athlete.id,open,reload:()=>{ensureOwnTrend();return Promise.all([load(),loadTotals(),loadGraph()]);}};")
replace("更新143","更新144")
p.write_text(s)
shutil.copyfile(root/'diary-trend-v144.mjs',dist/'diary-trend-v144.mjs')
