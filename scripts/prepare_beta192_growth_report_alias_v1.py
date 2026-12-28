"""Beta191 -> 192: count PB improvements consistently with the visible PB list.
Display-only; no DB changes, milestone triggers, goals/standards or new publication.
"""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='614a97bf98c89723e69dbbea0505a47532f2c1ebdb187fc0e119a9708d8a942e'
s=p.read_text()
start=s.index('function appendReport038(');end=s.index('async function openDevelopment038()',start)
block=s[start:end]
def once(a,b):
 global block
 assert block.count(a)==1,(a,block.count(a))
 block=block.replace(a,b)
once("const approved=records.filter(r=>r.wind==null||Number(r.wind)<=2);","const approved=records.filter(r=>Number.isFinite(Number(r.result_value))&&Number(r.result_value)>0&&(r.wind==null||Number.isFinite(Number(r.wind))&&Number(r.wind)<=2));")
once("const key=JSON.stringify([r.event,r.result_unit,r.competition_date]),value=Number(r.result_value);","const event=resultEventGroup191(r.event,r.result_unit),key=JSON.stringify([event,r.result_unit,r.competition_date]),value=Number(r.result_value);")
once("daily.set(key,{...r,value});","daily.set(key,{...r,event,value});")
once("out.append(scheduleElement037('p','参加率は中止を除くクラブ練習の「参加・不参加」回答を集計。'));","out.append(scheduleElement037('p','参加率は中止を除くクラブ練習の「参加・不参加」回答を集計。'),scheduleElement037('p','自己ベスト更新は、同じ種目・単位の公認・承認済み記録で、過去のベストを更新した回数です。同じ日の複数記録は種目ごとの最良記録で集計します。'));")
s=s[:start]+block+s[end:]
assert s.count('（更新191）')==1
p.write_text(s.replace('（更新191）','（更新192）'))
