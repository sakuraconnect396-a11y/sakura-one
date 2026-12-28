"""Apply the coach distance/records UI to an exact copied beta or isolated candidate."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def rep(old,new):
 global s
 if s.count(old)!=1:raise ValueError(f'Expected one match, got {s.count(old)}: {old[:120]}')
 s=s.replace(old,new)
rep('<label>集計項目<select id="rankingMetric41" required></select></label>','<label>集計項目<select id="rankingMetric41" required aria-describedby="rankingMetricNoteV1"><option value="">読み込み中</option></select></label><p class="rank-v1-caption" id="rankingMetricNoteV1" role="status">走行距離は標準項目です。</p>')
rep('<button type="submit" id="rankingRun41" disabled>ランキングを表示</button>','<p id="rankingRunHintV1" class="rank-v1-caption" aria-live="polite"></p><button type="submit" id="rankingRun41" class="primary" aria-describedby="rankingRunHintV1" disabled>ランキングを表示</button>')
rep('<summary>競技記録・自己ベスト</summary>','<summary><span class="record-menu-name-v1">競技記録・自己ベスト</span><span class="record-menu-help-v1">選手別の記録・自己ベストを確認</span></summary>')
rep('<summary>選手の練習日誌</summary>','<summary><span class="record-menu-name-v1">選手の練習日誌</span><span class="record-menu-help-v1">選手と日付を選んで練習内容を入力</span></summary>')
rep('<summary>自己ベスト・育成・怪我と体調</summary>','<summary><span class="record-menu-name-v1">自己ベスト・育成・怪我と体調</span><span class="record-menu-help-v1">自己ベスト・目標・コンディション</span></summary>')
rep('<summary>振り返りの設定・担当選手</summary>','<summary><span class="record-menu-name-v1">振り返りの設定・担当選手</span><span class="record-menu-help-v1">振り返りと担当選手の確認</span></summary>')
rep('</head>','''<style>
#rankingForm41 input[type=date],#rankingForm41 select,#rankingForm41 fieldset,#diaryForm39 input[type=date],#diaryForm39 textarea,#diaryForm39 select{box-sizing:border-box;min-width:0;width:100%;max-width:100%}
#rankingForm41 input[type=date],#diaryForm39 input[type=date]{min-inline-size:0;display:block;-webkit-appearance:none}
#rankingQuickPeriodV1{grid-template-columns:repeat(3,minmax(0,1fr));gap:6px}
#rankingQuickPeriodV1 button{min-width:0;min-height:44px;margin:0;padding:5px 3px}
#rankingForm41 #rankingRun41{display:block;width:100%;min-height:48px;box-sizing:border-box;margin:8px 0;padding:10px;font-size:1rem;font-weight:700}
#rankingForm41 #rankingRun41:disabled{background:#e7e2e5;color:#60545a;opacity:1;box-shadow:none}
#rankingRunHintV1:not(:empty){padding:8px;background:#fff3e3;color:#745122;border-radius:8px}
#rankingPickerV1{border:1px solid #ecd9e3;border-radius:12px;padding:10px}
#planner26>#competition56,#planner26>#diary39,#manage45:not([data-cloud-tab=schedule])>details.diary036{box-sizing:border-box;border:1px solid #efd8e3;border-radius:14px;background:#fff;padding:0;margin:10px 0;min-width:0;overflow:hidden}
#planner26>#competition56>summary,#planner26>#diary39>summary,#manage45:not([data-cloud-tab=schedule])>details.diary036>summary{background:#fae9f1;color:#841344;padding:14px;min-height:44px;box-sizing:border-box;font-size:1.02rem;font-weight:750;overflow-wrap:anywhere;cursor:pointer}
#planner26>#competition56>summary:focus-visible,#planner26>#diary39>summary:focus-visible,#manage45:not([data-cloud-tab=schedule])>details.diary036>summary:focus-visible{outline:3px solid #9d1b54;outline-offset:-3px}
#planner26>#competition56[open]>:not(summary),#planner26>#diary39[open]>:not(summary),#manage45:not([data-cloud-tab=schedule])>details.diary036[open]>:not(summary){margin-left:12px;margin-right:12px;max-width:calc(100% - 24px);min-width:0;box-sizing:border-box}
.record-menu-help-v1{display:block;color:#65545d;font-size:.78rem;font-weight:500;line-height:1.45;margin-top:5px}
#competition56 input,#competition56 select,#diary39 select,#diary39 textarea{width:100%;box-sizing:border-box;min-width:0}
#diary39 #diarySave39{min-height:48px;width:100%;margin:10px 0}
</style></head>''')
rep(" $('rankingRun41').disabled=rankingBusy41||!rankingPicker41.ready()||!$('rankingMetric41').options.length||!count||count>rankingAthleteLimit41;",""" const metric=$('rankingMetric41').value,from=$('rankingFrom41').value,to=$('rankingTo41').value;
 const reason=rankingBusy41?'集計中です。':!rankingPicker41.ready()?'選手一覧を読み込んでから集計できます。':!metric?'集計項目を選んでください。':!count?'集計する選手を1人以上選んでください。':count>rankingAthleteLimit41?'一度に1,000人まで集計できます。':!from||!to||to<from?'集計する期間を確認してください。':(Date.parse(to)-Date.parse(from))/86400000>=366?'集計期間は366日以内にしてください。':'';
 $('rankingRun41').disabled=!!reason;$('rankingRunHintV1').textContent=reason;""")
rep("$('rankingFrom41').value=start;$('rankingTo41').value=today;$('rankingResult41').replaceChildren();","$('rankingFrom41').value=start;$('rankingTo41').value=today;$('rankingResult41').replaceChildren();syncRankingSelection41();")
rep("$('rankingForm41').reset();$('rankingMetric41').replaceChildren();", "$('rankingForm41').reset();$('rankingMetric41').replaceChildren(new Option('読み込み中',''));$('rankingMetricNoteV1').textContent='走行距離は標準項目です。';")
rep("request('/rest/v1/training_metric_definitions?'+new URLSearchParams({team_id:'eq.'+team,select:'id,label,unit',order:'sort_order.asc'})),","request('/rest/v1/training_metric_definitions?'+new URLSearchParams({team_id:'eq.'+team,active:'eq.true',select:'id,label,unit',order:'sort_order.asc'})).catch(()=>null),")
rep(" for(const m of metrics)$('rankingMetric41').add(new Option(m.label+'（'+m.unit+'）',m.id));",""" const select=$('rankingMetric41');select.replaceChildren(new Option('走行距離（km）','distance_km'));
 const valid=Array.isArray(metrics)&&metrics.every(m=>m&&typeof m.id==='string'&&/^[0-9a-f-]{36}$/.test(m.id)&&typeof m.label==='string'&&typeof m.unit==='string');
 if(valid)for(const m of metrics)select.add(new Option(m.label+'（'+m.unit+'）',m.id));
 $('rankingMetricNoteV1').textContent=valid?(metrics.length?'走行距離とチーム独自の集計項目を選べます。':'走行距離は標準項目です。チーム独自の集計項目は未登録です。'):'チーム独自の集計項目を取得できませんでした。走行距離は集計できます。';
 select.value='distance_km';""")
rep("syncRankingSelection41();$('rankingResult41').textContent=athletes.length&&metrics.length?'':'集計できる選手または項目がありません。';","syncRankingSelection41();$('rankingResult41').textContent=athletes.length?'':'集計対象となる在籍選手がいません。';")
# A coach-only UI guard is not a grant: actual REST always uses the current user's existing RLS.
rep("$('rankingForm41').onsubmit=async ev=>{",'''// Native distance comes from the existing authorized diary distance field.
async function coachDistanceRankingV1(team,ids,from,end,location,current){
 const validId=id=>typeof id==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(id);
 if(!ids.length||ids.length>1000||!ids.every(validId)||new Set(ids).size!==ids.length)throw Error('Invalid athlete selection');
 const sessionUser=uid;
 const coachNow=async()=>{
  if(!current()||uid!==sessionUser)return false;
  const memberships=await request('/rest/v1/team_members?select=role,teams(id,name)&user_id=eq.'+encodeURIComponent(sessionUser));
  if(!current()||uid!==sessionUser)return false;
  if(!Array.isArray(memberships)||!memberships.some(m=>m?.role==='coach'&&m.teams?.id===team))throw Object.assign(Error('Ranking access changed'),{code:'RANKING_ACCESS'});
  return true;
 };
 if(!await coachNow())return null;
 const totals=new Map(),seen=new Set();let records=0;
 // Short URL filters; keyset pages never assume a short page is complete.
 // No partial ranking if a later chunk/page fails or an access scope changed.
 for(let i=0;i<ids.length;i+=40){
  const chunk=ids.slice(i,i+40),allowed=new Set(chunk);
  const rows=await rankingPages68((cursor,limit)=>{
    const q=new URLSearchParams({team_id:'eq.'+team,athlete_id:'in.('+chunk.join(',')+')',log_date:'gte.'+from,select:'id,team_id,athlete_id,log_date,location_id,distance_km',order:'id.asc',limit:String(limit),...(cursor?{id:'gt.'+cursor}:{}),...(location?{location_id:'eq.'+location}:{})});
    q.append('log_date','lte.'+end);return request('/rest/v1/training_logs?'+q);
  },current,200,130);
  if(!current()||rows===null)return null;
  for(const row of rows){
   if(++records>60000)throw Object.assign(Error('Ranking record limit'),{code:'RANKING_LIMIT'});
   if(!row||row.team_id!==team||!allowed.has(row.athlete_id)||seen.has(row.id)||typeof row.log_date!=='string'||!/^\\d{4}-\\d{2}-\\d{2}$/.test(row.log_date)||row.log_date<from||row.log_date>end||(location&&row.location_id!==location))throw Error('Invalid ranking row');
   seen.add(row.id);
   if(row.distance_km===null)continue;
   if(typeof row.distance_km!=='number'&&typeof row.distance_km!=='string'||row.distance_km===''||!Number.isFinite(Number(row.distance_km))||Number(row.distance_km)<0)throw Error('Invalid distance');
   const total=(totals.get(row.athlete_id)||0)+Number(row.distance_km);
   if(!Number.isFinite(total))throw Error('Invalid total');
   totals.set(row.athlete_id,total);
  }
 }
 if(!await coachNow())return null;
 const ranked=[...totals].map(([athlete_id,km])=>({athlete_id,total:Math.round(km*1000)/1000})).filter(r=>r.total>0).sort((a,b)=>b.total-a.total||a.athlete_id.localeCompare(b.athlete_id));
 let place=0,previous=null;return ranked.map(r=>{if(r.total!==previous){place++;previous=r.total;}return {...r,position:place};});
}
$('rankingForm41').onsubmit=async ev=>{''')
rep("const out=$('rankingResult41'),button=$('rankingRun41');if(button.disabled||!session||!team)return;","const out=$('rankingResult41'),button=$('rankingRun41');if(button.disabled||!session||!team||!teamNotesMembership052.some(m=>m.role==='coach'&&m.teams?.id===team))return;")
rep(" const rows=await request('/rest/v1/rpc/'+rpcName,{method:'POST',body:JSON.stringify({p_team_id:team,p_metric_id:metricId,p_athlete_ids:ids,p_from:from,p_to:plannerIso26(to),...(location?{p_location_id:location}:{})})});"," const rows=metricId==='distance_km'?await coachDistanceRankingV1(team,ids,from,end,location,current):await request('/rest/v1/rpc/'+rpcName,{method:'POST',body:JSON.stringify({p_team_id:team,p_metric_id:metricId,p_athlete_ids:ids,p_from:from,p_to:plannerIso26(to),...(location?{p_location_id:location}:{})})});")
rep("caption.textContent=metric+' ／ '+locationLabel+' ／ '+from+'〜'+end+' ／ 集計対象 '+ids.length+'人・結果 '+rows.length+'人';","caption.textContent=metric+' ／ '+locationLabel+' ／ '+from+'〜'+end+' ／ 集計対象 '+ids.length+'人・結果 '+rows.length+'人'+(metricId==='distance_km'?'（閲覧できる日誌の走行距離を集計）':'');")
rep("},location?'この拠点・期間の記録がありません。':'記録がありません。');","},metricId==='distance_km'?'選択した期間・拠点に、閲覧可能な走行距離の記録がありません。':location?'この拠点・期間の記録がありません。':'記録がありません。');")
rep("if(current())out.textContent=location?'拠点別の集計を取得できませんでした。全拠点の集計は別に試せます。':'練習量ランキングを取得できませんでした。';","if(current())out.textContent=e?.code==='RANKING_LIMIT'?'記録が多く、全件集計できませんでした。期間や選手を絞り込んでください。':location?'拠点別の集計を取得できませんでした。全拠点の集計は別に試せます。':'練習量ランキングを取得できませんでした。';")
p.write_text(s)
