#!/usr/bin/env python3
"""Beta159 -> 160: Standard Japanese competition event choices; normalize legacy numeric dot spelling.
No automatic record/profile writes or metric-scope rewrite.
"""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'dist/index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='0a262bc3c199bbe6c63e6ce08f9bfe058e206e311e9979cd2723c9cab9d6bfd3'
s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,(a[:90],s.count(a));s=s.replace(a,b)
replace("""const athleteEventGroups157=[
 ['短距離',['50m','60m','80m','100m','150m','200m','300m','400m']],
 ['中距離・長距離',['600m','800m','1000m','1500m','2000m','3000m','5000m','10000m']],
 ['ハードル・障害物',['60mH','80mH','100mH','110mH','300mH','400mH','2000mSC','3000mSC']],
 ['リレー',['4×100mR','4×200mR','4×400mR','4×800mR']],
 ['跳躍',['走幅跳','三段跳','走高跳','棒高跳']],
 ['投てき',['砲丸投','円盤投','ハンマー投','やり投','ジャベリックスロー','ソフトボール投']],
 ['混成競技',['三種競技','四種競技','五種競技','七種競技','八種競技','十種競技']],
 ['ロード・駅伝・競歩',['5km','10km','ハーフマラソン','マラソン','ロードレース','駅伝','クロスカントリー','3000mW','5000mW','10000mW','20km競歩','35km競歩','競歩']]
];""","""// Regular national/school competition choices first; verified youth/local/short-track
// variants have their own collapsed group instead of cluttering regular events.
// Historical/unlisted selections stay editable in the existing profile only.
const athleteEventGroups157=[
 ['短距離',['100m','200m','400m']],
 ['中距離・長距離',['800m','1500m','3000m','5000m','10000m']],
 ['ハードル・障害物',['100mH','110mH','400mH','2000mSC','3000mSC']],
 ['リレー',['4×100mR','4×400mR','男女混合4×100mR','男女混合4×400mR']],
 ['跳躍',['走幅跳','三段跳','走高跳','棒高跳']],
 ['投てき',['砲丸投','円盤投','ハンマー投','やり投','ジャベリックスロー','ジャベリックボール投']],
 ['混成競技',['四種競技','七種競技','八種競技','十種競技','コンバインドA','コンバインドB']],
 ['ロード・駅伝',['5km','10km','ハーフマラソン','マラソン','ロードレース','駅伝','クロスカントリー']],
 ['競歩',['3000mW','5000mW','10000mW','10km競歩','ハーフマラソン競歩','マラソン競歩','50km競歩','競歩']],
 ['小学生・U16・室内・地域大会等',['50m','60m','80m','150m','300m','600m','1000m','2000m','60mH','80mH','300mH','4×200mR','ソフトボール投','三種競技','五種競技']]
];""")
replace("const raw=String(v??'').trim(),n=raw.normalize('NFKC');","""const raw=String(v??'').trim();
 // A trailing separator is not a new event; only canonicalize a recognized
 // distance so arbitrary legacy values (including decimal road distances) survive.
 const n=raw.normalize('NFKC').replace(/^(\\d+\\s*(?:m\\s*(?:h|sc|w)?)?)[.。]+$/i,'$1');""")
replace("const dots=normalized.replace(/(\\d{3,5}m?)\\.(?=\\d{3,5}(?:m|[.・、,;／/|\\s]|$))/gi,'$1・');","const dots=normalized.replace(/(\\d{2,5}m?)\\.(?=\\d{2,5}(?:m|[.。・、,;／/|\\s]|$))/gi,'$1・');")
replace("<label>その他の種目<input id=\"athleteEventCustom157\" maxlength=\"40\" placeholder=\"一覧にない種目\"></label>","<label>一覧にない大会種目（任意）<input id=\"athleteEventCustom157\" maxlength=\"40\" placeholder=\"正式な大会種目名\"></label>")
replace('更新159','更新160');p.write_text(s)
