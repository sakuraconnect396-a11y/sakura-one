import {mountHistoricalRecordsV1} from './historical-records-v1.mjs';
const team='00000000-0000-4000-8000-000000000001',athlete='00000000-0000-4000-8000-000000000002',former='00000000-0000-4000-8000-000000000003',revision='a'.repeat(64);
const records=[{event:'800m',unit:'seconds',value:126.34,date:'2026-10-17',wind:null},{event:'1500m',unit:'seconds',value:270.45,date:'2026-11-22',wind:null}];
const initial=[{display_name:'架空選手 A',result_value:247.32,result_unit:'seconds',result_date:'2025-05-10'},{display_name:'架空選手 B',result_value:251.62,result_unit:'seconds',result_date:'2026-06-21'},{display_name:'架空選手 C',result_value:258.08,result_unit:'seconds',result_date:'2026-09-18'}];
let role='coach',session={},cleanup=null,enabled=true,athleteConsent=false,parentConsent=false,formerConsent=true;
const getMemberships=()=>role==='former'?[]:[{role,teams:{id:team,name:'架空陸上チーム'}}];
const response=async(path,opts)=>{const command=path.split('/').pop(),p=JSON.parse(opts.body??'{}');
 if(command==='historical_record_setting_v1'){if(role!=='coach'||p.t!==team)throw Error('denied');if(typeof p.v==='boolean')enabled=p.v;return enabled;}
 if(command==='historical_record_options_v1'){if(!enabled||!['coach','athlete'].includes(role)||p.t!==team)throw Error('denied');return [...((role==='coach'||initial.filter((_,i)=>i!==0||formerConsent).length+(athleteConsent&&parentConsent?1:0)>=3)?[{event:'1500m',result_unit:'seconds'}]:[]),...(athleteConsent&&parentConsent&&role==='coach'?[{event:'800m',result_unit:'seconds'}]:[])];}
 if(command==='historical_record_rows_v1'){if(!enabled||!['coach','athlete'].includes(role)||p.t!==team)throw Error('denied');const rows=p.ev==='800m'?[]:initial.filter((r,i)=>i!==0||formerConsent);if(athleteConsent&&parentConsent){const rec=records.find(r=>r.event===p.ev);if(rec)rows.push({display_name:'架空選手 D',result_value:rec.value,result_unit:'seconds',result_date:rec.date});}return (role==='athlete'&&rows.length<3?[]:rows).sort((a,b)=>a.result_value-b.result_value).map((r,i)=>({...r,position:i+1}));}
 if(command==='historical_record_subjects_v1')return ['athlete','parent'].includes(role)&&p.t===team?[{athlete_id:athlete,display_name:'架空選手 D'}]:[];
 if(command==='historical_record_departures_v1')return role==='former'?[{team_id:team,athlete_id:former,team_name:'架空陸上チーム',athlete_name:'架空選手 A',allowed:formerConsent}]:[];
 if(command==='historical_record_consent_v1'){
  if(role==='former'&&p.t===team&&p.a===former){if(p.v===false)formerConsent=false;else if(p.v===true)throw Error('denied');return {active:false,allowed:formerConsent,team_enabled:enabled,snapshot:null,record_count:null,display_name:null,records:[]};}
  if(!['athlete','parent'].includes(role)||p.t!==team||p.a!==athlete)throw Error('denied');
  if(p.v===true&&(!enabled||p.expected!==revision))throw Error('denied');
  if(typeof p.v==='boolean'){if(role==='athlete')athleteConsent=p.v;else parentConsent=p.v;}
  return {active:true,allowed:role==='athlete'?athleteConsent:parentConsent,team_enabled:enabled,snapshot:revision,record_count:records.length,display_name:'架空選手 D',records};
 }throw Error('unknown demo operation');
};
function show(next){cleanup?.();role=next;session={};for(const b of document.querySelectorAll('[data-role]'))b.setAttribute('aria-pressed',String(b.dataset.role===role));cleanup=mountHistoricalRecordsV1(document.getElementById('demoHistorical'),{request:response,getSession:()=>session,getMemberships});}
for(const b of document.querySelectorAll('[data-role]'))b.onclick=()=>show(b.dataset.role);show(role);
