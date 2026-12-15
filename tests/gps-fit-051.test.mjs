import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {readWatchSelection,readFitSummary,watchDiaryId,watchCandidateRange,decodeWorkoutXml,unwrapWatchZip,watchPreviewPace,watchPreviewDuration} from '../gps-file-import-051.mjs';
const fixture=JSON.parse(readFileSync(new URL('./fixtures/watch_fit_051.json',import.meta.url),'utf8'));
const bytes=kind=>Buffer.from(fixture[kind],'base64');
test('synthetic FIT exposes only date, start time, distance and active time',async()=>{
 assert.deepEqual(await readFitSummary(bytes('run')),{date:'2026-12-12',startTime:'01:00',distanceKm:3.125,durationMinutes:15,previewSeconds:900});
});
test('FIT without a distance retains the timer without reporting zero kilometers',async()=>{
 for(const key of ['noDistance','unknownDistance']){
  const {result}=await readWatchSelection(new File([bytes(key)],'timer-only.fit'));
  assert.deepEqual(result,{date:'2026-12-12',startTime:'01:00',distanceKm:null,durationMinutes:15,previewSeconds:900});
  assert.equal(watchPreviewPace(result),null);
  assert.equal(watchCandidateRange(result),null);
 }
});
test('multi-session and cycling FIT are rejected',async()=>{
 await assert.rejects(readFitSummary(bytes('multi')),/1回の練習/);
 await assert.rejects(readFitSummary(bytes('cycling')),/この種目/);
});
test('bad checksum, truncation, and oversized input are rejected',async()=>{
 const corrupt=bytes('run');corrupt[corrupt.length-1]^=1;
 for(const file of [corrupt,bytes('run').subarray(0,-1),new Uint8Array(5*1024*1024+1)])
  await assert.rejects(readFitSummary(file),/形式やファイルの破損/);
});

test('the same watch file has a stable ID, scoped to the team and athlete',async()=>{
 const team='00000000-0000-0000-0000-000000000001', athlete='20000000-0000-0000-0000-000000000001';
 const data=bytes('run'), id=await watchDiaryId(data,team,athlete);
 // This synthetic ID is also used by the isolated concurrent Auth/REST test.
 assert.equal(id,'3a265926-96fa-8974-a2c3-4c7d2f0983c4');
 assert.equal(await watchDiaryId(bytes('run'),team,athlete),id);
 const otherTeam='00000000-0000-0000-0000-000000000002', otherAthlete='20000000-0000-0000-0000-000000000002';
 assert.equal(new Set(await Promise.all([watchDiaryId(data,otherTeam,athlete),watchDiaryId(data,team,otherAthlete),
  watchDiaryId(bytes('fixtureCentral'),team,athlete),watchDiaryId(data,team,athlete)])).size,4);
});
test('a local HTTP page does not import without a duplicate-check identifier',async context=>{
 context.mock.method(globalThis,'crypto',()=>({subtle:undefined}),{getter:true});
 const before=Object.getOwnPropertyDescriptor(globalThis,'isSecureContext');
 Object.defineProperty(globalThis,'isSecureContext',{value:false,configurable:true});
 try{
  await assert.rejects(watchDiaryId(bytes('run'),'team','athlete'),/HTTPSアドレス/);
 }finally{
  if(before)Object.defineProperty(globalThis,'isSecureContext',before);
  else delete globalThis.isSecureContext;
 }
});
test('similarity only compares a recorded day, positive distance and positive duration',()=>{
 assert.deepEqual(watchCandidateRange({date:'2026-12-12',distanceKm:5,durationMinutes:30}),
  {date:'2026-12-12',minDistance:'4.900',maxDistance:'5.100',minMinutes:29,maxMinutes:31});
 assert.equal(watchCandidateRange({date:null,distanceKm:5,durationMinutes:30}),null);
 assert.equal(watchCandidateRange({date:'2026-12-12',distanceKm:5,durationMinutes:null}),null);
});

test('watch XML supports UTF-8 and both UTF-16 byte orders',()=>{
 const xml=encoding=>'<?xml version="1.0" encoding="'+encoding+'"?><gpx>架空</gpx>';
 assert.equal(decodeWorkoutXml(Buffer.from(xml('UTF-8'))),xml('UTF-8'));
 const utf16=Buffer.from(xml('UTF-16'),'utf16le');
 assert.equal(decodeWorkoutXml(utf16),xml('UTF-16'));
 assert.equal(decodeWorkoutXml(Buffer.concat([Buffer.from([0xff,0xfe]),utf16])),xml('UTF-16'));
 const bigEndian=Buffer.from(utf16).swap16();
 assert.equal(decodeWorkoutXml(bigEndian),xml('UTF-16'));
 assert.equal(decodeWorkoutXml(Buffer.concat([Buffer.from([0xfe,0xff]),bigEndian])),xml('UTF-16'));
});
test('watch XML refuses broken, unsupported or contradictory encodings',()=>{
 for(const bytes of [Buffer.from([0xff,0xfe,0x3c]),Buffer.from([0xff,0xfe,0,0]),Buffer.from([0xff])])
  assert.throws(()=>decodeWorkoutXml(bytes),/UTF-8またはUTF-16/);
 for(const xml of ['<?xml version="1.0" encoding="utf-16"?><gpx/>',
   '<?xml version="1.0" encoding="Shift_JIS"?><gpx/>',
   '<?xml version="1.0" encoding="us-ascii"?><gpx>架空</gpx>'])
  assert.throws(()=>decodeWorkoutXml(Buffer.from(xml)),/文字コードが一致しません/);
});

test('ordinary ZIP with one FIT preserves the FIT values and duplicate identity',async()=>{
 for(const example of ['zipStored','zipDeflate']){
  const {bytes:unpacked,kind}=await unwrapWatchZip(bytes(example));
  assert.equal(kind,'fit');
  assert.deepEqual(Buffer.from(unpacked),bytes('run'));
  assert.deepEqual(await readFitSummary(unpacked),await readFitSummary(bytes('run')));
  assert.equal(await watchDiaryId(unpacked,'team','athlete'),await watchDiaryId(bytes('run'),'team','athlete'));
 }
});
test('a superseded ZIP import stops inside the inflate loop',async()=>{
 const archive=new File([bytes('zipDeflate')],'fictional.fit.zip');
 let reads=0;
 assert.equal(await readWatchSelection(archive,{isCurrent:()=>++reads<3}),null);
 assert.equal(reads,3);
 assert.equal((await readWatchSelection(archive)).result.distanceKm,3.125);
});
test('ambiguous ZIP entries and invalid ZIP data are rejected',async()=>{
 for(const example of ['zipMultiple','zipNonFit'])await assert.rejects(unwrapWatchZip(bytes(example)),/いずれかが1つ/);
 const damaged=bytes('zipStored');damaged[40]^=1;
 for(const example of [damaged,bytes('zipDeflate').subarray(0,-1)])
  await assert.rejects(unwrapWatchZip(example),/ZIPを読み込めません/);
});

test('preview pace uses recorded seconds instead of rounded diary minutes',()=>{
 assert.equal(watchPreviewPace({distanceKm:1,previewSeconds:299.7}),'5分00秒/km');
 assert.equal(watchPreviewPace({distanceKm:3.125,previewSeconds:900}),'4分48秒/km');
 assert.equal(watchPreviewPace({distanceKm:5,previewSeconds:null}),null);
 assert.equal(watchPreviewPace({distanceKm:0,previewSeconds:30}),null);
});

test('FIT shows complete lap timer and distance totals without changing the session',async()=>{
 const session=await readFitSummary(bytes('run'));
 const {lapCount,previewLaps,...summary}=await readFitSummary(bytes('twoLaps'));
 assert.equal(lapCount,2);
 assert.deepEqual(previewLaps,[{meters:1000,seconds:300},{meters:2125,seconds:600}]);
 assert.deepEqual(summary,session);
 assert.deepEqual(await readFitSummary(bytes('incompleteLaps')),session);
});

test('FIT ignores lap totals that exceed the workout but preserves rounding differences',async()=>{
 const session=await readFitSummary(bytes('run'));
 // Each lap is smaller than the session; only an aggregate check catches these.
 for(const kind of ['lapsTimeOverlap','lapsDistanceOverlap']){
  const {result}=await readWatchSelection(new File([bytes(kind)],'overlap.fit'));
  assert.deepEqual(result,session,kind);
 }
 const {lapCount,previewLaps,...summary}=await readFitSummary(bytes('lapsRounding'));
 assert.equal(lapCount,2);
 assert.deepEqual(previewLaps,[{meters:1000,seconds:300},{meters:2125.01,seconds:600.001}]);
 assert.deepEqual(summary,session);
});

test('short sprint previews keep seconds and compare against rounded diaries',()=>{
 const sprint={date:'2026-12-12',distanceKm:0.1,durationMinutes:0,previewSeconds:14.6};
 assert.equal(watchPreviewDuration(sprint),'約15秒（日誌は分単位）');
 assert.equal(watchPreviewDuration({...sprint,previewSeconds:0.8}),'1秒未満（日誌は分単位）');
 assert.deepEqual(watchCandidateRange(sprint),
  {date:'2026-12-12',minDistance:'0.050',maxDistance:'0.150',minMinutes:0,maxMinutes:1});
 assert.equal(watchCandidateRange({...sprint,previewSeconds:0}),null);
 assert.equal(watchCandidateRange({...sprint,durationMinutes:1,previewSeconds:31}).minMinutes,0);
});

test('watch preview shows seconds on longer workouts without changing diary minutes',()=>{
 assert.equal(watchPreviewDuration({durationMinutes:13,previewSeconds:754}),'12分34秒（日誌は13分）');
 assert.equal(watchPreviewDuration({durationMinutes:12,previewSeconds:724.4}),'約12分04秒（日誌は12分）');
 assert.equal(watchPreviewDuration({durationMinutes:12,previewSeconds:720}),'12分');
 assert.equal(watchPreviewDuration({durationMinutes:null,previewSeconds:null}),'時間は手入力');
});

test('FIT pause-inclusive duration is preview-only and invalid elapsed time is ignored',async()=>{
 const regular=await readFitSummary(bytes('run'));
 assert.deepEqual(await readFitSummary(bytes('withPauses')),{...regular,elapsedSeconds:1200});
 assert.deepEqual(await readFitSummary(bytes('badElapsed')),regular);
});

test('single GPX and TCX ZIP files retain format and exact uncompressed identity',async()=>{
 const archives=JSON.parse(readFileSync(new URL('./fixtures/watch_zip_xml_051.json',import.meta.url),'utf8'));
 for(const kind of ['gpx','tcx']){
  const {bytes,kind:format}=await unwrapWatchZip(Buffer.from(archives[kind],'base64'));
  const raw=readFileSync(new URL('./fixtures/watch_demo_051.'+kind,import.meta.url));
  assert.equal(format,kind);
  assert.deepEqual(Buffer.from(bytes),raw);
  assert.equal(await watchDiaryId(bytes,'team','athlete'),await watchDiaryId(raw,'team','athlete'));
 }
 const folder=await unwrapWatchZip(Buffer.from(archives.folder,'base64'));
 const flat=await unwrapWatchZip(Buffer.from(archives.gpx,'base64'));
 assert.equal(folder.kind,'gpx');
 assert.deepEqual(folder.bytes,flat.bytes);
 assert.equal(await watchDiaryId(folder.bytes,'team','athlete'),await watchDiaryId(flat.bytes,'team','athlete'));
 const markers=await unwrapWatchZip(Buffer.from(archives.folderMarkers,'base64'));
 assert.deepEqual(markers,flat);
 for(const unsupported of ['nested','invalidFolder','unrelatedFolder'])
  await assert.rejects(unwrapWatchZip(Buffer.from(archives[unsupported],'base64')),/いずれかが1つ/);
});

test('a superseded selection stops after bytes arrive, before XML parsing',async()=>{
 let active=true;
 const input={name:'old.gpx',size:10,arrayBuffer:async()=>{
  active=false;
  return new TextEncoder().encode('not a GPX').buffer;
 }};
 assert.equal(await readWatchSelection(input,{isCurrent:()=>active}),null);
});

test('opt-in content detection recognizes a FIT export with the wrong extension',async()=>{
 const body=bytes('run');
 const file={name:'workout.gpx',size:body.length,arrayBuffer:async()=>Uint8Array.from(body).buffer};
 const {result,kind,bytes:source}=await readWatchSelection(file,{allowUnknownName:true});
 assert.equal(kind,'fit');
 assert.equal(result.distanceKm,3.125);
 assert.deepEqual(Buffer.from(source),body);
});
