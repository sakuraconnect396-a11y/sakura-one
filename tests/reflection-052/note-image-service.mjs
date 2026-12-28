import assert from 'node:assert/strict';
import jpeg from 'jpeg-js';
import {createNoteImageServiceV1} from '../../drafts/note-image-service-v1.mjs';
import {createNoteImageJpegCodecV1} from '../../drafts/note-image-jpeg-codec-v1.mjs';
const id=n=>'00000000-0000-0000-0000-'+String(n).padStart(12,'0');
const [coach,athlete,other,team,note,img]=[1,2,3,4,5,6].map(id);
const path=team+'/'+note+'/'+img+'.jpg';
const actualCodec=createNoteImageJpegCodecV1(jpeg);
let contentDigest,bytes,version='v1',denied=false,denyAfterRead=false,reserved=0,finalized=0,size=0,claimed=0,putCount=0,claimDenied=false,withdrawn=false;
const deps={
 auth:{async verifyUser(session){return session?.uid;}},
 db:{async reserve(r){if(r.actor!==coach||r.team!==team||r.note!==note||r.revision!==1)throw Error('Denied');reserved++;size=r.size;return {id:img,path,size};},
   async beginUpload(r){if(claimDenied||r.actor!==coach||r.id!==img)return false;claimed++;return true;},
   async withdraw(r){if(r.actor!==coach||r.team!==team||r.note!==note||r.id!==img||r.revision!==1)return false;withdrawn=true;return true;},
   async capacity(r){if(r.actor!==coach)throw Error('Denied');return {remaining:26214400-size,slots:withdrawn?3:2,expiredHeld:0};},
   async finalize(r){if(r.actor!==coach||r.id!==img||r.version!==version)return false;contentDigest=r.sha256;finalized++;return true;},
   async listAsUser({session,team:t,note:n}){if(denied||![coach,athlete].includes(session.uid)||t!==team||n!==note)return null;return withdrawn||!finalized?[]:[{team_id:team,note_id:note,id:img,byte_size:size}];},
   async readAsUser({session,team:t,note:n,id:i}){if(denied||withdrawn||![coach,athlete].includes(session.uid)||t!==team||n!==note||i!==img||!finalized)return null;return {team_id:team,note_id:note,id:img,byte_size:size};},
   async object(){return {storage_path:path,object_version:version,byte_size:size,content_sha256:contentDigest};}},
 storage:{async putNew({bucket,path:p,bytes:b,mime,upsert}){assert.equal(bucket,'sakura-note-images-v1');assert.equal(p,path);assert.equal(mime,'image/jpeg');assert.equal(upsert,false);putCount++;bytes=b.slice();return {version};},
   async readImmutable(r){assert.equal(r.maxBytes,size);assert.equal(r.version,version);if(denyAfterRead)denied=true;return {version,bytes};}},
 codec:actualCodec
};
const service=createNoteImageServiceV1(deps);
const raw=new Uint8Array(jpeg.encode({width:64,height:32,data:new Uint8Array(64*32*4).fill(220)},80).data);
const exif=new TextEncoder().encode('Exif\0\0SYNTHETIC_LOCATION');
const withMeta=new Uint8Array(raw.length+exif.length+4);withMeta.set(raw.slice(0,2));withMeta.set([255,225,0,exif.length+2],2);withMeta.set(exif,6);withMeta.set(raw.slice(2),6+exif.length);
const upload=bytes=>({team,note,revision:1,bytes});
await assert.rejects(service.upload({uid:coach},upload(new Uint8Array([255,216,255,217]))));assert.equal(reserved,0);
await assert.rejects(service.upload({uid:athlete},upload(raw)));assert.equal(reserved,0);
await assert.rejects(service.upload({uid:coach},{...upload(raw),revision:2}));assert.equal(reserved,0);
claimDenied=true;await assert.rejects(service.upload({uid:coach},upload(raw)));assert.equal(putCount,0);assert.equal(claimed,0);
claimDenied=false;assert.deepEqual(await service.upload({uid:coach},upload(withMeta)),{id:img});assert.equal(putCount,1);assert.equal(claimed,1);
assert.equal(finalized,1);assert(!Buffer.from(bytes).includes('SYNTHETIC_LOCATION'));
assert.equal(jpeg.decode(bytes).width,64);
assert.deepEqual(await service.list({uid:athlete},{team,note}),[{id:img,team,note,size}]);
await assert.rejects(service.list({uid:other},{team,note}));
const response=await service.download({uid:athlete},{team,note,id:img});assert.equal(response.headers.get('cache-control'),'private, no-store, max-age=0');assert.equal(response.headers.get('content-type'),'image/jpeg');assert.equal((await response.arrayBuffer()).byteLength,size);
await assert.rejects(service.download({uid:other},{team,note,id:img}));
await assert.rejects(service.download({}, {team,note,id:img}));
denyAfterRead=true;await assert.rejects(service.download({uid:athlete},{team,note,id:img}));
denyAfterRead=false;denied=false;
await assert.rejects(service.withdraw({uid:athlete},{team,note,revision:1,id:img}));
await assert.rejects(service.withdraw({uid:coach},{team,note,revision:2,id:img}));
await assert.rejects(service.capacity({uid:athlete},{team,note}));
assert.equal((await service.capacity({uid:coach},{team,note})).slots,2);
assert.equal(await service.withdraw({uid:coach},{team,note,revision:1,id:img}),true);
assert.equal((await service.capacity({uid:coach},{team,note})).slots,3);
assert.deepEqual(await service.list({uid:athlete},{team,note}),[]);
denied=true;await assert.rejects(service.list({uid:athlete},{team,note}));denied=false;
await assert.rejects(service.download({uid:coach},{team,note,id:img}));assert.equal(putCount,1);
console.log('PASS real JPEG decoder/encoder, source EXIF removed, corrupt image denied before reservation, coach-only upload, stale revision denial, authenticated no-store download, access rechecked after fetch, claim failure never writes, scoped withdrawal, capacity, denied list distinguished from accessible empty list.');
