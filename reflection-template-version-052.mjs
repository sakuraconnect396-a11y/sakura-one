import {prepareTeamReflectionSettings} from './reflection-team-settings-052.mjs';
export function nextTemplateVersion({teamId,input,previous=null,expectedVersion}){
 if(typeof teamId!=='string'||!teamId.trim()||!Number.isSafeInteger(expectedVersion)||expectedVersion<0)throw new Error('Invalid version scope');
 const settings=prepareTeamReflectionSettings(input);
 if(previous&&(previous.teamId!==teamId||previous.period!==settings.period||!Number.isSafeInteger(previous.version)||previous.version<1))throw new Error('Invalid previous template');
 if((previous?.version??0)!==expectedVersion)throw new Error('Version conflict');
 if(expectedVersion===Number.MAX_SAFE_INTEGER)throw new Error('Version overflow');
 return {...settings,teamId,version:expectedVersion+1};
}
