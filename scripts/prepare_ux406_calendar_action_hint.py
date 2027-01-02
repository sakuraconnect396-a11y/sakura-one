"""Review-only: remove contradictory spoken action hint on editable calendar dates."""
from pathlib import Path
from hashlib import sha256
import sys

p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='543de02e8b462d50bef6aee7342d22f03f605172bf118547426ed3e925d4f24c':
    raise ValueError('Unexpected UX405 baseline; review integration first')
x=raw.decode()
def replace(a,b):
    global x
    if x.count(a)!=1:
        raise ValueError(('Unexpected anchor',a[:100],x.count(a)))
    x=x.replace(a,b,1)
replace('function calendarEventPreview251(button,rows,date,siteNames=null){',
        'function calendarEventPreview251(button,rows,date,siteNames=null,detailHint=true){')
replace("+(items.length>3?'、ほか'+(items.length-3)+'件':'')+'。日付を押して詳細を確認');",
        "+(items.length>3?'、ほか'+(items.length-3)+'件':'')+(detailHint?'。日付を押して詳細を確認':''));")
replace('const previewItems=calendarVerified222()?calendarEventPreview251(button,events,date,locationNames):[];',
        'const previewItems=calendarVerified222()?calendarEventPreview251(button,events,date,locationNames,!canWriteDay252()):[];')
p.write_text(x)
print(sha256(p.read_bytes()).hexdigest())
