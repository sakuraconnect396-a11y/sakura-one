import {createReflectionPrivacyApi} from './reflection-privacy-api-052.mjs';
import {mountReflectionPrivacy} from './reflection-privacy-view-052.mjs';
export async function openReflectionPrivacy(root,{client,actor}){
 if(actor?.role!=='athlete'||actor.active!==true||!actor.teamId||!actor.athleteId)throw new Error('Access denied');
 const api=createReflectionPrivacyApi(client);
 const {teamId,athleteId}=actor;
 const initial=await api.load(teamId,athleteId);
 return mountReflectionPrivacy(root,{initial,onSave:settings=>api.save(teamId,athleteId,settings)});
}
