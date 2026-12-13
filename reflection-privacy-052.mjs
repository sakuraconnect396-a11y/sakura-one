export function normalizePrivacy(input={}){
 if(!input||typeof input!=='object'||Array.isArray(input))throw new Error('Invalid privacy settings');
 const keys=['monthly','annual','competition','camp'];
 for(const k of Object.keys(input))if(!keys.includes(k)||typeof input[k]!=='boolean')throw new Error('Invalid privacy setting');
 return Object.fromEntries(keys.map(k=>[k,input[k]===true]));
}
export function parentMayRead(actor,record,preference){
 return actor?.active===true&&actor.role==='parent'&&!!record?.teamId&&actor.teamId===record.teamId&&record.status==='submitted'&&Array.isArray(actor.linkedAthleteIds)&&actor.linkedAthleteIds.includes(record.athleteId)&&preference?.teamId===record.teamId&&preference.athleteId===record.athleteId&&normalizePrivacy(preference.settings)[record.period]===true;
}
