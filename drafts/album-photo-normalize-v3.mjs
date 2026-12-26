// Browser-only normalization, separate from authoritative server JPEG decode.
// No external conversion service; HEIC works only with the browser's decoder.
const MAX=1048576;
export async function normalizeAlbumPhotoV3(file,doc=document){
 const w=doc.defaultView;
 if(!(file instanceof w.Blob)||!Number.isSafeInteger(file.size)||file.size<12||file.size>12*MAX)throw Error('12MB以下の写真を選んでください。');
 const b=new Uint8Array(await file.slice(0,32).arrayBuffer());
 const ascii=(at,s)=>at+s.length<=b.length&&Array.from(s).every((c,i)=>b[at+i]===c.charCodeAt(0));
 let kind=b[0]===255&&b[1]===216&&b[2]===255?'image/jpeg':
 [137,80,78,71,13,10,26,10].every((x,i)=>b[i]===x)?'image/png':
 ascii(0,'RIFF')&&ascii(8,'WEBP')?'image/webp':null;
 if(!kind&&ascii(4,'ftyp')){
  const brand=String.fromCharCode(...b.slice(8,12));if(['heic','heix','hevc','hevx'].includes(brand))kind='image/heic';else if(['mif1','msf1'].includes(brand))kind='image/heif';
 }
 if(!kind)throw Error('写真の形式を確認してください。動画はまだ追加できません。');
 const url=w.URL.createObjectURL(new w.Blob([file],{type:kind}));
 try{
  const image=new w.Image();image.src=url;
  try{await image.decode()}catch{throw Error('この端末で表示できない画像です。JPEGまたはPNGでお試しください。')}
  const width=image.naturalWidth,height=image.naturalHeight;
  if(!width||!height||width*height>24000000)throw Error('画像が大きすぎます。');
  const scale=Math.min(1,1600/Math.max(width,height)),canvas=doc.createElement('canvas');
  canvas.width=Math.max(1,Math.round(width*scale));canvas.height=Math.max(1,Math.round(height*scale));
  const ctx=canvas.getContext('2d',{alpha:false});if(!ctx)throw Error('画像を圧縮できません。');
  ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);ctx.drawImage(image,0,0,canvas.width,canvas.height);
  for(const quality of [.85,.7,.5,.35]){
   const result=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',quality));
   if(result?.type==='image/jpeg'&&result.size>0&&result.size<=MAX)return result;
  }
  throw Error('画像を1MB以下にできませんでした。');
 }finally{w.URL.revokeObjectURL(url)}
}
