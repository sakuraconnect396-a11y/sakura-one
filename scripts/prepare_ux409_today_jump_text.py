"""Review only: text sizing and tap targets for existing today shortcuts."""
from hashlib import sha256
from pathlib import Path
import sys
p=Path(sys.argv[1])/'index.html'
raw=p.read_bytes()
if sha256(raw).hexdigest()!='1d4e618b4231e8c259faf6cfa6297e9b06e74188083f6e65347603c35891f544':
    raise ValueError('Unexpected UX408 baseline')
s=raw.decode('utf-8')
def patch(old,new):
    global s
    if s.count(old)!=1:raise ValueError('Ambiguous today shortcut CSS')
    s=s.replace(old,new,1)
patch('border-radius:12px;font-size:12px;font-weight:700;\n}\n#cloud20 .planner-grid button[aria-current=date]',
      'border-radius:12px;font-size:max(12px,.75rem);font-weight:700;overflow-wrap:anywhere;\n}\n#cloud20 .planner-grid button[aria-current=date]')
patch('content:"今日";display:block;font-size:10px;line-height:1.2;',
      'content:"今日";display:block;font-size:max(10px,.625rem);line-height:1.2;overflow-wrap:anywhere;')
patch('#cloud20 #plannerToday58{float:right;width:auto;min-height:40px;padding:6px 14px;margin:0}',
      '#cloud20 #plannerToday58{float:right;width:auto;max-width:100%;min-height:44px;padding:6px 14px;margin:0;font-size:max(16px,.875rem);white-space:normal;overflow-wrap:anywhere}\n'
      '#cloud20 #seasonSchedule037 :is([data-today-schedule-jump-v1],[data-today-daily-jump-v1]){min-height:44px;max-width:100%;min-width:0;font-size:max(16px,.875rem);white-space:normal;overflow-wrap:anywhere}\n'
      '#cloud20 #seasonSchedule037 .coach-modes98 [data-today-schedule-jump-v1]{font-size:max(16px,.875rem)}')
p.write_bytes(s.encode('utf-8'))
print(sha256(p.read_bytes()).hexdigest())
