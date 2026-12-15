// GPX 1.0/1.1 and TCX v2 workouts; only the resulting diary fields leave this module.
const GPX_NAMESPACES=new Set(['http://www.topografix.com/GPX/1/0','http://www.topografix.com/GPX/1/1']);
const TCX_NAMESPACE='http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2';
const LIMIT=5*1024*1024;
const POINT_LIMIT=60000;
const GPX_BATCH=2048;
const ZIP_BATCH=256*1024;
const yieldToDiary=()=>new Promise(resolve=>setTimeout(resolve,0));
const RAD=Math.PI/180;
const shortDate=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo',year:'numeric',month:'2-digit',day:'2-digit'});
const localClock=new Intl.DateTimeFormat('ja-JP',{timeZone:'Asia/Tokyo',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
const timing=instant=>instant===null?{date:null,startTime:null}:{date:shortDate.format(instant),startTime:localClock.format(instant)};
class WatchImportError extends Error {}
const fail=message=>{throw new WatchImportError(message);};
const children=(node,name,ns)=>Array.from(node.children).filter(item=>item.localName===name&&item.namespaceURI===ns);
function instant(s){
 if(!/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)$/.test(s))return null;
 const ymd=s.slice(0,10), day=Date.parse(ymd+'T00:00:00Z');
 if(!Number.isFinite(day)||new Date(day).toISOString().slice(0,10)!==ymd)return null;
 const ms=Date.parse(s);
 return Number.isFinite(ms)?ms:null;
}
const coordinate=(v,max)=>v!==null&&/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)$/.test(v.trim())&&Math.abs(Number(v))<=max;
function meters(a,b){
 const x=Math.sin((b.lat-a.lat)*RAD/2)**2+Math.cos(a.lat*RAD)*Math.cos(b.lat*RAD)*Math.sin((b.lon-a.lon)*RAD/2)**2;
 return 12742000*Math.asin(Math.sqrt(Math.min(1,Math.max(0,x))));
}
// Files from some XML exporters are UTF-16. Detect BOM or initial XML
// signature without trusting the filename or an arbitrary encoding declaration.
export function decodeWorkoutXml(buffer){
 const bytes=buffer instanceof Uint8Array?buffer:new Uint8Array(buffer);
 const [a,b,c,d]=bytes.subarray(0,4);
 if(!bytes.length||bytes.length>LIMIT||(a===0xff&&b===0xfe&&c===0&&d===0)||(a===0&&b===0&&c===0xfe&&d===0xff))
  fail('GPX・TCXはUTF-8またはUTF-16で書き出したファイルを選んでください。');
 const encoding=(a===0xff&&b===0xfe)||(a===0x3c&&b===0&&c>0&&d===0)?'utf-16le'
  :(a===0xfe&&b===0xff)||(a===0&&b===0x3c&&c===0&&d>0)?'utf-16be':'utf-8';
 let xml;
 try{xml=new TextDecoder(encoding,{fatal:true}).decode(bytes);}
 catch{fail('GPX・TCXはUTF-8またはUTF-16で書き出したファイルを選んでください。');}
 const declared=xml.match(/^<\?xml\s+[^?]*?\bencoding\s*=\s*(['"])([^'"]+)\1/i)?.[2]?.toLowerCase();
 if(declared&&declared!==encoding&&!(declared==='utf-16'&&encoding!=='utf-8')&&!(declared==='us-ascii'&&encoding==='utf-8'&&!/[^\x00-\x7f]/.test(xml)))
  fail('ファイルの文字コードが一致しません。GPX・TCXを書き出し直してください。');
 return xml;
}
function parseWorkoutXml(xml,kind,Parser){
 if(typeof xml!=='string'||!xml.length||xml.length>LIMIT||/<!\s*(?:DOCTYPE|ENTITY)\b/i.test(xml))
  fail('この'+kind+'ファイルは読み込めません。');
 const doc=new Parser().parseFromString(xml,'application/xml');
 if(!doc.documentElement||doc.getElementsByTagNameNS('*','parsererror').length)
  fail(kind+'として読み込めません。ウォッチのアプリから書き出したファイルを選んでください。');
 return doc.documentElement;
}
// Some phone file providers do not preserve a usable extension. A
// manually enabled fallback still requires a known signature or XML root.
function detectWatchFormat(buffer){
 const bytes=new Uint8Array(buffer);
 if(bytes[0]===0x50&&bytes[1]===0x4b&&bytes[2]===3&&bytes[3]===4)return {kind:'zip'};
 if(bytes[8]===0x2e&&bytes[9]===0x46&&bytes[10]===0x49&&bytes[11]===0x54)return {kind:'fit'};
 try{
  const root=parseWorkoutXml(decodeWorkoutXml(bytes),'GPX・TCX',globalThis.DOMParser);
  if(root.localName==='gpx'&&GPX_NAMESPACES.has(root.namespaceURI))return {kind:'gpx',root};
  if(root.localName==='TrainingCenterDatabase'&&root.namespaceURI===TCX_NAMESPACE)return {kind:'tcx',root};
 }catch{}
 return null;
}
export function readGpxSummary(xml,Parser=globalThis.DOMParser){
 const steps=scanGpxRoot(parseWorkoutXml(xml,'GPX',Parser));
 for(;;){const step=steps.next();if(step.done)return step.value;}
}
function* scanGpxRoot(root){
 const ns=root.namespaceURI;
 if(root.localName!=='gpx'||!GPX_NAMESPACES.has(ns))
  fail('GPXとして読み込めません。ウォッチのアプリから書き出したファイルを選んでください。');
 const tracks=children(root,'trk',ns);
 if(tracks.length!==1)fail('1回の練習が入ったGPXファイルを選んでください。');
 let count=0, distance=0, elapsed=0, first=null, last=null, complete=true, ordered=true, edges=0;
 for(const seg of children(tracks[0],'trkseg',ns)){
  let prev=null;
  for(const p of children(seg,'trkpt',ns)){
   if(++count>POINT_LIMIT)fail('記録点が多すぎます。1回の練習に分けてください。');
   if(count%GPX_BATCH===0)yield;
   const lat=p.getAttribute('lat'),lon=p.getAttribute('lon');
   if(!coordinate(lat,90)||!coordinate(lon,180))fail('記録の座標に不正な値があります。');
   const t=instant(children(p,'time',ns)[0]?.textContent?.trim()??'');
   if(count===1)first=t;
   if(t===null)complete=false;
   else{
    if(last!==null&&t<last)ordered=false;
    last=t;
   }
   const point={lat:Number(lat),lon:Number(lon),t};
   if(prev){
    edges++;distance+=meters(prev,point);
    if(prev.t!==null&&t!==null&&t>=prev.t)elapsed+=t-prev.t;
   }
   prev=point;
  }
 }
 if(!edges||!Number.isFinite(distance)||distance>1000000)fail('距離を計算できる走行記録がありません。');
 const hasDuration=complete&&ordered&&elapsed>0;
 if(hasDuration&&elapsed>86400000)fail('24時間を超える記録は取り込めません。');
 // A gap later in the track does not erase the start, but makes the
 // total duration unknown. Never substitute a later point for the start.
 return Object.freeze({...timing(ordered?first:null),
  distanceKm:Math.round(distance)/1000,durationMinutes:hasDuration?Math.round(elapsed/60000):null,previewSeconds:hasDuration?elapsed/1000:null});
}
// Let the file picker and diary close events run between large-track batches.
async function readSelectedGpx(root,isCurrent){
 const steps=scanGpxRoot(root);
 for(;;){
  const step=steps.next();
  if(step.done)return step.value;
  await yieldToDiary();
  if(!isCurrent())return null;
 }
}
// Use the watch's lap totals, not the individual GPS points. Some exported
// indoor workouts have no GPS points at all.
export function readTcxSummary(xml,Parser=globalThis.DOMParser){
 return readTcxRoot(parseWorkoutXml(xml,'TCX',Parser));
}
function readTcxRoot(node){
 const ns=TCX_NAMESPACE;
 if(node.localName!=='TrainingCenterDatabase'||node.namespaceURI!==ns)
  fail('TCX v2として読み込めません。');
 const workouts=children(node,'Activities',ns).flatMap(group=>children(group,'Activity',ns));
 if(workouts.length!==1)fail('1回の練習が入ったTCXファイルを選んでください。');
 const activity=workouts[0];
 if(activity.getAttribute('Sport')==='Biking')fail('自転車の記録は取り込めません。');
 const laps=children(activity,'Lap',ns);
 if(!laps.length||laps.length>2000)fail('TCXのラップ記録を確認できません。');
 const amount=(lap,name)=>{
  const fields=children(lap,name,ns);
  const input=fields[0]?.textContent?.trim();
  const value=Number(input);
  if(fields.length!==1||!/^\+?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/.test(input)||!Number.isFinite(value))
   fail('TCXの距離または時間が確認できません。');
  return value;
 };
 const previewLaps=[];
 let distance=0, seconds=0, first=null, allStarts=true;
 for(const lap of laps){
  const meters=amount(lap,'DistanceMeters'),elapsed=amount(lap,'TotalTimeSeconds');
  distance+=meters;seconds+=elapsed;
  if(previewLaps.length<50)previewLaps.push(Object.freeze({meters,seconds:elapsed}));
  const time=instant(lap.getAttribute('StartTime')??'');
  if(time===null)allStarts=false;
  else if(first===null||time<first)first=time;
 }
 if(distance>1000000||seconds>86400)fail('このTCXは取り込める距離または時間の範囲を超えています。');
 const ids=children(activity,'Id',ns);
 const start=ids.length===1?instant(ids[0].textContent?.trim()??''):null;
 const recordedAt=start??(allStarts?first:null);
 return Object.freeze({...timing(recordedAt),
  distanceKm:Math.round(distance)/1000,durationMinutes:Math.round(seconds/60),previewSeconds:seconds,lapCount:laps.length,previewLaps:Object.freeze(previewLaps)});
}
// A single workout and optional empty parent folders; never extract to storage or process
// account exports, nested archives, ZIP64, or encrypted files.
export async function unwrapWatchZip(buffer,{isCurrent}={}){
 if(isCurrent&&!isCurrent())return null;
 const bytes=buffer instanceof Uint8Array?buffer:new Uint8Array(buffer);
 const rejected=()=>fail('GPX・TCX・FITのいずれかが1つだけ入った、5 MB以下のZIPを選んでください。');
 const broken=()=>fail('ZIPを読み込めません。端末で展開して、中のGPX・TCX・FITファイルを選んでください。');
 if(bytes.length<22||bytes.length>LIMIT)rejected();
 const v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
 const short=i=>v.getUint16(i,true), long=i=>v.getUint32(i,true);
 let end=bytes.length-22;
 const min=Math.max(0,end-65535);
 while(end>=min&&(long(end)!==0x06054b50||end+22+short(end+20)!==bytes.length))end--;
 if(end<min)broken();
 const count=short(end+10);
 if(short(end+4)||short(end+6)||short(end+8)!==count||count<1||count>8)rejected();
 const central=long(end+16), centralSize=long(end+12);
 if(central<30||centralSize<46||centralSize!==end-central)broken();
 const entries=[],names=new Set(),decoder=new TextDecoder();
 let workout=null, pointer=central;
 for(let i=0;i<count;i++){
  if(pointer+46>end||long(pointer)!==0x02014b50)broken();
  const flags=short(pointer+8), mode=short(pointer+10), crc=long(pointer+16), compressed=long(pointer+20), size=long(pointer+24);
  const nameSize=short(pointer+28), next=pointer+46+nameSize+short(pointer+30)+short(pointer+32);
  const local=long(pointer+42);
  if(!nameSize||next>end||short(pointer+34)||local+30>central)broken();
  if((flags&~0x080e)||(mode!==0&&mode!==8)||size>LIMIT||compressed>LIMIT)rejected();
  const nameBytes=bytes.subarray(pointer+46,pointer+46+nameSize);
  const name=decoder.decode(nameBytes), directory=name.endsWith('/');
  const parts=(directory?name.slice(0,-1):name).split('/');
  if(parts.length>8||names.has(name)||parts.some(part=>!part||part==='.'||part==='..'||/[\\:\x00-\x1f\x7f]/.test(part)))rejected();
  const entry={name,nameBytes,local,flags,mode,crc,compressed,size,directory,start:0,finish:0};
  names.add(name);entries.push(entry);
  if(directory){
   // Ignore only conventional empty, stored directory markers.
   if(mode!==0||compressed||size||crc||(flags&8))rejected();
  }else{
   const kind=/^.+\.(gpx|tcx|fit)$/i.exec(parts.at(-1))?.[1].toLowerCase();
   if(!kind||workout||!compressed||!size)rejected();
   workout={entry,kind};
  }
  pointer=next;
 }
 if(pointer!==end)broken();
 if(!workout||entries.some(e=>e.directory&&!workout.entry.name.startsWith(e.name)))rejected();
 entries.sort((a,b)=>a.local-b.local);
 if(entries[0].local!==0)broken();
 for(const [index,entry] of entries.entries()){
  const {local,flags,mode,crc,compressed,size,nameBytes}=entry;
  if(long(local)!==0x04034b50||short(local+6)!==flags||short(local+8)!==mode||short(local+26)!==nameBytes.length)broken();
  const start=local+30+nameBytes.length+short(local+28), finish=start+compressed, bound=entries[index+1]?.local??central;
  if(finish>bound||!nameBytes.every((value,i)=>value===bytes[local+30+i]))broken();
  if(flags&8){
   const gap=bound-finish, offset=gap===16?finish+4:finish;
   if((gap!==12&&gap!==16)||(gap===16&&long(finish)!==0x08074b50)||
      long(offset)!==crc||long(offset+4)!==compressed||long(offset+8)!==size)broken();
  }else if(finish!==bound||long(local+14)!==crc||long(local+18)!==compressed||long(local+22)!==size)broken();
  Object.assign(entry,{start,finish});
 }
 const {kind,entry:{mode,crc,compressed,size,start,finish}}=workout;
 const content=bytes.subarray(start,finish);
 let result;
 if(mode===0){
  if(compressed!==size)broken();
  result=content;
 }else{
  let reader;
  try{
   // Keep native decoder allocations bounded even on engines that buffer
   // a whole chunk of decoded output before returning to JavaScript.
   let cursor=0;
   const stream=new ReadableStream({pull(controller){
    const next=Math.min(content.byteLength,cursor+2048);
    controller.enqueue(content.subarray(cursor,next));
    cursor=next;
    if(cursor===content.byteLength)controller.close();
   }});
   reader=stream.pipeThrough(new DecompressionStream('deflate-raw')).getReader();
   result=new Uint8Array(size);
   let offset=0,lastYield=0;
   for(;;){
    const {value,done}=await reader.read();
    if(isCurrent&&!isCurrent()){
     await reader.cancel().catch(()=>{});
     return null;
    }
    if(done)break;
    if(value.byteLength>size-offset){await reader.cancel();broken();}
    result.set(value,offset);
    offset+=value.byteLength;
    if(isCurrent&&offset-lastYield>=ZIP_BATCH){
     lastYield=offset;
     await yieldToDiary();
     if(!isCurrent()){
      await reader.cancel().catch(()=>{});
      return null;
     }
    }
   }
   if(offset!==size)broken();
  }catch{broken();}
  finally{reader?.releaseLock();}
 }
 let check=0xffffffff;
 for(let i=0;i<result.length;i++){
  if(isCurrent&&i>0&&i%ZIP_BATCH===0){
   await yieldToDiary();
   if(!isCurrent())return null;
  }
  check^=result[i];
  for(let bit=0;bit<8;bit++)check=(check>>>1)^((check&1)?0xedb88320:0);
 }
 if(((check^0xffffffff)>>>0)!==crc)broken();
 return {bytes:result,kind};
}
let fitReaderPromise=null,fitReaderAttempt=0;
function loadFitReader(){
 if(!fitReaderPromise){
  const attempt=fitReaderAttempt++;
  fitReaderPromise=(attempt?import('./fit-raw-reader-051.mjs?retry='+attempt):import('./fit-raw-reader-051.mjs'))
   .catch(error=>{fitReaderPromise=null;throw error;});
 }
 return fitReaderPromise;
}
export async function readFitSummary(bytes){
 const {readFitMessages,readFitUnsignedField,fitTimestampToUnixMilliseconds}=await loadFitReader().catch(
  ()=>fail('FITの読み取りを準備できませんでした。通信が戻ったら、同じファイルを選び直してください。'));
 let messages;
 try{({messages}=readFitMessages(bytes,{maxInputBytes:LIMIT,messageNumbers:[0,18,19]}));}
 catch{fail('FITの形式やファイルの破損を確認してください。');}
 const files=messages.filter(row=>row.globalMessageNumber===0);
 const sessions=messages.filter(row=>row.globalMessageNumber===18);
 function value(row,num,type,size){
  const fields=row.fields.filter(field=>field.fieldNumber===num);
  if(fields.length>1)fail('FITの日付・距離・時間を確認できません。');
  try{return readFitUnsignedField(fields[0],type,size,row.littleEndian);}
  catch{fail('FITの日付・距離・時間を確認できません。');}
 }
 if(files.length!==1||value(files[0],0,0,1)!==4||sessions.length!==1)
  fail('1回の練習が入ったFITファイルを選んでください。');
 const session=sessions[0],sport=value(session,5,0,1);
 if(sport!==0&&sport!==1&&sport!==11)
  fail('この種目のFITは取り込めません。ランニングなどの記録を選んでください。');
 const start=value(session,2,6,4),millis=value(session,8,6,4),centimeters=value(session,9,6,4);
 if(start===undefined||start<0x10000000||millis===undefined||millis>86400000||(centimeters!==undefined&&centimeters>100000000))
  fail('FITの日付・距離・時間を確認できません。');
 // FIT session field 7 includes pauses; field 8 excludes them.
 // An optional second value is only for the preview, not a substitute.
 let elapsedSeconds;
 try{
  const elapsed=value(session,7,6,4);
  if(elapsed>millis&&elapsed<=86400000)elapsedSeconds=elapsed/1000;
 }catch{}
 // Lap messages (19) use the same timer and distance units as sessions.
 // Incomplete or excessive lap summaries do not invalidate the workout.
 const laps=messages.filter(row=>row.globalMessageNumber===19);
 let lapPreview={};
 if(centimeters!==undefined&&laps.length>=2&&laps.length<=2000){
  try{
   const previewLaps=[];
   let lapMillis=0,lapCentimeters=0;
   for(const lap of laps){
    const time=value(lap,8,6,4),distance=value(lap,9,6,4);
    if(time===undefined||time>millis||distance===undefined||distance>centimeters)throw new Error('Invalid lap');
    lapMillis+=time;lapCentimeters+=distance;
    if(previewLaps.length<50)previewLaps.push(Object.freeze({meters:distance/100,seconds:time/1000}));
   }
   // Individually valid laps can still overlap. Allow one encoded unit
   // per lap for rounding before suppressing the unreliable breakdown.
   if(lapMillis<=millis+laps.length&&lapCentimeters<=centimeters+laps.length)
    lapPreview={lapCount:laps.length,previewLaps:Object.freeze(previewLaps)};
  }catch{}
 }
 return Object.freeze({...timing(fitTimestampToUnixMilliseconds(start)),
  distanceKm:centimeters===undefined?null:Math.round(centimeters/100)/1000,durationMinutes:Math.round(millis/60000),previewSeconds:millis/1000,...(elapsedSeconds!==undefined?{elapsedSeconds}:{}),...lapPreview});
}
export async function watchDiaryId(bytes,team,athlete){
 // Without the local identifier we cannot safely check for existing saves.
 const subtle=globalThis.crypto?.subtle;
 if(typeof subtle?.digest!=='function')
  fail(globalThis.isSecureContext===false
   ?'この接続では保存済み記録の照合ができません。アプリのHTTPSアドレスを開き直してお試しください。'
   :'このブラウザでは保存済み記録の照合ができません。別のブラウザで開いてお試しください。');
 const digest=async data=>{
  try{return await subtle.digest('SHA-256',data);}
  catch{fail('照合の準備ができませんでした。ブラウザを開き直し、もう一度お試しください。');}
 };
 // Stable only within this athlete's team, and unrelated to their other files.
 const hash=await digest(bytes);
 const hex=byte=>byte.toString(16).padStart(2,'0');
 const scoped=new TextEncoder().encode(JSON.stringify(['sakura-watch-diary-v1',team,athlete,Array.from(new Uint8Array(hash),hex).join('')]));
 const uuid=new Uint8Array(await digest(scoped)).slice(0,16);
 uuid[6]=(uuid[6]&15)|128;uuid[8]=(uuid[8]&63)|128;
 return [uuid.slice(0,4),uuid.slice(4,6),uuid.slice(6,8),uuid.slice(8,10),uuid.slice(10)].map(piece=>Array.from(piece,hex).join('')).join('-');
}
// A hint only: on the same training date, accept rounding and slight
// differences between exports. Repeated similar workouts are still valid.
export function watchCandidateRange({date,distanceKm,durationMinutes,previewSeconds}){
 if(!/^\d{4}-\d{2}-\d{2}$/.test(date??'')||!Number.isFinite(distanceKm)||distanceKm<=0
   ||!Number.isInteger(durationMinutes)||durationMinutes<0||(durationMinutes===0&&!(previewSeconds>0)))return null;
 const spread=Math.min(0.3,Math.max(0.05,distanceKm*0.02));
 return {date,minDistance:Math.max(0.001,distanceKm-spread).toFixed(3),maxDistance:(distanceKm+spread).toFixed(3),
  minMinutes:Math.max(0,durationMinutes-1),maxMinutes:durationMinutes+1};
}
// Display only: the diary still stores its existing whole-minute duration.
export function watchPreviewDuration({durationMinutes,previewSeconds}){
 if(durationMinutes===null)return '時間は手入力';
 if(previewSeconds>0&&previewSeconds<60)
  return (previewSeconds<1?'1秒未満':'約'+Math.round(previewSeconds)+'秒')+'（日誌は分単位）';
 if(previewSeconds>=60&&Number.isFinite(previewSeconds)){
  const total=Math.round(previewSeconds), minutes=Math.floor(total/60), seconds=total%60;
  if(seconds)return (total===previewSeconds?'':'約')+minutes+'分'+String(seconds).padStart(2,'0')+'秒（日誌は'+durationMinutes+'分）';
 }
 return durationMinutes+'分';
}
export function watchPreviewPace({distanceKm,previewSeconds}){
 if(!Number.isFinite(distanceKm)||!Number.isFinite(previewSeconds)||distanceKm<=0||previewSeconds<=0)return null;
 const seconds=Math.round(previewSeconds/distanceKm);
 if(!Number.isSafeInteger(seconds)||seconds<1||seconds>=3600)return null;
 return Math.floor(seconds/60)+'分'+String(seconds%60).padStart(2,'0')+'秒/km';
}
// The app and the isolated, offline verifier use the same file parser.
export async function readWatchSelection(file,{allowUnknownName=false,isCurrent=()=>true}={}){
 if(file.size===0)fail('ファイルが空です。ウォッチのアプリから練習記録を書き出し直してください。');
 let kind=file.name.match(/\.(gpx|tcx|fit|zip)$/i)?.[1].toLowerCase();
 if((!kind&&!allowUnknownName)||file.size>LIMIT)
  fail('5 MB以下のGPX・TCX・FIT、または対応ファイルが1つだけ入ったZIPを選んでください。');
 let bytes;
 try{bytes=await file.arrayBuffer();}
 catch{fail('端末からファイルを読み出せませんでした。ダウンロードが終わってから、もう一度ファイルを選んでください。');}
 if(!isCurrent())return null;
 // File providers may add the wrong extension. Content detection is opt-in.
 // Reuse the detected XML root: parse a valid file only once, even in fallback mode.
 const detected=allowUnknownName?detectWatchFormat(bytes):null;
 if(detected)kind=detected.kind;
 if(!kind) fail('対応するGPS記録ではありません。GPX・TCX・FIT、または対応ファイルが1つ入ったZIPを選んでください。');
 if(kind==='zip'){
  const archive=await unwrapWatchZip(bytes,{isCurrent});
  if(!archive||!isCurrent())return null;
  ({bytes,kind}=archive);
 }
 const root=detected?.root;
 let result;
 if(kind==='gpx')result=await readSelectedGpx(root??parseWorkoutXml(decodeWorkoutXml(bytes),'GPX',globalThis.DOMParser),isCurrent);
 else if(kind==='fit')result=await readFitSummary(bytes);
 else result=root?readTcxRoot(root):readTcxSummary(decodeWorkoutXml(bytes));
 if(!result||!isCurrent())return null;
 // With neither measurement above zero the diary cannot attach this source.
 if(!(result.distanceKm>0)&&!(result.durationMinutes>0))
  fail('日誌に取り込める距離・時間がありません。ウォッチの記録を確認してください。');
 return {result,kind,bytes};
}
export function mountGpsFileImport(root,{date,distance,minutes,isCurrent,team,athlete,isDateEdited,wasSaved,findSimilar,onSource}){
 const doc=root.ownerDocument, file=doc.createElement('input'), label=doc.createElement('label');
 const message=doc.createElement('p'), apply=doc.createElement('button'), undo=doc.createElement('button'), help=doc.createElement('p');
 const retry=doc.createElement('button'), dateRetry=doc.createElement('button'), useWatchDate=doc.createElement('button'), dateNote=doc.createElement('p');
 const buttonText='日誌の入力欄に反映';
 const initialDate=date.value;
 const format=new Intl.NumberFormat('ja-JP',{maximumFractionDigits:3});
 let generation=0, summary=null, pending=null, application=null, appliedPreview='';
 const showAll=doc.createElement('input'), showAllLabel=doc.createElement('label');
 showAll.type='checkbox';showAllLabel.append(showAll,'ファイルが見つからない・開けない場合：すべての種類を表示');
 const formats='.gpx,.tcx,.fit,.zip,application/zip,application/gpx+xml,application/vnd.garmin.tcx+xml,application/vnd.ant.fit';
 file.type='file';file.accept=formats;file.setAttribute('aria-label','GPX・TCX・FITファイル');
 label.append('ウォッチのGPX・TCX・FIT記録を選ぶ（1ファイルだけ入ったZIPも可）',file);
 help.textContent='経路や元のファイルは送信しません。反映後に内容を確認し、「日誌を保存」を押してください。GPXの距離は経路からの概算、TCXとFITはウォッチの記録距離です。すでに保存した記録は重ねて登録しないでください。';
 message.setAttribute('role','status');apply.type='button';apply.textContent=buttonText;apply.disabled=true;
 undo.type='button';undo.textContent='取り込みを取り消す';undo.hidden=true;
 retry.type='button';retry.textContent='保存済み記録の照合を再試行';retry.hidden=true;
 showAll.onchange=()=>{if(showAll.checked)file.removeAttribute('accept');else file.accept=formats;};
 useWatchDate.type='button';useWatchDate.hidden=true;
 dateNote.hidden=true;dateNote.setAttribute('role','status');
 dateRetry.type='button';dateRetry.hidden=true;dateRetry.textContent='入力欄の日付の照合を再試行';
 const lapDetails=doc.createElement('details'), lapTitle=doc.createElement('summary'), lapList=doc.createElement('ol'), lapNotice=doc.createElement('p');
 lapDetails.hidden=true;lapDetails.append(lapTitle,lapList,lapNotice);
 root.append(label,showAllLabel,help,message,lapDetails,retry,dateNote,dateRetry,apply,useWatchDate,undo);
 function showLaps(result){
  lapDetails.open=false;lapDetails.hidden=!result||result.lapCount<2;lapList.replaceChildren();lapNotice.textContent='';
  if(lapDetails.hidden)return;
  lapTitle.textContent='ラップの内訳（'+result.lapCount+'区間）';
  for(const {meters,seconds} of result.previewLaps){
   const duration=Math.round(seconds);
   const row=doc.createElement('li');
   row.textContent=format.format(Math.round(meters*10)/10)+' m ／ '+Math.floor(duration/60)+'分'+String(duration%60).padStart(2,'0')+'秒';
   lapList.append(row);
  }
  const remainder=result.lapCount-result.previewLaps.length;
  lapNotice.textContent=(remainder?'最初の'+result.previewLaps.length+'区間のみ表示。':'')+'ラップの内訳は日誌には保存しません。';
 }
 const hasDateConflict=()=>Boolean(summary?.result.date&&date.value&&isDateEdited()&&date.value!==summary.result.date);
 function syncDateChoices(){
  const conflict=hasDateConflict(), missingWatchDate=Boolean(summary&&!summary.result.date);
  useWatchDate.hidden=!conflict;
  dateNote.hidden=!conflict&&!missingWatchDate;
  dateNote.textContent=conflict?'入力欄の日付 '+date.value+' と、ウォッチの日付 '+summary.result.date+' が異なります。反映する日付を選んでください。'
   :missingWatchDate?'ウォッチの日付が不明です。日誌の練習日を確認してください。':'';
  const prefix=summary?.similar?'別の練習として':summary?.unchecked?'履歴を確認したので':'';
  const alternate=(conflict||missingWatchDate)&&summary.alternate?.date===date.value?summary.alternate:null;
  if(alternate?.similar)dateNote.textContent+=' 入力欄の日付にも距離・時間が似た日誌があります。同じ練習なら反映しないでください。';
  if(alternate?.unchecked)dateNote.textContent+=' 入力欄の日付の照合に失敗しました。通信が戻ったら再試行するか、日誌の履歴を確認してください。';
  dateRetry.hidden=!alternate?.unchecked||Boolean(summary?.checking);
  apply.textContent=(conflict||missingWatchDate)?(alternate?.similar?'別の練習として入力欄の日付で反映'
   :alternate?.unchecked?'履歴を確認したので入力欄の日付で反映':conflict?prefix+'入力欄の日付で反映':buttonText)
   :summary?.similar?'別の練習として入力欄に反映':prefix+buttonText;
  useWatchDate.textContent=prefix+'ウォッチの日付で反映';
  useWatchDate.disabled=Boolean(summary?.checking);
 }
 date.addEventListener('input',syncDateChoices);
 date.addEventListener('change',syncDateChoices);
 async function checkSaved(preview,g){
   const {result,id,kind}=preview;
   if(!isCurrent()||g!==generation)return;
   retry.hidden=true;summary=null;apply.disabled=true;syncDateChoices();showLaps(null);
   message.textContent='保存済みの記録を照合中…';
   let found;
   try{found=await wasSaved(id);}
   catch{
    if(!isCurrent()||g!==generation)return;
    pending=preview;retry.hidden=false;retry.textContent='保存済み記録の照合を再試行';
    message.textContent='保存済みの記録を照合できませんでした。通信が戻ったら再試行できます。';
    return;
   }
   if(!isCurrent()||g!==generation)return;
   pending=null;
   if(found){message.textContent='このファイルは登録済みです。日誌の履歴を確認してください。';return;}
   let similar=false, unchecked=false;
   const range=watchCandidateRange(result);
   if(range){
    try{similar=await findSimilar(range);}catch{unchecked=true;}
    if(!isCurrent()||g!==generation)return;
   }
   if(unchecked){
    pending=preview;retry.hidden=false;retry.textContent='似た記録の照合を再試行';
   }
   const pace=watchPreviewPace(result);
   const values=[result.date?'練習日 '+result.date:'練習日は手入力',...(result.startTime?['開始 '+result.startTime+'（日本時間）']:[]),result.distanceKm===null?'距離は手入力':format.format(result.distanceKm)+' km',
    watchPreviewDuration(result)+(result.previewSeconds>=60?(kind==='gpx'?'（区間内の経過時間）':'（ウォッチの記録時間）'):'')].join(' ／ ');
   const elapsed=Math.round(result.elapsedSeconds??0);
   const elapsedLabel=elapsed>Math.round(result.previewSeconds??0)?' ／ 休憩込み '+Math.floor(elapsed/60)+'分'+String(elapsed%60).padStart(2,'0')+'秒':'';
   const previewLine=values+(pace?' ／ 平均ペース 約'+pace:'')+elapsedLabel;
   summary={result,id,similar,unchecked,previewLine};
   syncDateChoices();showLaps(result.lapCount?result:null);
   message.textContent=previewLine+(similar?'。同じ日の似た記録があります。同じ練習なら登録せず、日誌の履歴を確認してください。'
    :unchecked?'。似た記録との照合ができませんでした。通信が戻ってから再試行するか、日誌の履歴を確認してから反映してください。':'');
   apply.disabled=false;
 }
 retry.onclick=()=>{
  if(!pending||!isCurrent()||retry.hidden)return;
  void checkSaved(pending,generation);
 };
 file.onchange=async()=>{
  const g=++generation, picked=file.files?.[0];
  pending=null;summary=null;retry.hidden=true;apply.disabled=true;syncDateChoices();showLaps(null);message.textContent='';
  if(!picked)return;
  message.textContent='取り込む内容を確認中…';
  let parsed;
  try{
   const stillSelected=()=>g===generation&&isCurrent();
   const selected=await readWatchSelection(picked,{allowUnknownName:showAll.checked,isCurrent:stillSelected});
   if(!selected||!stillSelected())return;
   const {result,kind,bytes}=selected;
   parsed={result,id:await watchDiaryId(bytes,team,athlete),kind};
  }catch(e){
   if(isCurrent()&&g===generation)message.textContent=e instanceof WatchImportError?e.message:'ファイルを読み込めませんでした。';
   return;
  }finally{
   // Some file providers need the selection to remain attached while reading.
   if(g===generation)file.value='';
  }
  // The retry can hold only the aggregate values and scoped ID, not the file.
  void checkSaved(parsed,g);
 };
 async function checkInputDate(preview,range){
  preview.checking=true;apply.disabled=useWatchDate.disabled=true;dateRetry.hidden=true;
  dateNote.textContent='入力欄の日付に似た記録がないか確認中…';
  let similar=false,unchecked=false;
  try{similar=await findSimilar(range);}catch{unchecked=true;}
  if(summary!==preview||!isCurrent())return false;
  preview.checking=false;apply.disabled=false;
  preview.alternate={date:range.date,similar,unchecked};
  syncDateChoices();
  return date.value===range.date&&!similar&&!unchecked;
 }
 dateRetry.onclick=()=>{
  const preview=summary;
  if(!preview||!isCurrent()||preview.checking||dateRetry.hidden)return;
  const range=watchCandidateRange({...preview.result,date:date.value});
  if(range)void checkInputDate(preview,range);
 };
 async function applyPreview(watchDate){
  const preview=summary;
  if(!preview||!isCurrent()||preview.checking)return;
  const {result,id}=preview, filled=[];
  const chosenDate=date.value;
  const alternateRange=!watchDate&&(hasDateConflict()||!result.date)?watchCandidateRange({...result,date:chosenDate}):null;
  if(alternateRange&&preview.alternate?.date!==chosenDate){
   if(!await checkInputDate(preview,alternateRange))return;
  }
  // A day or a zero caused by rounding is not enough to identify a workout.
  const canUse=(field,value)=>value>0&&(!field.value||Number(field.value)===value);
  if(!canUse(distance,result.distanceKm)&&!canUse(minutes,result.durationMinutes)){
   message.textContent='ウォッチの距離・時間は取り込んでいません。距離か時間のうち、ウォッチで0より大きい項目の入力欄を空にして、もう一度押してください。';
   return;
  }
  let retained=false;
  for(const [field,value,replace] of [[date,result.date,watchDate||!isDateEdited()],[distance,result.distanceKm,false],[minutes,result.durationMinutes,false]]){
   if(value===null)continue;
   if(!field.value||replace){filled.push({field,before:field.value,applied:String(value)});field.value=String(value);}
   else if(field.value!==String(value))retained=true;
  }
  const matchesSource=(field,value)=>value>0&&Number(field.value)===value;
  const {distanceKm,durationMinutes,previewSeconds}=result;
  let reviewedDate=date.value;
  async function reviewDateBeforeSave(chosenDate){
   if(chosenDate===reviewedDate)return null;
   const range=watchCandidateRange({date:chosenDate,distanceKm,durationMinutes,previewSeconds});
   if(!range)return null;
   let warning=null;
   try{
    if(await findSimilar(range))warning='変更した日付に、距離・時間が似た日誌があります。';
   }catch{warning='変更した日付の重複を照合できませんでした。';}
   // A second save on this date confirms the athlete has reviewed the warning.
   reviewedDate=chosenDate;
   return warning;
  }
  application=filled;
  onSource(id,()=>matchesSource(distance,distanceKm)||matchesSource(minutes,durationMinutes),reviewDateBeforeSave);
  file.disabled=true;undo.hidden=false;
  appliedPreview=' ウォッチ記録：'+preview.previewLine;
  message.textContent=(retained?'反映しました。入力済みの値は変更していません。内容を確認して保存してください。':'反映しました。内容を確認して保存してください。')+appliedPreview;
  summary=null;pending=null;retry.hidden=true;apply.disabled=true;syncDateChoices();
 }
 apply.onclick=()=>applyPreview(false);
 useWatchDate.onclick=()=>{if(hasDateConflict())applyPreview(true);};
 function reset(saved=false){
  generation++;pending=null;summary=null;retry.hidden=true;file.value='';apply.disabled=true;syncDateChoices();
  if(saved||!application)showLaps(null);
  if(saved){
   // A date put in by this import belongs to the previous workout only.
   // Preserve the athlete's own date when they edited it after applying.
   const importedDate=application?.find(({field})=>field===date);
   if(importedDate&&date.value===importedDate.applied)date.value=importedDate.before||initialDate;
   application=null;appliedPreview='';onSource(null);file.disabled=false;undo.hidden=true;
  }
  message.textContent=application?'取り込み済みです。日誌から保存してください。'+appliedPreview:'';
 }
 undo.onclick=()=>{
  if(!isCurrent()||!application)return;
  for(const {field,before,applied} of application)if(field.value===applied)field.value=before;
  reset(true);message.textContent='取り込みを取り消しました。';
 };
 return reset;
}
