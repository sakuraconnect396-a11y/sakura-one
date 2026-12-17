import {createBetaChatMount} from './chat-beta-mount-v1.mjs';
export function mountBetaContactPanel(root,{request,getSession,getMemberships,getUserId=()=>null,betaEnabled=false}){
 root.replaceChildren();
 if(betaEnabled!==true)return ()=>{};
 const doc=root.ownerDocument,select=doc.createElement('select'),panel=doc.createElement('section');
 select.setAttribute('aria-label','チャットのチーム');
 const session=getSession();
 const memberships=getMemberships().filter(m=>m.teams?.id);
 for(const m of memberships){const option=doc.createElement('option');option.value=m.teams.id;option.textContent=m.teams.name;select.append(option);}
 const getScope=()=>{
  if(!session||getSession()!==session)return null;
  const m=getMemberships().find(m=>m.teams?.id===select.value);
  return m?{session,userId:getUserId(),team:m.teams.id,membership:JSON.stringify([m.teams.id,m.role,m.id??null])}:null;
 };
 const mount=createBetaChatMount(panel,{request,getScope,betaEnabled,checkCutover:true});
 root.append(select,panel);
 select.onchange=()=>mount.open();
 if(memberships.length)mount.open();
 return ()=>{select.onchange=null;mount.close();root.replaceChildren();};
}
