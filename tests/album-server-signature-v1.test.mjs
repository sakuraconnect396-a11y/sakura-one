import test from 'node:test';
import assert from 'node:assert/strict';
import {inspectAlbumBytes} from '../drafts/album-server-signature-v1.mjs';
const ascii=s=>Array.from(s,c=>c.charCodeAt(0));
const jpeg=Uint8Array.from([255,216,255,0,255,217]);
const png=Uint8Array.from([137,80,78,71,13,10,26,10,0,0,0,13,...ascii('IHDR'),0,0,0,0,...ascii('IEND'),0,0,0,0]);
const webp=Uint8Array.from([...ascii('RIFF'),12,0,0,0,...ascii('WEBP'),...ascii('VP8 '),0,0,0,0]);
const bmff=brand=>Uint8Array.from([0,0,0,16,...ascii('ftyp'),...ascii(brand),0,0,0,0]);
test('recognized signatures always require decoding',()=>{
 for(const [bytes,mime] of [[jpeg,'image/jpeg'],[png,'image/png'],[webp,'image/webp'],[bmff('heic'),'image/heic'],[bmff('mif1'),'image/heif'],[bmff('isom'),'video/mp4'],[bmff('qt  '),'video/quicktime']]){
 assert.deepEqual(inspectAlbumBytes(bytes,bytes.length,mime),{mime,size:bytes.length,requiresDecode:true});
 }
});
test('declared MIME cannot override actual signature',()=>assert.throws(()=>inspectAlbumBytes(jpeg,jpeg.length,'video/mp4'),/signature mismatch/));
test('reject text masquerading as photo',()=>assert.throws(()=>inspectAlbumBytes(new TextEncoder().encode('<html>'),6,'image/jpeg')));
test('reject invalid lengths and non-byte input',()=>{
 for(const n of [0,1,20971521,NaN]) assert.throws(()=>inspectAlbumBytes(jpeg,n,'image/jpeg'),/byte length/);
 assert.throws(()=>inspectAlbumBytes([255,216,255],3,'image/jpeg'));
});
test('reject truncated JPEG and malformed container lengths',()=>{
 for(const [b,m] of [[jpeg.slice(0,-1),'image/jpeg'],[webp.slice(0,-1),'image/webp'],[bmff('isom').slice(0,-1),'video/mp4']]) assert.throws(()=>inspectAlbumBytes(b,b.length,m));
});
test('reject unknown container brands',()=>assert.throws(()=>inspectAlbumBytes(bmff('xxxx'),16,'video/mp4')));
