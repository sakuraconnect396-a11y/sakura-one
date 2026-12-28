import {createAlbumViewController} from './album-view-controller-v1.mjs';
// Isolated beta UI; trusted caller owns authentication and closes on scope changes.
export function mountAlbumView(root,{reader,remove,upload,active,team,album,canDelete=()=>false,canUpload=()=>false}){
 const doc=root.ownerDocument,win=doc.defaultView;
 let alive=true,url=null,items=[],busy=false,requiresRefresh=true;
 const el=(tag,label)=>{const n=doc.createElement(tag);if(label!==undefined)n.textContent=label;return n};
 const list=el('div'),preview=el('div'),status=el('p'),refresh=el('button','更新');
 const picker=el('input');picker.type='file';picker.accept='image/jpeg,image/png,image/webp,image/heic,image/heif,video/mp4,video/quicktime';
 picker.setAttribute('aria-label','写真・動画を追加');
 picker.onchange=()=>{const file=picker.files?.[0];picker.value='';if(file&&guard()&&!busy&&!requiresRefresh&&canUpload()===true&&win.confirm('このアルバムに写真・動画を追加しますか？'))controller.uploadItem(file)};
 status.setAttribute('role','status');refresh.type='button';
 function clearPreview(){preview.replaceChildren();if(url){win.URL.revokeObjectURL(url);url=null}}
 function valid(){return alive&&active()}
 function guard(){if(valid())return true;if(alive){clearPreview();root.replaceChildren()}return false}
 function render(){list.replaceChildren();for(const item of items){
  const row=el('article'),open=el('button',item.file_name||'写真・動画');open.type='button';open.disabled=busy||requiresRefresh;
  open.onclick=()=>{if(guard()&&list.contains(open)&&!busy&&!requiresRefresh)controller.preview(item.id)};
  row.append(open);
  if(canDelete(item)){const del=el('button','削除');del.type='button';del.disabled=busy||requiresRefresh;
   del.onclick=()=>{if(guard()&&list.contains(del)&&!busy&&!requiresRefresh&&canDelete(item)&&win.confirm('削除しますか？'))controller.deleteItem(item.id,true)};row.append(del)}
  list.append(row)
 }refresh.disabled=busy;picker.hidden=canUpload()!==true;picker.disabled=busy||requiresRefresh||picker.hidden}
 const controller=createAlbumViewController({reader,remove:(t,a,id)=>{const item=items.find(x=>x.id===id);if(!item||canDelete(item)!==true||typeof remove!=='function')throw Error('Deletion not permitted');return remove(t,a,id,item)},upload,active:valid,publish(p){
  if(!guard())return;
  if('busy' in p)busy=p.busy;
  if('items' in p){items=p.items;requiresRefresh=p.ready!==true}
  if('preview' in p){clearPreview();if(p.preview){
   const type=p.preview.type;
   if(['image/jpeg','image/png','image/webp','image/heic','image/heif','video/mp4','video/quicktime'].includes(type)){
    url=win.URL.createObjectURL(p.preview);const media=el(type.startsWith('video/')?'video':'img');
    if(type.startsWith('video/'))media.controls=true;else media.alt='アルバム写真';
    media.src=url;preview.append(media);
   }else status.textContent='表示できないファイル形式です。';
  }}
  if(p.error){requiresRefresh=true;status.textContent='操作結果を確認できません。更新して最新の一覧を確認してください。';}
  render();
 }});
 refresh.onclick=()=>{if(guard()&&!busy){status.textContent='';controller.open(team,album)}};
 root.replaceChildren(refresh,status,list,preview);if(typeof upload==='function')root.insertBefore(picker,list);controller.open(team,album);
 return ()=>{if(!alive)return;alive=false;clearPreview();controller.clear();root.replaceChildren()};
}
