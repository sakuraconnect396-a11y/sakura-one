// Candidate integration boundary; no local album fallback. Actual beta must
// supply verified endpoint, membership set and session lifecycle.
import {createAlbumPhotoClientV3} from './album-photo-client-v3.mjs';
import {mountAlbumPhotoGalleryV3} from './album-photo-gallery-v3.mjs';
import {normalizeAlbumPhotoV3} from './album-photo-normalize-v3.mjs';
const uuid=x=>typeof x==='string'&&/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(x);
export function mountAlbumPhotoHubV3(root,{enabled=false,origin,publicKey,getToken,getIdentity,getMemberships,initialTeam,pendingCreates=new Map(),fetcher=fetch}){
 if(enabled!==true||typeof getIdentity!=='function'||typeof getMemberships!=='function'||typeof getToken!=='function')throw Error('Album not connected');
 const identity=getIdentity();if(!identity)throw Error('Authentication needed');
 const d=root.ownerDocument,w=d.defaultView,el=(tag,label)=>{const x=d.createElement(tag);if(label!==undefined)x.textContent=label;return x};
 const active=()=>alive&&getIdentity()===identity;
 let alive=true,generation=0,disposeGallery=null,selectedTeam=null,selectedAlbum=null,busy=false,client=null,manage=false,albums=[];
 const title=el('h2','チームアルバム'),teamPick=el('select'),albumPick=el('select'),status=el('p'),gallery=el('section'),reload=el('button','更新'),createBox=el('details'),createTitle=el('summary','新しいアルバムを作る'),form=el('form'),name=el('input'),submit=el('button','アルバムを作成');
 const pendingBox=el('div'),pendingText=el('p'),retryCreate=el('button','同じ内容で再試行');retryCreate.type='button';pendingBox.append(pendingText,retryCreate);pendingBox.hidden=true;
 const teamLabel=el('label','チーム'),albumLabel=el('label','アルバム'),nameLabel=el('label','アルバム名（大会・合宿など）');
 teamPick.setAttribute('aria-label','チーム');albumPick.setAttribute('aria-label','アルバム');teamLabel.append(teamPick);albumLabel.append(albumPick);nameLabel.append(name);form.append(nameLabel,submit);createBox.append(createTitle,form);
 reload.type='button';submit.type='submit';name.required=true;name.maxLength=80;status.setAttribute('role','status');status.setAttribute('aria-live','polite');name.autocomplete='off';
 for(const x of [reload,submit,teamPick,albumPick,createTitle])x.style.minHeight='44px';
 function memberships(){
  const result=new Map();
  for(const m of getMemberships()??[]){if(!uuid(m?.teams?.id)||typeof m.teams.name!=='string'||!['coach','athlete','parent'].includes(m.role))continue;
   const old=result.get(m.teams.id);if(!old||m.role==='coach')result.set(m.teams.id,{id:m.teams.id,name:m.teams.name,role:m.role});
  }return result;
 }
 function clearGallery(){disposeGallery?.();disposeGallery=null;gallery.replaceChildren()}
 function clearPage(){clearGallery();client=null;manage=false;albums=[];albumPick.replaceChildren();albumLabel.hidden=true;createBox.hidden=true;createBox.open=false;name.value='';}
 function check(turn,team){if(!active()){clearPage();root.replaceChildren();return false}return generation===turn&&selectedTeam===team&&memberships().has(team)}
 function controls(){
  const pending=pendingCreates.get(selectedTeam);
  teamPick.disabled=busy;albumPick.disabled=busy||albums.length===0;reload.disabled=busy;submit.disabled=busy||!manage||!!pending;createBox.hidden=!manage||!!pending;
  pendingBox.hidden=!pending||!manage;retryCreate.disabled=busy||!manage;retryCreate.hidden=!pending||!!pending.id;
  pendingText.textContent=pending?'前回のアルバム「'+pending.title+'」の作成結果を確認してください。'+(pending.id?'更新して確認してください。':'同じ内容で再試行できます。'):'';
 }
 function fillTeams(preferred){const choices=memberships();teamPick.replaceChildren();for(const x of choices.values())teamPick.append(new w.Option(x.name,x.id));teamLabel.hidden=choices.size===0;
  teamPick.value=choices.has(preferred)?preferred:choices.keys().next().value??'';return teamPick.value;
 }
 function openGallery(turn,team,al){
  clearGallery();if(!check(turn,team)||!albums.some(x=>x.id===al))return;selectedAlbum=al;
  const localClient=client;
  disposeGallery=mountAlbumPhotoGalleryV3(gallery,{team,album:al,identity,getIdentity:()=>check(turn,team)&&selectedAlbum===al?identity:null,transport:localClient,canManage:()=>check(turn,team)&&manage&&memberships().get(team)?.role==='coach',preparePhoto:normalizeAlbumPhotoV3});
 }
 async function load(preferred=null,requestedAlbum=null){
  const turn=++generation;busy=true;clearPage();selectedTeam=fillTeams(preferred);selectedAlbum=null;
  const team=selectedTeam;controls();
  if(!team){status.textContent='参加中のチームがありません。';busy=false;controls();return}
  status.textContent='アルバムを確認中…';
  try{
   const transport=createAlbumPhotoClientV3({origin,publicKey,getToken,active:()=>check(turn,team),writeEnabled:memberships().get(team)?.role==='coach',fetcher});
   const ready=await transport.ready(team);if(!check(turn,team))return;
   const result=await transport.albums(team);if(!check(turn,team))return;
   client=transport;manage=ready.canManage===true&&memberships().get(team)?.role==='coach';albums=result;
   for(const row of result)albumPick.append(new w.Option(row.title,row.id));
   const pending=pendingCreates.get(team);
   if(pending?.id){
    requestedAlbum=pending.id;
    if(!result.some(r=>r.id===pending.id&&r.title===pending.title)){
     busy=false;controls();status.textContent='作成結果を確認できません。再作成せずに更新してください。';return;
    }
    pendingCreates.delete(team);
   }
   albumLabel.hidden=!result.length;albumPick.value=result.some(r=>r.id===requestedAlbum)?requestedAlbum:result[0]?.id??'';
   busy=false;controls();
   status.textContent=result.length?'':'アルバムはまだありません。';
   if(requestedAlbum&&!result.some(r=>r.id===requestedAlbum)){
    if(!pendingCreates.has(team))manage=false;
    controls();status.textContent='作成結果を確認できません。再作成せずに更新してください。';return
   }
   if(albumPick.value)openGallery(turn,team,albumPick.value);
  }catch{if(check(turn,team)){clearPage();busy=false;controls();status.textContent='アルバムを確認できません。通信や所属を確認して更新してください。'}}
 }
 teamPick.onchange=()=>{if(active()&&!busy)load(teamPick.value)};
 albumPick.onchange=()=>{if(active()&&!busy)openGallery(generation,selectedTeam,albumPick.value)};
 reload.onclick=()=>{if(active()&&!busy)load(selectedTeam,selectedAlbum)};
 async function createPending(intent){
  if(!active()||busy||!manage||memberships().get(selectedTeam)?.role!=='coach'||pendingCreates.get(selectedTeam)!==intent)return;
  const turn=generation,team=selectedTeam;busy=true;controls();status.textContent='アルバムを作成中…';
  try{
   const result=await client.create({team,title:intent.title,requestId:intent.requestId});
   if(!check(turn,team)||pendingCreates.get(team)!==intent)return;
   intent.id=result.id;
   await load(team,result.id);
  }catch{if(check(turn,team)){clearPage();busy=false;controls();status.textContent='作成結果を確認できません。再作成せず、更新してください。'}}
 }
 form.onsubmit=async e=>{
  e.preventDefault();if(!active()||busy||!manage||memberships().get(selectedTeam)?.role!=='coach'||pendingCreates.has(selectedTeam))return;
  const value=name.value.trim();if(!value||value.length>80)return;
  const intent={title:value,requestId:w.crypto.randomUUID(),id:null};
  pendingCreates.set(selectedTeam,intent);await createPending(intent);
 };
 retryCreate.onclick=()=>{const intent=pendingCreates.get(selectedTeam);if(intent&&!intent.id)void createPending(intent)};
 function visibility(){if(d.hidden){generation++;clearPage();busy=false;controls()}else if(active())load(selectedTeam,selectedAlbum)}
 d.addEventListener('visibilitychange',visibility);
 root.replaceChildren(title,teamLabel,reload,status,albumLabel,createBox,pendingBox,gallery);load(initialTeam);
 return ()=>{if(!alive)return;alive=false;generation++;d.removeEventListener('visibilitychange',visibility);clearPage();root.replaceChildren()};
}
