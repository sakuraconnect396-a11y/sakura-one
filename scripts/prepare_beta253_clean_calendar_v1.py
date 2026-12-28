"""Exact beta252 -> beta253: remove decorative plus symbols, retain direct date taps."""
import hashlib,sys
from pathlib import Path
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='386f528aa092f97061c0a1fe880ee22e7ef94c05b1f9d34e43f3a59860ed8056'
h=p.read_text()
def rep(a,b):
 global h
 assert h.count(a)==1,(a[:100],h.count(a))
 h=h.replace(a,b)
rep('（更新252）','（更新253）')
rep("     const plus=scheduleElement037('small','＋');plus.className='calendar-plus252';plus.setAttribute('aria-hidden','true');add.append(plus);time.append(add);","     time.append(add);")
rep("    const plus=scheduleElement037('span','＋');plus.className='calendar-plus252';plus.setAttribute('aria-hidden','true');num.append(plus);button.replaceChildren(num);","    button.replaceChildren(num);")
rep("#cloud20 #seasonSchedule037 .schedule-grid037 .calendar-plus252{display:inline-block;font-size:.66rem;font-weight:800;line-height:1.25;margin-inline-start:1px;color:inherit;vertical-align:top}\n","")
rep("#cloud20 #seasonSchedule037 .diary-calendar-month-v1 .daily-date-add252 .calendar-plus252{font-weight:800;font-size:.78rem;line-height:1.2;color:inherit}\n","")
rep("日付の＋を押すとその日のチーム予定を登録できます。","日付を押すと、その日のチーム予定を登録できます。")
rep("日付の＋を押すとその日の個人予定を登録できます。","日付を押すと、その日の個人予定を登録できます。")
rep("日付の＋を押すと予定を追加、予定名を押すと詳細を確認できます。","日付を押すと予定を追加、予定名を押すと詳細を確認できます。")
rep("チーム共通の予定です。確定した個人レッスンの登録は専用機能で行います。","チーム共通の予定を登録します。")
p.write_text(h)
