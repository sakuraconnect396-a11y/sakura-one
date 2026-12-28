"""Create a synthetic loopback-only package from verified beta105/106 candidates.
No real API keys or addresses in the entrypoint, no deploy, no DB/Storage calls.
"""
import argparse,hashlib,re,shutil
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('source',type=Path);p.add_argument('output',type=Path)
p.add_argument('--strict-only',action='store_true',help='Offline candidate for audience cutover, no image service')
args=p.parse_args();src=args.source.resolve();out=args.output.resolve();root=Path(__file__).resolve().parents[1]
def h(x):return hashlib.sha256(x.read_bytes()).hexdigest()
variants={'a7c7583d924cd9d8cf885bee5b4ca0c5c783d49e3b7a9fcb16624e649db75e3d','7756b310a0076a9599c4eb3103a91d157b5d7be54dc80c17e3cc1743259ab27f','7bc71bbd0ba89ae0b3d0e8c08d4ef546a29eb72db60f5b5bae7862251131c128','682dd79d9d4e3dfdbdf59a1338495ff7e3b2cdba76a192f62dd728169373ffdc'}
variants.update({'e8757b20ba254373a25df2bc71176287b0ffc09478249795615c3646cb10ec74', 'd5c8847d82c6c20686fdc8d593aab56a8319c5ca325c9fd0a6c32079deaf68dc', 'b98712ab48b4b4c853dc9a8525c68cfff622980e8a4b3053b7fd3b5b9e7587e3', '64214654103838d04bb700d94cabd1f2c4f2b1d0e8745bb598ee625b716bbcdc'})
if out.exists() or out==src or src in out.parents:raise SystemExit('Use a new offline directory')
if h(src/'index.html') not in variants:raise SystemExit('Unknown source index')
if h(src/'team-notes-052.js') not in {'356799a5de2ff1f6fa311517de6c7b8c782178e36126fcb724f619419ea4e71c','b21edf8a1fd8ae91636ff0fe5b909c01eed2ddf625e44b9b9d743a9fb42ce483'}:raise SystemExit('Unknown note source')
if h(root/'team-notes-052.js')!='7d2b9e45388b09f5b2825543958ddbd91e90a7b30cc9ad180fa41d5c89ec232f':raise SystemExit('Source module changed')
shutil.copytree(src,out);shutil.copy2(root/'team-notes-052.js',out/'team-notes-052.js')
s=(out/'index.html').read_text()
def replace(old,new):
 global s
 if s.count(old)!=1:raise SystemExit('Unexpected source anchor: '+old[:60])
 s=s.replace(old,new)
old="createTeamNotes052($('teamNotes052'),request)"
if args.strict_only:
 replace(old,"createTeamNotes052($('teamNotes052'),request,null,{requireAudience:true})")
else:
 replace(old,"createTeamNotes052($('teamNotes052'),request,createNoteImageHttpClientV1({origin:location.origin,getSession:()=>token}),{requireAudience:true})")
 replace('<script src="./team-notes-052.js"></script>','<script src="./note-images-v1.js"></script><script src="./note-image-http-client-v1.js"></script><script src="./team-notes-052.js"></script>')
 origin='http://127.0.0.1:8765'
 oldorigin='https://sakura-one-beta.sproutingchicory65.chatgpt.site'
 if oldorigin not in s:raise SystemExit('Missing origin gate')
 s=s.replace(oldorigin,origin)
 s,n=re.subn(r"^const base='https://[a-z0-9]+\.supabase\.co';$",f"const base='{origin}/fixture-supabase';",s,flags=re.M)
 if n!=1:raise SystemExit('Unexpected API base')
 s,n=re.subn(r"^const key='[^']+';$","const key='synthetic-key-not-valid';",s,flags=re.M)
 if n!=1:raise SystemExit('Unexpected API key')
 # Replace existing strict CSP and all remote project URL literals. Keep
 # unrelated synthetic-only rehearsal conditions false.
 s,n=re.subn(r'<meta http-equiv="Content-Security-Policy" content="[^"]+">',"<meta http-equiv=\"Content-Security-Policy\" content=\"connect-src 'self'; form-action 'none'; object-src 'none'\">",s,flags=re.I)
 if n!=1:raise SystemExit('Unexpected CSP')
 s=re.sub(r'https://(?!ffffffffffffffffffff)[a-z0-9]{20}\.supabase\.co',origin+'/fixture-supabase',s)
 s=s.replace('https://ffffffffffffffffffff.supabase.co','http://127.0.0.1:1/disabled-rehearsal')
 if re.search(r'https://[a-z0-9]{20}\.supabase\.co',s) or re.search(r"const key='eyJ",s):raise SystemExit('Unexpected real API in fixture')
 for file,expected in {'note-images-v1.js':'1f527e8e053760efed210b5588792915e42a908731f81f8c4b67828690d73de0','note-image-http-client-v1.js':'092153d0a56bedb35eb864ce9e1656e363123534230add19f5eec29c6e341817'}.items():
  if h(root/file)!=expected:raise SystemExit('Candidate module changed '+file)
  shutil.copy2(root/file,out/file)
 # No persistent service worker in a fixture package.
 s=s.replace('navigator.serviceWorker.register("./sw.js").catch(console.error)','Promise.resolve()')
 (out/'sw.js').write_text('// Synthetic image fixture: service worker disabled.\n')
(out/'index.html').write_text(s)
print('Strict offline candidate' if args.strict_only else 'Loopback fixture only; real API disabled:',out)
