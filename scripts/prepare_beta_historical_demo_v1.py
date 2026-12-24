"""Add only a login-free fictional historical-record demo to exact beta125.
No changes to the real application index, service worker, or any backend."""
from pathlib import Path
import hashlib,shutil,sys
root=Path(__file__).resolve().parents[1];dist=Path(sys.argv[1])/'dist'
guard={'index.html':'464efc7d2d8f130f2ef600975d7768c4af44c480864b47390ac1759dc681d9f6','sw.js':'86ff48debbfe7b91c5624a2409d042c3aa900681d9695ed15fe9520c051da1dd','chat-scoped-foreground-v1.mjs':'1a6efbf89a0c2959c9dc3cd20b755f64beae594a60cd1905fb5704153bfea7d9'}
for name,digest in guard.items():assert hashlib.sha256((dist/name).read_bytes()).hexdigest()==digest,name
for name in ['demo-historical-records-v1.html','demo-historical-records-v1.mjs','historical-records-v1.mjs','historical-records-v1.css']:
 assert not (dist/name).exists(),name;shutil.copyfile(root/name,dist/name)
for name,digest in guard.items():assert hashlib.sha256((dist/name).read_bytes()).hexdigest()==digest,name
