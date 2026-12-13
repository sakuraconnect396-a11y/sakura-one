import {createReflectionDbAdapter} from './reflection-db-adapter-052.mjs';
import {createReflectionService} from './reflection-service-052.mjs';
import {createReflectionActions} from './reflection-actions-052.mjs';
import {createTeamReflectionSettingsApi} from './reflection-team-settings-052.mjs';
import {createReflectionEditor} from './reflection-editor-052.mjs';
export function createReflectionModule(client){
 const service=createReflectionService(createReflectionDbAdapter(client));
 return Object.freeze({service,actions:createReflectionActions(client),settings:createTeamReflectionSettingsApi(client),editor:options=>createReflectionEditor({...options,service})});
}
