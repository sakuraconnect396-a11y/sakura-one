"""Package exact reviewed beta endpoint files without credentials or user data."""
import json,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
files={'index.ts':ROOT/'supabase/functions/album-photos-v3/index.ts'}
for name in ['album-photo-edge-v3.mjs','note-image-jpeg-codec-v1.mjs','album-server-signature-v1.mjs','album-photo-gallery-v3.mjs']:
 files[name]=ROOT/'drafts'/name
out=[dict(name=name,content=p.read_text()) for name,p in files.items()]
Path(sys.argv[1]).write_text(json.dumps(out,ensure_ascii=True))
if len(sys.argv)>2:
 dest=Path(sys.argv[2]);dest.mkdir(parents=True,exist_ok=True)
 for name,p in files.items():(dest/name).write_bytes(p.read_bytes())
for name,p in files.items():print(name,hashlib.sha256(p.read_bytes()).hexdigest())
