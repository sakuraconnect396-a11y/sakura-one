"""Synthetic 15-image note gallery on mobile Linux WebKit. Start 15-image fixture first."""
from playwright.sync_api import sync_playwright
from beta153_note_gallery_browser import nonblocking,coach,member,batch,gallery
def direct_blob(b):
 p=b.new_page()
 p.goto('http://127.0.0.1:8765/')
 result=p.evaluate("""async()=>{
  const canvas=document.createElement('canvas');canvas.width=100;canvas.height=80;
  const ctx=canvas.getContext('2d');ctx.fillStyle='pink';ctx.fillRect(0,0,100,80);
  const jpeg=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg'));
  const team='10000000-0000-0000-0000-000000000001',note='10000000-0000-0000-0000-000000000011',base='/api/note-images-v1/';
  const upload=await fetch(base+'upload',{method:'POST',body:jpeg,headers:{'Authorization':'Bearer fixture-coach','Content-Type':'image/jpeg','X-Sakura-Team':team,'X-Sakura-Note':note,'X-Sakura-Revision':'1'}});
  const data=await upload.json();
  if(!upload.ok||!data?.id)return {upload:upload.status,size:jpeg.size};
  const remove=await fetch(base+'withdraw',{method:'POST',body:JSON.stringify({team,note,id:data.id,revision:1}),headers:{'Authorization':'Bearer fixture-coach','Content-Type':'application/json'}});
  return {upload:upload.status,size:jpeg.size,withdraw:remove.status,confirmed:await remove.json()};
 }""")
 assert result['upload']==200 and result['size']>3 and result['withdraw']==200 and result['confirmed'] is True,result
 p.close();print('PASS WebKit actual loopback JPEG Blob fetch and withdrawal',flush=True)
if __name__=='__main__':
 with sync_playwright() as pw:
  with pw.webkit.launch() as b:
   direct_blob(b);nonblocking(b);coach(b);member(b,'parent');member(b,'athlete');batch(b)
   for role in ('coach','athlete','parent'):gallery(b,role)
 print('PASS supplemental WebKit note audience and 15-image gallery')
