"""Beta167 -> remove the redundant Other session option for new diaries."""
from pathlib import Path
import sys,hashlib
p=Path(sys.argv[1])/'dist'/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='e4093a3d35761b5ef4992c042b04ff8cef4610ccbc399db5cf615196e12e445c'
s=p.read_text()
old=""" const active=scheduleSelect037('練習の時間帯',[['','指定なし'],...Object.entries(sessionKinds039)]);
 active.select.value=row.session_kind||'';"""
new=""" // 'other' remains valid for historical display and edits, but not new entries.
 const choices=Object.entries(sessionKinds039).filter(([kind])=>kind!=='other');
 if(row.session_kind==='other')choices.splice(4,0,['other','その他（過去の記録）']);
 const active=scheduleSelect037('練習の時間帯',[['','指定なし'],...choices]);
 active.select.value=row.session_kind||'';"""
assert s.count(old)==1
s=s.replace(old,new)
assert s.count('更新167')==1
p.write_text(s.replace('更新167','更新168'))
