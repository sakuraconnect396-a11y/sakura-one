"""Build an offline-only candidate from the exact verified beta73 source.
No network, no Git push, no Sites deployment, no database access.
"""
import argparse
import hashlib
import shutil
import subprocess
from pathlib import Path

EXPECTED={
 'index.html':'97a58493716554029e69549b98dfe11daa07252a8a20eaa003da97f1bce183c8',
 'parent-fees-v1.mjs':'31d0dd123d9ef445f0b51af64af86707d051eb9a0ee42051e2d591327a19e05c',
 'coach-sibling-fees-v1.mjs':'85c66d9c03d1d8e0f9d40c443e4af9d7af086e59b0802844a564765cc4aa19b0',
 'coach-fee-enrollment-v1.mjs':'67b3a9947aa1fa70c6e4a395fa2723ede4ee119e38dd2ec58952aedb6ed25d69',
 'coach-fee-deadlines-v1.mjs':'b23b968bc19b1e08d3dd3c38a077495d0ccc555a080a70d32ae5dbc21f40cfbf',
 'coach-fee-receipts-v1.mjs':'a27626e51398991ed5de120bf2afd1911afb90fd2b37d65d62b12a021fe4fbf2',
}
RESULT='8a9539e4102fe97d2976ab2add8be78b7209124eb2e551cb7032619b229d9216'
def digest(file):
 return hashlib.sha256(file.read_bytes()).hexdigest()
def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument('beta_source',type=Path,help='Exact beta73 checkout (has dist/index.html)')
 parser.add_argument('output',type=Path,help='New empty output root (dist/ will be created)')
 args=parser.parse_args()
 source=args.beta_source.resolve()/'dist';out=args.output.resolve()
 if out.exists():raise SystemExit('Output must not already exist')
 for filename,expected in EXPECTED.items():
  path=source/filename
  if not path.is_file() or digest(path)!=expected:
   raise SystemExit('Source differs from tested beta73: '+filename+'. Rebase the limited diff on current source and retest.')
 patch=Path(__file__).resolve().parents[1]/'docs/beta73-fee-integration-v1.patch'
 if digest(patch)!='0cb4d29114e51014f8931f5eeaa3ae6b3991d1aa6179764abb17b787ca9b00c8':raise SystemExit('Patch checksum differs')
 out.mkdir()
 shutil.copytree(source,out/'dist')
 subprocess.run(['git','apply','--check',str(patch)],cwd=out,check=True)
 subprocess.run(['git','apply',str(patch)],cwd=out,check=True)
 if digest(out/'dist'/'index.html')!=RESULT:raise SystemExit('Candidate index checksum differs')
 for entry in source.rglob('*'):
  if entry.is_file() and entry.name!='index.html':
   assert digest(entry)==digest(out/'dist'/entry.relative_to(source)),entry.relative_to(source)
 print('Offline candidate prepared; no deployment or DB access:',out/'dist')
if __name__=='__main__':main()
