// Build-time team policy. Never persist inferred answers or treat them as check-ins.
const attendanceModesV1 = new Map(); // team UUID -> 'reply' or 'weekly'
function weeklyModeV1(team) {
 return !!team && (attendanceModesV1.get(team) ?? 'weekly') === 'weekly';
}
function regularPracticeV1(team,e) {
 return weeklyModeV1(team) && e?.event_type==='practice' && !!e.calendar_location_id &&
  !e.calendar_closure && !e.cancelled && !isJoint107(e.title) &&
  !!e.event_date && (!e.end_date || e.end_date===e.event_date);
}
function scheduledFamilyV1(team,row,profile) {
 const e=row?.team_events,w=profile?.plan;
 return regularPracticeV1(team,e) && profile?.team===team && w?.team_id===team &&
  Number.isInteger(w.days) && w.days>0 && w.days<=127 &&
  !!(w.days & dayBit105(e.event_date)) && profile.allowed(e,row.event_id);
}
function plannedAnswerV1(row,regular) {
 return regular && row.status==='undecided' ? {...row,status:'attending'} : row;
}
function exclusionsV1(rows) {
 if(!Array.isArray(rows)||rows.some(e=>!Array.isArray(e)||e.length!==3||e.some(x=>typeof x!=='string'||!x)))throw Error('曜日除外を再確認してください。');
 return new Set(rows.map(e=>e.join('|')));
}
function rosterPlanV1(team,event,rows,excluded) {
 if(!regularPracticeV1(team,event))return rows;
 return rows.map(row=>{
  if(row.athletes?.status!=='active'||row.status==='absent')return row;
  if(excluded.has([event.id,row.athlete_id,event.event_date].join('|')))return {...row,status:'off'};
  return plannedAnswerV1(row,true);
 });
}
