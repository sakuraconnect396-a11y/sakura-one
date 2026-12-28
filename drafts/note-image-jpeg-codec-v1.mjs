// A bounded pure-JS JPEG codec adapter. The eventual trusted server must use
// a pinned, security-reviewed decoder (test fixture uses jpeg-js 0.4.4).
// Re-encode pixel data only; source EXIF, comments and names are discarded.
export function createNoteImageJpegCodecV1(jpeg){
 if(!jpeg||typeof jpeg.decode!=='function'||typeof jpeg.encode!=='function')throw Error('JPEG codec required');
 return {
  async decodeAndEncodeJPEG(bytes,{maxDimension,maxPixels,maxBytes}){
   if(!(bytes instanceof Uint8Array)||bytes.length<4||bytes.length>maxBytes)throw Error('Invalid bytes');
   const image=jpeg.decode(bytes,{useTArray:true,formatAsRGBA:true,tolerantDecoding:false,maxResolutionInMP:maxPixels/1000000,maxMemoryUsageInMB:48});
   if(!Number.isInteger(image.width)||!Number.isInteger(image.height)||image.width<1||image.height<1||
     Math.max(image.width,image.height)>maxDimension||image.width*image.height>maxPixels||
     !(image.data instanceof Uint8Array)||image.data.length!==image.width*image.height*4)throw Error('Image too large or corrupt');
   for(const quality of [85,70,50,35]){
    const encoded=jpeg.encode({width:image.width,height:image.height,data:image.data},quality).data;
    if(encoded instanceof Uint8Array&&encoded.length>0&&encoded.length<=maxBytes)return new Uint8Array(encoded);
   }
   throw Error('Image exceeds normalized byte limit');
  }
 };
}
