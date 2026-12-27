"""Add only self-contained fictional demo assets to exact beta249. Never alter app index."""
import hashlib,json,sys,shutil
from pathlib import Path
root=Path(__file__).resolve().parents[1]
dist=Path(sys.argv[1])
assert hashlib.sha256((dist/'index.html').read_bytes()).hexdigest()=='33fcd6200b65547a26594f69f823c73a0de677f4d27201779d7d05b9816bdf4f'
files=['demo-private-lesson-v1.html','demo-private-lesson-v1.css','demo-private-lesson-v1.mjs','private-lesson-booking-v1.mjs','demo-lesson-holidays-v1.mjs']
assert all(not (dist/f).exists() for f in files), 'avoid overwriting a newer demo'
for f in files[:-1]:shutil.copy2(root/f,dist/f)
rows=[line.split('\t',1) for line in (root/'scripts/data/jp-holidays-1955-2027.tsv').read_text().splitlines()]
assert len(rows)==1067
(dist/files[-1]).write_text('export const holidayNames=new Map('+json.dumps(rows,ensure_ascii=False,separators=(',',':'))+');\n')
