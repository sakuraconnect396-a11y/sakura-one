"""Exact beta293: independently recover family diary custom totals and graph reads."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='ba72d17456e04590db314ecb75f3d09fb3f97d9cbe05114770cb34a65e1311f0'
x=p.read_text();start=x.index('function appendMemberDiary40(');end=x.index('function clearDiary39(',start)
part=x[start:end]
def rep(a,b):
 global part
 assert part.count(a)==1,(a[:100],part.count(a))
 part=part.replace(a,b)
rep("""  let totalGeneration=0;
  async function loadTotals(){
    const generation=++totalGeneration;""","""  const statsFailure294=(target,message,label,retry,active)=>{
    if(!active())return;
    const status=scheduleElement037('p',message);status.setAttribute('role','status');
    const button=scheduleButton037(label,()=>{if(active())retry();});button.className='soft';button.style.minHeight='44px';
    target.replaceChildren(status,button);
  };
  let totalGeneration=0;
  async function loadTotals(){
    if(!historyCurrent())return;
    const generation=++totalGeneration,view=viewGeneration;
    const alive=()=>historyCurrent()&&view===viewGeneration&&generation===totalGeneration;""")
rep("if(!current()||generation!==totalGeneration)return;","if(!alive())return;")
rep("}catch(e){if(current()&&generation===totalGeneration)totals.textContent='集計できませんでした。'+e.message;}","}catch(e){statsFailure294(totals,'集計できませんでした。','集計を再取得',loadTotals,alive);}")
rep("""  let graphGeneration=0;
  async function loadGraph(){
    const generation=++graphGeneration;
    graph.replaceChildren();
    if(!graphMetric.value)return;""","""  let graphGeneration=0,metricGeneration294=0;
  async function loadGraph(){
    if(!historyCurrent()||graphMetric.disabled)return;
    const generation=++graphGeneration,view=viewGeneration;
    const alive=()=>historyCurrent()&&view===viewGeneration&&generation===graphGeneration;
    graph.replaceChildren();
    if(!graphMetric.value)return;
    graph.textContent='グラフを取得中…';""")
rep("if(!current()||generation!==graphGeneration)return;","if(!alive())return;\n      graph.replaceChildren();")
rep("}catch(e){if(current()&&generation===graphGeneration)graph.textContent='グラフ取得失敗：'+e.message;}","}catch(e){statsFailure294(graph,'グラフを取得できませんでした。','グラフを再取得',loadGraph,alive);}")
rep("""  section.addEventListener('toggle',async()=>{
    const view=viewGeneration;
    if(!section.open||!current())return;
    try{
      const rows=await request('/rest/v1/training_metric_definitions?'+new URLSearchParams({team_id:'eq.'+team,select:'id,label,unit',order:'sort_order.asc,label.asc'}));
      if(view!==viewGeneration||!current())return;
      const previous=graphMetric.value;graphMetric.replaceChildren();
      for(const m of rows)graphMetric.add(new Option(m.label+'（'+m.unit+'）',m.id));
      if(rows.some(m=>m.id===previous))graphMetric.value=previous;
      await loadGraph();
    }catch(e){if(view===viewGeneration&&current())graph.textContent='集計項目取得失敗：'+e.message;}
  });""","""  async function loadMetricChoices294(){
    if(!historyCurrent())return;
    const view=viewGeneration,generation=++metricGeneration294;
    const alive=()=>historyCurrent()&&view===viewGeneration&&generation===metricGeneration294;
    graphGeneration++;graphMetric.disabled=true;graph.textContent='集計項目を取得中…';
    try{
      const rows=await request('/rest/v1/training_metric_definitions?'+new URLSearchParams({team_id:'eq.'+team,select:'id,label,unit',order:'sort_order.asc,label.asc'}));
      if(!alive())return;
      const previous=graphMetric.value;graphMetric.replaceChildren();
      for(const m of rows)graphMetric.add(new Option(m.label+'（'+m.unit+'）',m.id));
      if(rows.some(m=>m.id===previous))graphMetric.value=previous;
      graphMetric.disabled=false;
      if(!rows.length){graph.textContent='集計項目はありません。';return;}
      await loadGraph();
    }catch(e){statsFailure294(graph,'集計項目を取得できませんでした。','集計項目を再取得',loadMetricChoices294,alive);}
  }
  section.addEventListener('toggle',()=>{if(section.open)void loadMetricChoices294();});""")
rep("metricLabel.textContent='グラフの集計項目';","metricLabel.textContent='今月のグラフ（集計項目）';")
rep("const pause=()=>{pauseOwnTrend();viewGeneration++;historyGeneration++;historyBusy=false;history.inert=false;if(!editOpen())resetHistory();syncHistoryActions();};","const pause=()=>{pauseOwnTrend();viewGeneration++;historyGeneration++;totalGeneration++;graphGeneration++;metricGeneration294++;totals.replaceChildren();graph.replaceChildren();historyBusy=false;history.inert=false;if(!editOpen())resetHistory();syncHistoryActions();};")
x=x[:start]+part+x[end:];assert x.count('更新293')==1
p.write_text(x.replace('更新293','更新294'))
