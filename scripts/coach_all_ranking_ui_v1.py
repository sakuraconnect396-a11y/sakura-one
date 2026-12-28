"""Remove the coach athlete picker; automatically rank every active athlete.
Patch the exact copied beta UI or compatible isolated candidate, no remote writes."""
from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
def rep(a,b):
 global s
 if s.count(a)!=1:raise ValueError(f'Expected one match ({s.count(a)}): {a[:100]}')
 s=s.replace(a,b)
# Remove the entire bulky picker, not just hide it.
start=s.index('<fieldset id="rankingPickerV1">');end=s.index('</fieldset>',start)+len('</fieldset>')
s=s[:start]+'<p id="rankingRosterCountV1" class="rank-v1-caption" role="status">在籍選手全員を集計します。</p>'+s[end:]
rep('class="primary" aria-describedby="rankingRunHintV1" disabled>ランキングを表示</button>','class="primary" aria-describedby="rankingRunHintV1" disabled>ランキングを更新</button>')
# Remove the now unused UI controller. Its standalone demo is kept unchanged.
start=s.index('const rankingAthleteLimit41=1000;');end=s.index('function setRankingPeriodV1(',start)
s=s[:start]+'''const rankingRosterLimitV1=25800;
let rankingBusy41=false,rankingAllRowsV1=null;
function syncRankingSelection41(){
 const count=rankingAllRowsV1?.length??0;
 const metric=$('rankingMetric41').value,from=$('rankingFrom41').value,to=$('rankingTo41').value;
 const reason=rankingBusy41?'集計中です。':rankingAllRowsV1===null?'選手一覧を読み込んでいます。':!count?'在籍選手がいません。':!metric?'集計項目を選んでください。':!from||!to||to<from?'集計する期間を確認してください。':(Date.parse(to)-Date.parse(from))/86400000>=366?'集計期間は366日以内にしてください。':'';
 $('rankingRun41').disabled=!!reason;$('rankingRunHintV1').textContent=reason;
 $('rankingRosterCountV1').textContent=rankingAllRowsV1===null?'在籍選手全員を集計します。':'集計対象：在籍選手 全'+count.toLocaleString('ja-JP')+'人';
}
function rankingAllLabelsV1(rows){
 const norm=v=>String(v??'').normalize('NFKC').toLocaleLowerCase('ja-JP').replace(/\\s+/gu,'');
 const counts=new Map(),seen=new Map();
 const sorted=rows.slice().sort((a,b)=>String(a.name).localeCompare(String(b.name),'ja')||a.id.localeCompare(b.id));
 for(const a of sorted){const k=norm(a.name);counts.set(k,(counts.get(k)||0)+1);}
 return sorted.map(a=>{const k=norm(a.name),n=(seen.get(k)||0)+1;seen.set(k,n);return {...a,label:String(a.name)+(counts.get(k)>1?'［同姓同名 '+n+'/'+counts.get(k)+'］':'')};});
}
''' + s[end:]
rep("rankingPicker41.reset();syncRankingSelection41();","rankingAllRowsV1=null;syncRankingSelection41();")
rep("if(rankingBusy41||e.target.closest('#rankingPickerV1'))return;","if(rankingBusy41)return;")
rep("rankingPicker41.setRows(athletes);","if(!Array.isArray(athletes)||athletes.length>rankingRosterLimitV1)throw Error('Incomplete roster');\n rankingAllRowsV1=rankingAllLabelsV1(athletes);")
rep("syncRankingSelection41();$('rankingResult41').textContent=athletes.length?'':'集計対象となる在籍選手がいません。';","syncRankingSelection41();$('rankingResult41').textContent=athletes.length?'':'集計対象となる在籍選手がいません。';\n if(athletes.length)await runRankingAllV1(true);")
rep("if(!ids.length||ids.length>1000||!ids.every(validId)","if(!ids.length||ids.length>rankingRosterLimitV1||!ids.every(validId)")
rep("$('rankingForm41').onsubmit=async ev=>{\n ev.preventDefault();const team=$('team21').value,session=token;","""// The server's legacy custom-metric RPC accepts at most 1,000 IDs. Bounded
// batches cover every active athlete; recalculate ranks globally, never merge ranks.
async function coachCustomAllRankingV1(team,ids,metric,from,to,location,current){
 const rows=[],seen=new Set(),sessionUser=uid;
 const coachNow=async()=>{
  if(!current()||uid!==sessionUser)return false;
  const membership=await request('/rest/v1/team_members?select=role,teams(id,name)&user_id=eq.'+encodeURIComponent(sessionUser));
  if(!current()||uid!==sessionUser)return false;
  if(!Array.isArray(membership)||!membership.some(m=>m?.role==='coach'&&m.teams?.id===team))throw Error('Ranking access changed');
  return true;
 };
 if(!await coachNow())return null;
 for(let i=0;i<ids.length;i+=100){
  if(!current())return null;
  const batch=ids.slice(i,i+100),allowed=new Set(batch),rpc=location?'preview_training_venue_ranking_052':'preview_training_metric_ranking';
  const response=await request('/rest/v1/rpc/'+rpc,{method:'POST',body:JSON.stringify({p_team_id:team,p_metric_id:metric,p_athlete_ids:batch,p_from:from,p_to:to,...(location?{p_location_id:location}:{})})});
  if(!current())return null;
  if(!Array.isArray(response)||response.length>batch.length)throw Error('Invalid ranking batch');
  for(const r of response){
   if(!r||!allowed.has(r.athlete_id)||seen.has(r.athlete_id)||r.total==null||r.total===''||!Number.isFinite(Number(r.total))||Number(r.total)<0||!Number.isSafeInteger(Number(r.position))||Number(r.position)<1)throw Error('Invalid ranking row');
   seen.add(r.athlete_id);rows.push({athlete_id:r.athlete_id,total:Number(r.total)});
  }
 }
 if(!await coachNow())return null;
 rows.sort((a,b)=>b.total-a.total||a.athlete_id.localeCompare(b.athlete_id));
 let rank=0,last=null;return rows.map(r=>{if(last!==r.total){rank++;last=r.total;}return {...r,position:rank};});
}
async function runRankingAllV1(initial=false){
 const team=$('team21').value,session=token;""")
rep("const ids=rankingPicker41.ids(),selectedRows=new Map(rankingPicker41.selectedRows().map(r=>[r.id,r]));","let roster=rankingAllRowsV1??[],ids=roster.map(r=>r.id),selectedRows=new Map(roster.map(r=>[r.id,r]));")
rep("if(!ids.length||ids.length>rankingAthleteLimit41||!from||!end||end<from){out.textContent='選手と期間を確認してください。';return;}","if(!ids.length||ids.length>rankingRosterLimitV1||!from||!end||end<from){out.textContent='集計する期間と選手一覧をご確認ください。';return;}")
rep("rankingBusy41=true;filters.forEach(el=>el.disabled=true);rankingPicker41.setBusy(true);button.disabled=true;out.textContent='集計中…';","rankingBusy41=true;filters.forEach(el=>el.disabled=true);syncRankingSelection41();out.textContent='全員分を集計中…';")
rep("const rpcName=location?'preview_training_venue_ranking_052':'preview_training_metric_ranking';\n const rows=metricId==='distance_km'?await coachDistanceRankingV1(team,ids,from,end,location,current):await request('/rest/v1/rpc/'+rpcName,{method:'POST',body:JSON.stringify({p_team_id:team,p_metric_id:metricId,p_athlete_ids:ids,p_from:from,p_to:plannerIso26(to),...(location?{p_location_id:location}:{})})});","""if(!initial){
  const latest=await rankingPages68((cursor,limit)=>request('/rest/v1/athletes?'+new URLSearchParams({team_id:'eq.'+team,status:'eq.active',select:'id,name,grade,event',order:'id.asc',limit:String(limit),...(cursor?{id:'gt.'+cursor}:{})})),current);
  if(!current())return;
  if(!Array.isArray(latest)||latest.length>rankingRosterLimitV1)throw Error('Incomplete roster');
  rankingAllRowsV1=roster=rankingAllLabelsV1(latest);ids=roster.map(r=>r.id);selectedRows=new Map(roster.map(r=>[r.id,r]));
  if(!ids.length){out.textContent='在籍選手がいません。';return;}
 }
 const rows=metricId==='distance_km'?await coachDistanceRankingV1(team,ids,from,end,location,current):await coachCustomAllRankingV1(team,ids,metricId,from,plannerIso26(to),location,current);""")
rep("集計対象 '+ids.length+'人・結果 '+rows.length+'人","在籍全'+ids.length+'人・記録あり '+rows.length+'人")
rep("期間や選手を絞り込んでください。","期間を短くして再集計してください。")
rep("filters.forEach(el=>el.disabled=false);rankingPicker41.setBusy(false);syncRankingSelection41();","filters.forEach(el=>el.disabled=false);syncRankingSelection41();")
rep("};\nlet diaryGeneration39=0;","}\n$('rankingForm41').onsubmit=ev=>{ev.preventDefault();return runRankingAllV1();};\nlet diaryGeneration39=0;")
rep("if(period&&!$('rankingFrom41').disabled)setRankingPeriodV1(period);","if(period&&!$('rankingFrom41').disabled){setRankingPeriodV1(period);if(!$('rankingRun41').disabled)runRankingAllV1();}")
# An explicit filter change clears the old result and explains the next action.
rep("syncRankingSelection41();$('rankingResult41').replaceChildren();\n});\n$('rankingMenuV1')","syncRankingSelection41();$('rankingResult41').textContent='条件を変更しました。「ランキングを更新」で再集計できます。';\n});\n$('rankingMenuV1')")
# No dormant UI picker references in the signed-in source.
assert 'rankingPicker41' not in s and 'rankingAthleteLimit41' not in s
p.write_text(s)
