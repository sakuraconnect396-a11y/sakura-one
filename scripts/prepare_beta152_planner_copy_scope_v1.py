"""Beta151 exact source: explicit copy source filters and safe draft preview."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='037ee512b0f2e305785046f0de09d6bcea304aaf9e9bbed533594a0913a3fbf3'
s=p.read_text();a=s.index(' function copy(){\n  const root=panel(');b=s.index(' async function manage(',a);block=s[a:b]
def rep(old,new):
 global block
 assert block.count(old)==1,old
 block=block.replace(old,new)
rep("  options.append(el('h4','④ 登録先'));const {dest,site}=targets(options);", """  options.append(el('h4','④ コピー元の絞り込み'));
  const source=select(options,'コピー元の拠点',[['all','全拠点の予定'],['','拠点指定なしの予定（全体など）'],...locations.map(l=>[l.id,l.name+(l.is_active===false?'（利用停止）':'')])]);
  const sourceState=select(options,'コピー元の公開状態',[['all','公開・未公開すべて'],['published','公開済みのみ'],['draft','未公開のみ']]);
  options.append(el('h4','コピー先・登録先'));const {dest,site}=targets(options);""")
rep("  options.append(el('small','コピー元はチームの全拠点です。合同練習は「その他の予定」に含まれます。出欠・参加者・実績はコピーしません。'));","""  options.append(el('small','選んだコピー元の予定だけを、登録先に下書きとして保存します。合同練習は「その他の予定」に含まれます。出欠・参加者・実績はコピーしません。'));""")
rep("    if(!active()||turn!==rev)return;","    if(!active()||turn!==rev||!root.isConnected)return;")
rep("     if(d<lo||!checks.some(([k,i])=>i.checked&&k===category(p)))continue;","""     if(d<lo||d>hi||!checks.some(([k,i])=>i.checked&&k===category(p)))continue;
     if(source.value!=='all'&&source.value!==(p.calendar_location_id||''))continue;
     if(sourceState.value!=='all'&&(sourceState.value==='draft')!==draft(r))continue;""")
rep("caption=D.label(d)+' '+siteName(p.calendar_location_id);","caption=D.label(d)+' '+(p.calendar_location_id?siteName(p.calendar_location_id):'拠点指定なし')+' ／ '+(draft(r)?'未公開':'公開済み');")
rep("④で登録先の拠点を選び直してください。","コピー先・登録先の拠点を選び直してください。")
rep("    const block=el('div');output.replaceChildren(el('strong','登録先 ／ '+dest.selectedOptions[0].text+' ／ '+site.selectedOptions[0].text),block);","""    const block=el('div');output.replaceChildren(
     el('strong','コピー元 ／ '+source.selectedOptions[0].text+' ／ '+sourceState.selectedOptions[0].text+' ／ '+lo+'〜'+hi),
     el('p','登録先 ／ '+dest.selectedOptions[0].text+' ／ '+site.selectedOptions[0].text+' ／ 下書きのみ'),block);
    if(!plans.length){note(block,'条件に合うコピー元の予定がありません。期間・拠点・公開状態・種類を確認してください。');return;}""")
s=s[:a]+block+s[b:];assert s.count('更新151）')==1;s=s.replace('更新151）','更新152）')
p.write_text(s);print('index',hashlib.sha256(p.read_bytes()).hexdigest())
