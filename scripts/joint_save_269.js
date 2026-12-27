   if(wasJoint){
    sent=true;feedback.textContent='合同練習と出欠名簿を登録中…';
    const ids=selected.map(a=>a.id);
    const result=await request('/rest/v1/rpc/create_joint_v1',{method:'POST',body:JSON.stringify({
     p_team:team,p_ids:ids,p_dates:dates,
     p_event:{title:data.title,start_time:data.start_time,end_time:data.end_time,location:data.location,notes:data.notes}
    })});
    if(!valid())return;
    const expected=new Set(dates);
    if(!Array.isArray(result)||result.length!==dates.length||new Set(result.map(r=>r.id)).size!==dates.length||
      result.some(r=>!r.id||r.team_id!==team||!expected.delete(r.event_date)||!Array.isArray(r.athlete_ids)||
       r.athlete_ids.length!==ids.length||new Set(r.athlete_ids).size!==ids.length||r.athlete_ids.some(id=>!chosen.has(id))))throw Error();
    for(const box of document.querySelectorAll('[data-plan-team-v1]'))if(box.dataset.planTeamV1===team)box.refreshPlanV1?.();
    if($('team21').value===team)void loadEvents46(true);
    await done(ids.length,dates.length);
    return;
   }
