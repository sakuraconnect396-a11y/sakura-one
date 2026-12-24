"""Package reviewed successor; retain original deployed module names for imports."""
import json,sys,hashlib
from pathlib import Path
r=Path(__file__).resolve().parent.parent
files={'index.ts':r/'supabase/functions/note-images-v1/index.ts'}
for name in ['note-image-edge-v1.mjs','note-image-supabase-adapter-v1.mjs','note-image-service-v1.mjs','note-image-http-v1.mjs','note-image-jpeg-codec-v1.mjs','album-server-signature-v1.mjs']:
    f=name.replace('-v1.mjs','-15-v1.mjs') if name in ['note-image-supabase-adapter-v1.mjs','note-image-service-v1.mjs'] else name
    files[name]=r/'drafts'/f
out=[dict(name=name,content=p.read_text()) for name,p in files.items()]
Path(sys.argv[1]).write_text(json.dumps(out,ensure_ascii=True))
for name,p in files.items():print(name,hashlib.sha256(p.read_bytes()).hexdigest())
