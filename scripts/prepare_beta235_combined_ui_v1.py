"""Combine verified UI candidates on exact Sites234, maintaining beta auth and entry guide."""
import hashlib,subprocess,sys,tempfile
from pathlib import Path
assert len(sys.argv)==3
src,dst=map(Path,sys.argv[1:])
assert hashlib.sha256(src.read_bytes()).hexdigest()=='595bb1675a322ced82324e6ea29b54ef91991b013735c79c03372a87f25d0773','Rebase before applying to any other version.'
here=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as td:
 partial=Path(td)/'delete.html';combined=Path(td)/'combined.html'
 subprocess.run([sys.executable,str(here/'prepare_diary_delete_receipt_candidate_v1.py'),str(src),str(partial)],check=True)
 assert hashlib.sha256(partial.read_bytes()).hexdigest()=='ed023b8ae7b4b512860570b23696e257dc5ebf2eee74d42bf756a700b6fbd3c3'
 subprocess.run([sys.executable,str(here/'prepare_home_diary_partial_candidate_v1.py'),str(partial),str(combined)],check=True)
 s=combined.read_text();old='SAKURA ONE · β版 0.52（更新234）'
 assert s.count(old)==1
 dst.write_text(s.replace(old,'SAKURA ONE · β版 0.52（更新235）'))
print(hashlib.sha256(dst.read_bytes()).hexdigest())
assert hashlib.sha256(dst.read_bytes()).hexdigest()=='5ebfd567b8a7b5872b6b2ebbb87ecbaee4bc61112f686c1023eb9cbeafa608d1'
