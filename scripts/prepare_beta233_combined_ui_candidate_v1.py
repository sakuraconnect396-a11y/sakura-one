"""Combine two independently reviewed UI candidates on exact Sites233; no deployment."""
import hashlib,subprocess,sys,tempfile
from pathlib import Path
assert len(sys.argv)==3
src,dst=map(Path,sys.argv[1:])
base='c779b00a2733e466310799306154ad1b7c9b4b3224003dab480139e9cd55806c'
assert hashlib.sha256(src.read_bytes()).hexdigest()==base,'Rebase before applying to any other version.'
here=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
 partial=Path(tmp)/'delete.html'
 subprocess.run([sys.executable,str(here/'prepare_diary_delete_receipt_candidate_v1.py'),str(src),str(partial)],check=True)
 assert hashlib.sha256(partial.read_bytes()).hexdigest()=='2cb0dea9c46e372f9b17bc8a606c899ad4c61150794fad5ad70c89dda6fb16cd'
 subprocess.run([sys.executable,str(here/'prepare_home_diary_partial_candidate_v1.py'),str(partial),str(dst)],check=True)
assert hashlib.sha256(dst.read_bytes()).hexdigest()=='3e1706dae02bdcf5f3fc103b493e568e0d4fc8ce66c64d3e2871622cafc8455f'
