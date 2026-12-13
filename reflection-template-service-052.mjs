import {nextTemplateVersion} from './reflection-template-version-052.mjs';
// Repository must authorize administrator and atomically compare latest version on append.
export function createTemplateService(repository){
 if(typeof repository?.latest!=='function'||typeof repository?.append!=='function')throw new Error('Invalid repository');
 return {async save({teamId,input,expectedVersion}){
 const previous=await repository.latest(teamId,input.period);
 const next=nextTemplateVersion({teamId,input,previous,expectedVersion});
 return repository.append(next,{expectedVersion});
 }};
}
