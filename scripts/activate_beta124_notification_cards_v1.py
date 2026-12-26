"""Exact beta123 to beta124, display only. Preserve read/mark/filter semantics."""
import hashlib,sys,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1];dist=Path(sys.argv[1])/'dist'
expected={'index.html':'5a30ad2b1e52e38613616b06a603183f02830ad514a763b831bc63299ca3b5da','sw.js':'988518a05ba386627441d887381f2108e803535ddce63342bd935fe711e66a92','parent-inbox-v1.mjs':'599f1cafb0255bd2aea363e8254c6e80d65bf8cce3d49bea4275aa1991e6b378'}
for p,h in expected.items():assert hashlib.sha256((dist/p).read_bytes()).hexdigest()==h,p
shutil.copyfile(root/'parent-inbox-v1.mjs',dist/'parent-inbox-v1.mjs')
for file in ('index.html','sw.js'):
 p=dist/file;s=p.read_text()
 if file=='index.html':
  assert s.count('更新123')==1;s=s.replace('更新123','更新124')
 else:
  assert s.count('ui123')==1;s=s.replace('ui123','ui124')
 p.write_text(s)
