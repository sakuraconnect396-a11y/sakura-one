// Server-only preliminary signature gate; not a decoder or malware scanner.
// Do not finalize an upload solely on the basis of this check.
export function inspectAlbumBytes(bytes, expectedSize, expectedMime){
 if(!(bytes instanceof Uint8Array)||!Number.isSafeInteger(expectedSize)||expectedSize<1||expectedSize>20971520||bytes.length!==expectedSize) throw new Error('Invalid byte length');
 const match=(offset,signature)=>offset+signature.length<=bytes.length&&signature.every((v,i)=>bytes[offset+i]===v);
 const ascii=(offset,s)=>match(offset,Array.from(s,c=>c.charCodeAt(0)));
 let candidates=[];
 if(match(0,[255,216,255])&&match(bytes.length-2,[255,217])) candidates=['image/jpeg'];
 else if(match(0,[137,80,78,71,13,10,26,10])&&ascii(12,'IHDR')&&ascii(bytes.length-8,'IEND')) candidates=['image/png'];
 else if(ascii(0,'RIFF')&&ascii(8,'WEBP')&&bytes.length>=20&&new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength).getUint32(4,true)+8===bytes.length) candidates=['image/webp'];
 else if(bytes.length>=16&&ascii(4,'ftyp')){
  const size=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength).getUint32(0);
  if(size>=16&&size<=bytes.length&&size%4===0){
   const brand=String.fromCharCode(...bytes.subarray(8,12));
   if(['heic','heix','hevc','hevx'].includes(brand)) candidates=['image/heic','image/heif'];
   else if(['mif1','msf1'].includes(brand)) candidates=['image/heif'];
   else if(brand==='qt  ') candidates=['video/quicktime'];
   else if(['isom','iso2','mp41','mp42','avc1'].includes(brand)) candidates=['video/mp4'];
  }
 }
 if(!candidates.includes(expectedMime)) throw new Error('Media signature mismatch');
 return {mime:expectedMime,size:bytes.length,requiresDecode:true};
}
