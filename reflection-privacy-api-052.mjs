import {normalizePrivacy} from './reflection-privacy-052.mjs';
export function createReflectionPrivacyApi(client){
 if(typeof client?.from!=='function')throw new Error('Invalid client');
 function scope(teamId,athleteId){if(typeof teamId!=='string'||!teamId.trim()||typeof athleteId!=='string'||!athleteId.trim())throw new Error('Invalid scope');}
 return {
 async load(teamId,athleteId){
 scope(teamId,athleteId);
 const {data,error}=await client.from('reflection_privacy_052').select('monthly,annual,competition,camp').eq('team_id',teamId).eq('athlete_id',athleteId).maybeSingle();
 if(error)throw new Error(error.message||'Privacy load failed');
 return normalizePrivacy(data??{});
 },
 async save(teamId,athleteId,settings){
 scope(teamId,athleteId);const values=normalizePrivacy(settings);
 const {data,error}=await client.from('reflection_privacy_052').upsert({team_id:teamId,athlete_id:athleteId,...values},{onConflict:'team_id,athlete_id'}).select('monthly,annual,competition,camp').single();
 if(error)throw new Error(error.message||'Privacy save failed');
 if(!data)throw new Error('Privacy save not confirmed');
 return normalizePrivacy(data);
 }
 };
}
