"""Review-only visible and associated labels for diary create/history editors."""
from pathlib import Path
from hashlib import sha256
import sys

p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='60fc6d1d07016311c98760a1a6f4f0b9fe01dca22f5149dda5e8d6850bcb727c':
    raise ValueError('Unexpected UX406 baseline; review integration first')
x=raw.decode()
def replace(a,b):
    global x
    if x.count(a)!=1:
        raise ValueError(('Unexpected anchor',a[:100],x.count(a)))
    x=x.replace(a,b,1)
replace("date.value=row.log_date;\n            const detail=", "date.value=row.log_date;date.setAttribute('aria-label','練習日');\n            const detail=")
replace("form.append(date,...sessionFields.nodes,category98.wrap,detail,timing264.label,feeling.label,distance.root,environment.root,scores.root,fields,hint,save,remove,cancel,feedback,check231,actual231);",
        "const dateLabelUx407=scheduleElement037('label','練習日'),detailLabelUx407=scheduleElement037('label','練習内容');dateLabelUx407.append(date);detailLabelUx407.append(detail);form.append(dateLabelUx407,...sessionFields.nodes,category98.wrap,detailLabelUx407,timing264.label,feeling.label,distance.root,environment.root,scores.root,fields,hint,save,remove,cancel,feedback,check231,actual231);")
replace("restHint230.className='small';detail.before(restHint230);","restHint230.className='small';detailLabelUx407.before(restHint230);")
replace("form.append(date,...sessionFields.nodes,category98.wrap,detail,timing264.label,feeling.label,distance.root,environment.root,scores.root,fields,save,feedback);",
        "const dateLabelUx407=scheduleElement037('label','練習日'),detailLabelUx407=scheduleElement037('label','練習内容');dateLabelUx407.append(date);detailLabelUx407.append(detail);form.append(dateLabelUx407,...sessionFields.nodes,category98.wrap,detailLabelUx407,timing264.label,feeling.label,distance.root,environment.root,scores.root,fields,save,feedback);")
replace("restHint219.className='small';restHint219.hidden=true;detail.before(restHint219);",
        "restHint219.className='small';restHint219.hidden=true;detailLabelUx407.before(restHint219);")
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
