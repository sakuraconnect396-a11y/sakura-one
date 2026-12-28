"""Beta181 -> 182: retry loading diary metric controls without losing drafts."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1]);s=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='572fa0da3319d238194eb7593f4e4e7938cc01916129570bc89584df8b81ba57'
def rep(a,b):
 global s
 assert s.count(a)==1,(a[:120],s.count(a))
 s=s.replace(a,b)
rep('（更新181）','（更新182）')
rep("function appendMemberDiary40(panel,team,athlete,role,session){","""function diaryMetricRows182(rows,event){
 if(!Array.isArray(rows))throw Error('集計項目の形式を確認できません。');
 const ids=new Set();
 for(const m of rows){
  if(!m||typeof m.id!=='string'||!m.id||ids.has(m.id)||typeof m.label!=='string'||!m.label.trim()||typeof m.unit!=='string'||!m.unit.trim()||
    (m.event_scope!=null&&(!Array.isArray(m.event_scope)||m.event_scope.some(x=>typeof x!=='string'))))throw Error('集計項目の形式を確認できません。');
  ids.add(m.id);
 }
 return rows.filter(m=>metricMatchesEvent43(m,event));
}
function diaryMetricRetry182(fields,label){
 const status=document.createElement('p'),button=document.createElement('button');
 status.setAttribute('aria-live','polite');status.className='diary-metric-status182';status.hidden=true;
 button.type='button';button.className='soft';button.textContent=label;button.hidden=true;
 fields.after(status,button);
 return {status,button};
}
function appendMemberDiary40(panel,team,athlete,role,session){""")
a=s.index("            request('/rest/v1/training_metric_definitions?'+new URLSearchParams({team_id:'eq.'+team,active:'eq.true',select:'id,label,unit,event_scope',order:'sort_order.asc'})).then(rows=>{")
b=s.index("            form.onsubmit=async ev=>{",a)
s=s[:a]+"""            const metricRetry182=diaryMetricRetry182(fields,'追加項目を再取得');
            let metricsLoading182=false,metricsLoaded182=false;
            async function loadExtraMetrics182(){
              if(metricsLoading182||metricsLoaded182||!current()||!form.isConnected)return;
              metricsLoading182=true;save.disabled=true;metricRetry182.button.disabled=true;
              metricRetry182.status.hidden=false;metricRetry182.status.textContent='追加項目を取得中…';
              try{
                const rows=await request('/rest/v1/training_metric_definitions?'+new URLSearchParams({team_id:'eq.'+team,active:'eq.true',select:'id,label,unit,event_scope',order:'sort_order.asc'}));
                if(!current()||!form.isConnected)return;
                for(const metric of diaryMetricRows182(rows,athlete.event)){
                  if(durationMetric88(metric)){
                    sessionFields.enable(metric,fields);
                    original.set(metric.id,String(row.duration_minutes??''));continue;
                  }
                  if(original.has(metric.id))continue;
                  const label=document.createElement('label');label.textContent=metric.label+'（'+metric.unit+'）';
                  const input=document.createElement('input');input.type='number';input.min='0';input.max='99999999999.999';input.step='0.001';input.dataset.metricId=metric.id;original.set(metric.id,'');label.append(input);fields.append(label);
                }
                metricsLoaded182=true;metricRetry182.status.hidden=metricRetry182.button.hidden=true;save.disabled=false;
              }catch(e){
                if(current()&&form.isConnected){
                  metricRetry182.status.textContent=e.isAccessError?'追加項目の閲覧権限を確認できません。所属を確認してから再取得してください。':'追加項目を取得できませんでした。記録済みの項目は編集できます。';
                  metricRetry182.button.hidden=false;save.disabled=!!e.isAccessError;
                }
              }finally{metricsLoading182=false;metricRetry182.button.disabled=false;}
            }
            metricRetry182.button.onclick=()=>void loadExtraMetrics182();
            void loadExtraMetrics182();
"""+s[b:]
rep("ev.preventDefault();if(!current()||deleting||save.disabled||!detail.value.trim())return;","ev.preventDefault();if(!current()||deleting||metricsLoading182||save.disabled||!detail.value.trim())return;")
a=s.index("  section.addEventListener('toggle',async()=>{\n    syncWrite181();")
b=s.index("  form.onsubmit=async ev=>{",a)
s=s[:a]+"""  const metricRetry182=diaryMetricRetry182(fields,'集計項目を再取得');
  async function loadNewMetrics182(){
    if(!section.open||loaded||loading||!current())return;
    loading=true;metricRetry182.button.disabled=true;
    metricRetry182.status.hidden=false;metricRetry182.status.textContent='集計項目を取得中…';
    try{
      const metrics=await request('/rest/v1/training_metric_definitions?'+new URLSearchParams({team_id:'eq.'+team,active:'eq.true',select:'id,label,unit,event_scope',order:'sort_order.asc,label.asc'}));
      if(!current())return;
      for(const metric of diaryMetricRows182(metrics,athlete.event)){
        if(durationMetric88(metric)){sessionFields.enable(metric,fields);continue;}
        const label=document.createElement('label');label.textContent=metric.label+'（'+metric.unit+'）';
        const input=document.createElement('input');input.type='number';input.min='0';input.max='99999999999.999';input.step='0.001';input.dataset.metricId=metric.id;label.append(input);fields.append(label);
      }
      loaded=true;metricRetry182.status.hidden=metricRetry182.button.hidden=true;syncWrite181();
    }catch(e){
      if(current()){
        metricRetry182.status.textContent=e.isAccessError?'集計項目の閲覧権限を確認できません。所属を確認してから再取得してください。':'集計項目を取得できませんでした。入力内容はそのままです。再取得してから日誌を保存してください。';
        metricRetry182.button.hidden=false;
      }
    }finally{loading=false;metricRetry182.button.disabled=false;}
  }
  metricRetry182.button.onclick=()=>void loadNewMetrics182();
  section.addEventListener('toggle',()=>{
    syncWrite181();
    if(section.open&&pending181()&&!pending181().busy)feedback.textContent='前回の日誌の保存状況を確認してください。';
    void loadNewMetrics182();
  });
"""+s[b:]
p.write_text(s)
