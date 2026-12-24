/* Note image client. Only activated with an independently verified service.
   Browser normalization is not a substitute for trusted server validation. */
const NOTE_IMAGE_MAX=1048576, NOTE_IMAGE_COUNT=15;
async function normalizeNoteImageV1(file){
  if(!file || !Number.isSafeInteger(file.size)||file.size<12||file.size>12*NOTE_IMAGE_MAX)throw Error('画像は12MB以下を選んでください。');
  const bytes=new Uint8Array(await file.slice(0,16).arrayBuffer());
  const ascii=(start,s)=>[...s].every((c,i)=>bytes[start+i]===c.charCodeAt(0));
  const kind=bytes[0]===255&&bytes[1]===216&&bytes[2]===255?'image/jpeg':
    [137,80,78,71,13,10,26,10].every((v,i)=>bytes[i]===v)?'image/png':
    ascii(0,'RIFF')&&ascii(8,'WEBP')?'image/webp':
    ascii(4,'ftyp')&&['heic','heix','hevc','hevx'].some(x=>ascii(8,x))?'image/heic':
    ascii(4,'ftyp')&&['mif1','msf1'].some(x=>ascii(8,x))?'image/heif':null;
  if(!kind)throw Error('JPEG・PNG・WebP・HEICの画像を選んでください。');
  const url=URL.createObjectURL(new Blob([file],{type:kind}));
  try{
    const img=new Image();img.src=url;try{await img.decode();}catch{throw Error('この画像を端末で読み込めません。写真をJPEGにするかスクリーンショットを選んでください。');}
    if(!img.naturalWidth||!img.naturalHeight||img.naturalWidth*img.naturalHeight>24000000)throw Error('画像が大きすぎます。');
    const ratio=Math.min(1,1600/Math.max(img.naturalWidth,img.naturalHeight));
    const canvas=document.createElement('canvas');canvas.width=Math.max(1,Math.round(img.naturalWidth*ratio));canvas.height=Math.max(1,Math.round(img.naturalHeight*ratio));
    const ctx=canvas.getContext('2d',{alpha:false});ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.drawImage(img,0,0,canvas.width,canvas.height);
    let fallback=null;
    for(const quality of [.78,.65,.5,.35]){
      const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',quality));
      if(blob?.type==='image/jpeg'&&blob.size>0&&blob.size<=NOTE_IMAGE_MAX){fallback=blob;if(blob.size<=512*1024)return blob;}
    }
    if(fallback)return fallback;throw Error('画像を1MB以下にできませんでした。');
  }finally{URL.revokeObjectURL(url);}
}
function mountNoteImagesV1(root,{service,team,note,coach,valid}){
  const urls=new Set();let epoch=0,closed=false;
  const dispose=()=>{closed=true;epoch++;for(const url of urls)URL.revokeObjectURL(url);urls.clear();root.replaceChildren();};
  const el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n;};
  const status=el('p'), list=el('div'), toggle=el('button',coach?'画像を追加・確認':'画像を表示');
  toggle.type='button';toggle.className='soft';toggle.style.minHeight='44px';status.setAttribute('role','status');
  root.append(toggle,status,list);let rows=[],loaded=false,working=false,capacity=null;
  function revoke(){for(const url of urls)URL.revokeObjectURL(url);urls.clear();}
  async function load(reconcile=null){
    const turn=++epoch,ok=()=>!closed&&valid()&&turn===epoch;
    revoke();list.replaceChildren();loaded=false;rows=[];capacity=null;toggle.disabled=true;status.textContent='画像を確認しています…';
    try{
      const data=await service.list({team,note:note.id});
      if(!ok())return;
      if(!Array.isArray(data)||data.length>NOTE_IMAGE_COUNT||new Set(data.map(x=>x.id)).size!==data.length||
        data.some(x=>x.team!==team||x.note!==note.id||!x.id||!Number.isSafeInteger(x.size)||x.size<1||x.size>NOTE_IMAGE_MAX))throw Error('Unexpected image response');
      if(coach&&typeof service.capacity==='function'){
        const info=await service.capacity({team,note:note.id});
        if(!ok())return;
        if(!info||!Number.isSafeInteger(info.remaining)||info.remaining<0||info.remaining>26214400||
          !Number.isSafeInteger(info.slots)||info.slots<0||info.slots>15||!Number.isSafeInteger(info.expiredHeld)||info.expiredHeld<0)
          throw Error('Invalid capacity response');
        capacity=info;
      }
      const gallery=el('div'),more=el('button','次の画像を表示'),galleryStatus=el('p');more.type='button';more.className='soft';more.style.minHeight='44px';galleryStatus.setAttribute('role','status');
      list.append(gallery,galleryStatus,more);let displayed=0;
      async function nextImages(){
        if(!ok()||working||more.disabled)return;
        more.disabled=true;const end=Math.min(displayed+5,data.length);
        try{
          for(;displayed<end;displayed++){
            const row=data[displayed],blob=await service.download({team,note:note.id,id:row.id});
            if(!ok())return;
            if(!(blob instanceof Blob)||blob.type!=='image/jpeg'||blob.size!==row.size)throw Error('Invalid image response');
            const url=URL.createObjectURL(blob);urls.add(url);
            const img=el('img');img.src=url;img.alt=note.title+'の添付画像 '+(displayed+1);
            img.style.cssText='display:block;max-width:100%;height:auto;border-radius:8px;margin:.5rem 0';img.loading='lazy';
            const figure=el('figure');figure.style.margin='0';figure.append(img);
            if(coach&&typeof service.withdraw==='function'){
              const remove=el('button','この画像を取り下げる');remove.type='button';remove.className='soft';remove.style.minHeight='44px';
              remove.setAttribute('aria-label','添付画像 '+(displayed+1)+' を取り下げる');remove.onclick=()=>withdraw(row);figure.append(remove);
            }
            gallery.append(figure);
          }
          more.hidden=displayed===data.length;more.textContent='次の'+Math.min(5,data.length-displayed)+'枚を表示';
          galleryStatus.textContent=data.length>5?displayed+' / '+data.length+'枚表示':'';
        }catch(e){
          if(ok()){revoke();list.replaceChildren();loaded=false;status.textContent='画像を確認できません。通信や公開先を確認してから更新してください。';}
          throw e;
        }finally{if(ok())more.disabled=false;}
      }
      more.onclick=()=>nextImages().catch(()=>{});
      await nextImages();if(!ok())return;
      rows=data;loaded=true;
      status.textContent=data.length?data.length+'枚の画像':'画像はまだありません。';toggle.textContent='画像を更新';
      if(reconcile?.kind==='withdraw')status.textContent=data.some(x=>x.id===reconcile.id)?
        '画像はまだ公開されています。取り下げを確認できませんでした。必要ならもう一度操作してください。':
        '取り下げを確認しました。選手・保護者は更新後に再取得できません。';
      if(reconcile?.kind==='upload')status.textContent=data.some(x=>x.id===reconcile.id)?data.length+'枚の画像。追加した画像を確認しました。':'追加した画像を確認できません。もう一度画像を更新してください。';
      if(reconcile?.kind==='batch'){
        const confirmed=reconcile.ids.filter(id=>data.some(x=>x.id===id)).length;
        const extra=data.filter(x=>!reconcile.before.includes(x.id)&&!reconcile.ids.includes(x.id)).length;
        status.textContent=confirmed+' / '+reconcile.total+'枚の追加を確認しました。'+(reconcile.uncertain?' '+(confirmed+1)+'枚目の結果は未確定です。新しい画像 '+extra+' 枚を確認してから、必要な画像だけ選び直してください。未送信：'+Math.max(0,reconcile.total-reconcile.ids.length-1)+'枚。自動再送はしません。':'');
      }
      if(coach&&capacity){
        const available=el('p','あと'+capacity.slots+'枚追加できます。チームの利用可能容量：約'+Math.floor(capacity.remaining/1024)+'KB');
        if(capacity.expiredHeld)available.append(' 未完了の画像が容量に含まれています。');
        if(capacity.slots===0||capacity.remaining===0)available.append(' 追加できる容量・枚数の上限です。');
        list.append(available);
      }
      if(coach)showUpload();
    }catch(err){if(ok()){revoke();list.replaceChildren();status.textContent=reconcile?'画像の操作結果を確認できません。通信や公開先を確認し、画像を更新してください。':'画像を確認できません。通信や公開先を確認してから更新してください。';}}
    finally{if(ok())toggle.disabled=false;}
  }
  toggle.onclick=()=>{if(!closed&&valid()&&!working)load();};
  async function withdraw(row){
    if(closed||!valid()||working||!loaded||!rows.some(x=>x.id===row.id))return;
    if(!confirm('この画像を取り下げますか？ 選手・保護者は再取得できなくなります。すでに保存された画像は消去できません。'))return;
    working=true;const turn=++epoch;loaded=false;revoke();list.replaceChildren();toggle.disabled=true;
    status.textContent='画像を取り下げています…';
    // One mutation only. Even if its response is lost, reconcile by reading
    // the same image ID; never resubmit a withdrawal automatically.
    try{await service.withdraw({team,note:note.id,revision:note.revision,id:row.id});}
    catch{}
    finally{
      if(!closed&&valid()&&turn===epoch){working=false;await load({kind:'withdraw',id:row.id});}
      else working=false;
    }
  }
  function showUpload(){
    if(!loaded||rows.length>=NOTE_IMAGE_COUNT||!coach||
      (capacity&&(capacity.slots===0||capacity.remaining===0)))return;
    const label=el('label','画像を追加（最大15枚・1枚1MBに圧縮）'), input=el('input');
    input.type='file';input.multiple=true;input.accept='image/jpeg,image/png,image/webp,image/heic,image/heif,.heic,.heif';input.style.maxWidth='100%';
    const preview=el('div'),send=el('button','この画像を追加');send.type='button';send.disabled=true;send.className='soft';send.style.minHeight='44px';
    let blobs=[],previewURLs=[],choice=0;
    label.append(input);list.append(label,preview,send);
    function clearPreview(){for(const u of previewURLs){URL.revokeObjectURL(u);urls.delete(u);}previewURLs=[];preview.replaceChildren();}
    input.onchange=async()=>{
      const seq=++choice;blobs=[];send.disabled=true;clearPreview();
      const files=Array.from(input.files??[]);if(!files.length||!valid()||closed)return;
      const slots=Math.min(NOTE_IMAGE_COUNT-rows.length,capacity?.slots??NOTE_IMAGE_COUNT);
      if(files.length>slots){status.textContent='あと'+slots+'枚まで選べます。画像を選び直してください。';return;}
      const turn=epoch,prepared=[];let total=0;
      try{
        for(const [i,file] of files.entries()){
          if(closed||!valid()||turn!==epoch||seq!==choice)return;
          status.textContent=(i+1)+' / '+files.length+'枚を確認・圧縮しています…';
          const blob=await normalizeNoteImageV1(file);
          if(closed||!valid()||turn!==epoch||seq!==choice)return;
          total+=blob.size;if(capacity&&total>capacity.remaining)throw Error('画像を追加できる容量を超えています。枚数を減らして選んでください。');
          prepared.push(blob);
        }
        blobs=prepared;
        for(const [i,blob] of blobs.entries()){
          const url=URL.createObjectURL(blob);previewURLs.push(url);urls.add(url);
          const img=el('img');img.src=url;img.alt=blobs.length===1?'添付する画像の確認':'添付する画像 '+(i+1)+' の確認';img.style.cssText='width:30%;min-width:64px;max-width:120px;height:auto;margin:3px;vertical-align:top';
          preview.append(img);
        }
        status.textContent=blobs.length+'枚（約'+Math.ceil(total/1024)+'KB）を確認してください。位置情報などの元画像の付加情報は送信しません。';
        send.textContent=blobs.length===1?'この画像を追加':'選んだ'+blobs.length+'枚を追加';send.disabled=false;
      }catch(e){if(!closed&&valid()&&turn===epoch&&seq===choice){blobs=[];clearPreview();status.textContent=e.message||'画像を読み込めませんでした。';}}
    };
    send.onclick=async()=>{
      if(closed||!valid()||working||!blobs.length||send.disabled)return;
      if(!confirm('このノートの公開先に'+blobs.length+'枚の画像を共有しますか？'))return;
      working=true;send.disabled=true;input.disabled=true;toggle.disabled=true;
      const turn=epoch,selected=blobs.slice(),before=rows.map(x=>x.id),ids=[];let uncertain=false;
      try{
        for(const [i,blob] of selected.entries()){
          if(closed||!valid()||turn!==epoch)return;
          status.textContent=(i+1)+' / '+selected.length+'枚を追加しています…';
          try{
            const result=await service.upload({team,note:note.id,revision:note.revision,blob});
            if(closed||!valid()||turn!==epoch)return;
            if(!result||typeof result.id!=='string'||!result.id||before.includes(result.id)||ids.includes(result.id))throw Error('Invalid upload result');
            ids.push(result.id);
          }catch{uncertain=true;break;}
        }
        if(!closed&&valid()&&turn===epoch){
          working=false;
          if(selected.length===1&&uncertain){status.textContent='追加結果が確認できません。重複を防ぐため、画像を更新して結果を確認してください。';toggle.disabled=false;return;}
          await load(selected.length===1?{kind:'upload',id:ids[0]}:{kind:'batch',ids,before,total:selected.length,uncertain});
        }
      }finally{working=false;}
    };
  }
  return dispose;
}
