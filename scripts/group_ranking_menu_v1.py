"""Group coach ranking menus without changing the underlying requests.
Apply to a copied, known beta source or its isolated cutover candidate."""
from pathlib import Path
import sys,re
p=Path(sys.argv[1])
s=p.read_text()
def replace(old,new):
 global s
 if s.count(old)!=1:raise ValueError(f'Unexpected source match: {old[:120]} ({s.count(old)})')
 s=s.replace(old,new)
candidate='<details id="rankingShareCoachV1">' in s
start=s.index('<details id="rankingShareCoachV1">' if candidate else '<details id="teamRanking68">')
end=s.index('<details id="diary39">',start)
block=s[start:end].strip()
# Preserve all existing ranking HTML, IDs and endpoints, with new labels.
assert block.count('<details id=')==4 if candidate else block.count('<details id=')==3
block=block.replace('<summary>競技記録ランキング（現役選手）</summary>','<summary><span class="rank-menu-name-v1">競技記録</span><span class="rank-menu-help-v1">現役選手の自己ベスト・種目別順位</span></summary>')
block=block.replace('<summary>練習量ランキング（コーチ用）</summary>','<summary><span class="rank-menu-name-v1">練習量・走行距離</span><span class="rank-menu-help-v1">期間・種目別の項目・全拠点／拠点別（コーチ用）</span></summary>')
block=block.replace('<summary>チーム歴代記録</summary>','<summary><span class="rank-menu-name-v1">チーム歴代記録</span><span class="rank-menu-help-v1">公開の準備中</span></summary>')
# Put the two available rankings first. Keep historical status last.
a=block.index('<details id="historicalRanking68">')
b=block.index('<details id="ranking41">',a)
history=block[a:b]
block=block[:a]+block[b:]+history
# Live page does not offer an inoperative toggle. Cutover candidate keeps the
# actual settings control and displays it at the top.
notice='' if candidate else '<p class="rank-menu-notice-v1">選手への公開設定：接続準備中。現時点では、この画面で公開・非公開を変更できません。</p>'
group='<details id="rankingMenuV1" open><summary><span>チームランキング</span></summary><div class="rank-menu-body-v1">'+notice+block+'</div></details>\n'
s=s[:start]+group+s[end:]
# Put rankings first in the records card, before personal record registration.
a=s.index('<details id="competition56">');b=s.index('<details id="rankingMenuV1"')
assert a<b
part=s[a:b]; assert part.count('<details id=')==1
s=s[:a]+group+part+s[b+len(group):]
# Existing tab rules are based on direct children.
replace('#planner26[data-cloud-tab=records]>:not(#ranking41)', '#planner26[data-cloud-tab=records]>:not(#rankingMenuV1):not(#ranking41)')
# The surrounding tab rules already hide planner in other tabs. Add explicit
# schedule hide in case of the single-day planner rendering there.
css='''<style>
#planner26[data-cloud-tab=schedule]>#rankingMenuV1{display:none!important}
#rankingMenuV1{min-width:0;margin:0 0 14px;padding:0;border:1px solid #efd8e3;border-radius:14px;overflow:hidden;background:#fff}
#rankingMenuV1>summary{padding:14px;background:#fae9f1;color:#841344;font-weight:750;font-size:1.05rem;min-height:44px;box-sizing:border-box;cursor:pointer;overflow-wrap:anywhere}
#rankingMenuV1>summary:focus-visible,.rank-menu-body-v1>details>summary:focus-visible{outline:3px solid #9d1b54;outline-offset:-3px}
.rank-menu-body-v1{padding:8px;min-width:0}
.rank-menu-body-v1>details{border:1px solid #eddae3;border-radius:10px;padding:0;margin:8px 0;background:#fff;min-width:0;box-sizing:border-box}
.rank-menu-body-v1>details>summary{color:#7d244a;font-weight:700;padding:10px;min-height:44px;box-sizing:border-box;cursor:pointer;overflow-wrap:anywhere}
.rank-menu-body-v1>details[open]>summary{background:#fcf0f5;border-bottom:1px solid #eddae3;border-radius:10px 10px 0 0}
.rank-menu-body-v1>details[open]>:not(summary){margin-left:8px;margin-right:8px;min-width:0;max-width:calc(100% - 16px)}
.rank-menu-help-v1{display:block;color:#65545d;font-weight:500;font-size:.8rem;line-height:1.45;margin-top:4px}
.rank-menu-notice-v1{margin:4px 0 8px;background:#fff6e6;color:#704817;padding:9px;border-radius:8px;font-size:.85rem;line-height:1.45}
#rankingMenuV1 #rankingPickerV1{min-width:0;max-width:100%;box-sizing:border-box}
</style>'''
replace('</head>',css+'\n</head>')
# When group closes, close child details to invalidate outstanding requests.
# Attach after DOM elements exist at existing ranking listener.
replace("$('ranking41').addEventListener('toggle',async()=>{","""$('rankingMenuV1').addEventListener('toggle',()=>{
 if(!$('rankingMenuV1').open)for(const detail of $('rankingMenuV1').querySelectorAll('details'))detail.open=false;
});
$('ranking41').addEventListener('toggle',async()=>{""")
# Entering records opens the group, rather than leaving it hidden after a tab switch.
replace("$('planner26').dataset.cloudTab=tab;","$('planner26').dataset.cloudTab=tab;\n if(tab==='records')$('rankingMenuV1').open=true;")
p.write_text(s)
