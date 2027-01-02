"""Load custom diary statistics only when the user opens them, review artifact."""
from pathlib import Path
from hashlib import sha256
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='5a406dc038722a9d1ccd0e2cfdf00917740fb3c26fbfbe0010cdde244c7ed32d':
 raise ValueError('Unexpected UX345 baseline; review integration first')
x=raw.decode()
def one(a,b):
 global x
 if x.count(a)!=1:raise ValueError(('Unexpected anchor',a[:120],x.count(a)))
 x=x.replace(a,b,1)
one('  let totalGeneration=0;\n  async function loadTotals(){\n    if(!historyCurrent())return;', '''  let totalGeneration=0;
  let customPanelUx346=null,metricsActiveUx346=false;
  const metricsVisibleUx346=()=>historyCurrent()&&statsPanel.open&&(!customPanelUx346||customPanelUx346.open);
  async function loadTotals(){
    if(!metricsVisibleUx346())return;''')
one('const alive=()=>historyCurrent()&&view===viewGeneration&&generation===totalGeneration;', 'const alive=()=>metricsVisibleUx346()&&view===viewGeneration&&generation===totalGeneration;')
one('if(!historyCurrent()||graphMetric.disabled)return;', 'if(!metricsVisibleUx346()||graphMetric.disabled)return;')
one('const alive=()=>historyCurrent()&&view===viewGeneration&&generation===graphGeneration;', 'const alive=()=>metricsVisibleUx346()&&view===viewGeneration&&generation===graphGeneration;')
one('async function loadMetricChoices294(){\n    if(!historyCurrent())return;', 'async function loadMetricChoices294(){\n    if(!metricsVisibleUx346())return;')
one('const alive=()=>historyCurrent()&&view===viewGeneration&&generation===metricGeneration294;', 'const alive=()=>metricsVisibleUx346()&&view===viewGeneration&&generation===metricGeneration294;')
one("""  section.addEventListener('toggle',()=>{if(section.open)void loadMetricChoices294();});
  period.onchange=loadTotals;
  section.addEventListener('toggle',()=>{if(section.open)loadTotals();});""","""  const pauseMetricsUx346=()=>{
    metricsActiveUx346=false;totalGeneration++;graphGeneration++;metricGeneration294++;
    totals.replaceChildren();graph.replaceChildren();graphMetric.disabled=true;
  };
  function syncMetricsUx346(){
    if(!metricsVisibleUx346()){if(metricsActiveUx346)pauseMetricsUx346();return;}
    if(metricsActiveUx346)return;
    metricsActiveUx346=true;void loadTotals();void loadMetricChoices294();
  }
  period.onchange=loadTotals;""")
one("""    custom.append(customSummary,periodLabel,totals,metricLabel,graph);statsPanel.append(ownTrendRoot,custom);
    statsPanel.addEventListener('toggle',()=>{if(statsPanel.open)ensureOwnTrend();else pauseOwnTrend();});""","""    custom.append(customSummary,periodLabel,totals,metricLabel,graph);statsPanel.append(ownTrendRoot,custom);
    customPanelUx346=custom;custom.addEventListener('toggle',syncMetricsUx346);
    statsPanel.addEventListener('toggle',()=>{if(statsPanel.open)ensureOwnTrend();else pauseOwnTrend();});""")
one("  history.classList.add('diary-sheet-list134');section.append(summary,past,historyGuide,monthFilter.root,status,retry,diarySheetHeader134(),history,more,statsPanel);panel.append(section);","""  graphMetric.disabled=true;
  statsPanel.addEventListener('toggle',syncMetricsUx346);
  section.addEventListener('toggle',syncMetricsUx346);
  history.classList.add('diary-sheet-list134');section.append(summary,past,historyGuide,monthFilter.root,status,retry,diarySheetHeader134(),history,more,statsPanel);panel.append(section);""")
one('      totalGeneration++;\n      graphGeneration++;\n      section.open=false;', '      pauseMetricsUx346();\n      section.open=false;')
one('const pause=()=>{pauseOwnTrend();viewGeneration++;historyGeneration++;totalGeneration++;graphGeneration++;metricGeneration294++;totals.replaceChildren();graph.replaceChildren();', 'const pause=()=>{pauseOwnTrend();viewGeneration++;historyGeneration++;pauseMetricsUx346();')
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
