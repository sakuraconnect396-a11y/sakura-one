// Synthetic-only adapters. No real DB, credentials, Storage or external calls.
import jpeg from 'jpeg-js';
import {createNoteImageServiceV1} from '../../drafts/note-image-service-15-v1.mjs';
import {createNoteImageJpegCodecV1} from '../../drafts/note-image-jpeg-codec-v1.mjs';
import {createNoteImageHttpHandlerV1} from '../../drafts/note-image-http-v1.mjs';
export const id=n=>'10000000-0000-0000-0000-'+String(n).padStart(12,'0');
export const ids={team:id(1),otherTeam:id(2),coach:id(3),athlete:id(4),parent:id(5),outside:id(6),all:id(11),athleteNote:id(12),parentNote:id(13)};
export function fixture(origin,{enabled=true}={}){
 const users=new Map([['fixture-coach',ids.coach],['fixture-athlete',ids.athlete],['fixture-parent',ids.parent],['fixture-outside',ids.outside]]);
 const auth={async verifyUser(token){return users.get(token);}};
 const notes=new Map([[ids.all,'all'],[ids.athleteNote,'athlete'],[ids.parentNote,'parent']]);
 const rows=new Map(),objects=new Map();let seq=100,blocked=false,rateDenied=false,denyAfter=false,putCount=0;
 const readAllowed=(actor,team,note)=>!blocked&&team===ids.team&&notes.has(note)&&(actor===ids.coach||actor===ids.athlete&&['all','athlete'].includes(notes.get(note))||actor===ids.parent&&['all','parent'].includes(notes.get(note)));
 const writable=(actor,team,note,revision)=>actor===ids.coach&&readAllowed(actor,team,note)&&(revision===undefined||revision===1);
 const meta=(r)=>({id:r.id,team_id:r.team,note_id:r.note,byte_size:r.size});
 const confirmed=(team,note)=>[...rows.values()].filter(r=>r.team===team&&r.note===note&&r.state==='ready');
 const db={
  async listAsUser({session,team,note}){if(!readAllowed(await auth.verifyUser(session),team,note))return null;return confirmed(team,note).map(meta);},
  async readAsUser({session,team,note,id}){if(!readAllowed(await auth.verifyUser(session),team,note))return null;const r=rows.get(id);return r?.team===team&&r.note===note&&r.state==='ready'?meta(r):null;},
  async reserve({actor,team,note,revision,size}){if(!writable(actor,team,note,revision)||confirmed(team,note).length>=15)throw Error('Denied');const imageId=id(seq++),path=team+'/'+note+'/'+imageId+'.jpg';rows.set(imageId,{id:imageId,team,note,size,path,state:'pending'});return {id:imageId,path,size};},
  async beginUpload({actor,id}){const r=rows.get(id);if(!r||!writable(actor,r.team,r.note)||r.state!=='pending')return false;r.state='claimed';return true;},
  async finalize({actor,id,version,sha256}){const r=rows.get(id);if(!r||!writable(actor,r.team,r.note)||r.state!=='claimed'||objects.get(r.path)?.version!==version)return false;r.state='ready';r.version=version;r.sha256=sha256;return true;},
  async object({team,note,id}){const r=rows.get(id);return r?.team===team&&r.note===note&&r.state==='ready'?{storage_path:r.path,object_version:r.version,byte_size:r.size,content_sha256:r.sha256}:null;},
  async withdraw({actor,team,note,revision,id}){const r=rows.get(id);if(!writable(actor,team,note,revision)||r?.team!==team||r.note!==note||r.state!=='ready')return false;r.state='withdrawn';return true;},
  async capacity({actor,team,note}){if(!writable(actor,team,note))throw Error('Denied');return {remaining:26214400-[...rows.values()].reduce((a,r)=>a+r.size,0),slots:15-confirmed(team,note).length,expiredHeld:0};}
 };
 const storage={
  async putNew({bucket,path,bytes,mime,upsert}){if(bucket!=='sakura-note-images-v1'||mime!=='image/jpeg'||upsert!==false||objects.has(path))throw Error('Bad storage operation');const version='fixture-'+(++putCount);objects.set(path,{bytes:bytes.slice(),version});return {version};},
  async readImmutable({bucket,path,version,maxBytes}){const o=objects.get(path);if(denyAfter)blocked=true;if(bucket!=='sakura-note-images-v1'||o?.version!==version||o.bytes.length>maxBytes)throw Error('Bad storage read');return o;}
 };
 const service=createNoteImageServiceV1({auth,db,storage,codec:createNoteImageJpegCodecV1(jpeg)});
 const handler=createNoteImageHttpHandlerV1({enabled,origin,service,verifyUser:auth.verifyUser,allowRequest:async()=>!rateDenied});
 return {handler,notes,rows,objects,setBlocked:x=>blocked=x,setRateDenied:x=>rateDenied=x,setDenyAfter:x=>denyAfter=x,puts:()=>putCount};
}
