"""Improve the exact beta152 note gallery without changing image access or storage."""
from pathlib import Path
import hashlib,sys
root=Path(sys.argv[1]);p=root/'index.html';m=root/'note-images-edge-v1.js'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='e3f1b7b8a0f39094e17a683189be2ca1822cce40a94728a58f514739592be16b'
assert hashlib.sha256(m.read_bytes()).hexdigest()=='94c9b62938ce98c9a10456959be3c7fd43151dfd69414b7221cafbbc2d24dae0'
s=m.read_text()
def rep(old,new):
 global s
 assert s.count(old)==1,(old[:60],s.count(old));s=s.replace(old,new)
rep("      list.append(gallery,galleryStatus,more);let displayed=0;","""      gallery.className='note-gallery153';gallery.style.cssText='display:grid;grid-template-columns:repeat(2,minmax(0,1fr));align-items:start;gap:8px';
      const galleryTip=el('p','画像をタップすると大きく表示できます。');galleryTip.hidden=!data.length;
      list.append(galleryTip,gallery,galleryStatus,more);let displayed=0,expanded=null;""")
rep("""            img.style.cssText='display:block;max-width:100%;height:auto;border-radius:8px;margin:.5rem 0';img.loading='lazy';
            const figure=el('figure');figure.style.margin='0';figure.append(img);""","""            img.style.cssText='display:block;width:100%;height:100px;object-fit:contain;border-radius:6px;background:#fff';img.loading='lazy';
            const figure=el('figure');figure.style.cssText='margin:0;min-width:0';figure.dataset.noteGalleryImage=String(displayed+1);
            const number=displayed+1,open=el('button'),caption=el('span',number+'枚目・拡大');
            open.type='button';open.className='soft';open.style.cssText='display:block;width:100%;min-width:0;min-height:44px;padding:5px;text-align:center;white-space:normal';
            caption.style.cssText='display:block;padding:5px 0;overflow-wrap:anywhere;font-size:.85rem';
            open.append(img,caption);figure.append(open);
            const setExpanded=on=>{
              open.setAttribute('aria-expanded',String(on));
              open.setAttribute('aria-label','添付画像 '+number+' を'+(on?'閉じる':'拡大'));
              figure.style.gridColumn=on?'1 / -1':'';
              img.style.height=on?'auto':'100px';
              caption.textContent=number+'枚目・'+(on?'閉じる':'拡大');
            };
            setExpanded(false);
            const entry={setExpanded};
            open.onclick=()=>{
              if(!ok()||working||!figure.isConnected)return;
              const next=expanded!==entry;
              if(expanded)expanded.setExpanded(false);
              expanded=next?entry:null;setExpanded(next);
              if(next)figure.scrollIntoView({block:'nearest'});
            };""")
rep("const remove=el('button','この画像を取り下げる');remove.type='button';remove.className='soft';remove.style.minHeight='44px';","const remove=el('button','取り下げ');remove.type='button';remove.className='soft';remove.style.cssText='min-height:44px;width:100%;min-width:0;white-space:normal';")
rep("    const preview=el('div'),send=el('button','この画像を追加');","    const preview=el('div'),send=el('button','この画像を追加');preview.style.cssText='display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:5px';")
rep("img.style.cssText='width:30%;min-width:64px;max-width:120px;height:auto;margin:3px;vertical-align:top';","img.style.cssText='display:block;width:100%;height:74px;object-fit:contain;background:#fff;border:1px solid #eadce2;border-radius:6px';")
m.write_text(s);html=p.read_text();assert html.count('更新152）')==1;html=html.replace('更新152）','更新153）');p.write_text(html)
for f in [p,m]:print(f.name,hashlib.sha256(f.read_bytes()).hexdigest())
