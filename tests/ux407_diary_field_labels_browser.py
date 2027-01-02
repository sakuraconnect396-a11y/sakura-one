"""Visibility and association of date/content fields, synthetic three-role review."""
import os,sys
from playwright.sync_api import sync_playwright,expect
from ux393_competition_shortcut_focus_browser import Width
import beta181_diary_ack_browser as ack
import beta132_coach_diary_review_browser as coachfixture

BASE='--baseline' in sys.argv

def labels(p,form,history=False):
    date=form.locator('input[type=date]').first
    text=form.get_by_label('練習内容',exact=True)
    expect(date).to_be_visible();expect(text).to_be_visible()
    meta=lambda field:field.evaluate("""e=>({labels:[...e.labels].map(x=>x.textContent.trim()),aria:e.getAttribute('aria-label'),width:e.getBoundingClientRect().width})""")
    a,b=meta(date),meta(text)
    if BASE:
        assert a['labels']==[] and b['labels']==[],(a,b)
        assert a['aria']==(None if history else '練習日'),a
    else:
        assert a['labels']==['練習日'] and b['labels']==['練習内容'],(a,b)
        expect(form.get_by_label('練習日',exact=True)).to_have_count(1)
        expect(form.get_by_label('練習日',exact=True)).to_be_visible()
        for label in ('練習日','練習内容'):
            l=form.locator('label:has(> '+('input[type=date]' if label=='練習日' else 'textarea[aria-label="練習内容"]')+')').filter(has_text=label)
            expect(l).to_have_count(1);expect(l).to_be_visible()
            assert l.evaluate('e=>e.getBoundingClientRect().width<=innerWidth&&e.scrollWidth<=e.clientWidth+1')
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    print('field labels', 'history' if history else 'create',a,b,flush=True)
    return date,text

def athlete(b):
    p,a,n,f=ack.mount(b)
    date,text=labels(p,f)
    date.fill('2026-12-09');text.fill('架空練習内容')
    f.get_by_label('タイム',exact=True).fill('3:20')
    # Opening the same unsaved diary in the calendar must retain the date and field meanings.
    p.locator('#scheduleTab49').click();cal=p.locator('#seasonSchedule037')
    cal.locator('[data-log-date="2026-12-11"]').click()
    cal.get_by_role('button',name='練習日誌を書く',exact=True).click()
    moved=cal.locator('[data-entry] form.diary-form036')
    d,t=labels(p,moved);expect(d).to_have_value('2026-12-09');expect(t).to_have_value('架空練習内容');expect(moved.get_by_label('タイム',exact=True)).to_have_value('3:20')
    a.mode='success';ack.save(moved).click();expect(ack.status(moved)).to_contain_text('保存しました')
    assert len(a.creates)==1 and a.creates[0]['p_log_date']=='2026-12-09' and '3:20' in a.creates[0]['p_detail']
    ack.logout(p)
    p,a,n,f=ack.mount(b);card=n.locator('.family-diary-card-v1').first
    card.locator('.diary-sheet-toggle134').click();card.get_by_role('button',name='編集',exact=True).click()
    edit=card.locator('form.diary-history-edit-v1');save=edit.get_by_role('button',name='変更を保存');expect(save).to_be_enabled()
    d,t=labels(p,edit,True);expect(d).to_have_value('2026-12-20');expect(t).to_have_value('架空メニュー65')
    slot=edit.get_by_label('練習の時間帯');slot.select_option('rest')
    expect(edit.get_by_text('休養日は練習内容を空欄のまま保存できます。',exact=False)).to_be_visible();expect(t).not_to_have_attribute('required','')
    slot.select_option('morning');expect(t).to_have_attribute('required','')
    d.fill('2026-12-19');t.fill('日付を確認して変更');edit.get_by_label('タイム',exact=True).fill('3:21')
    save.click();expect(edit).to_have_count(0)
    assert len(a.edits)==1 and a.edits[0]['p_request_id']=='log-065' and a.edits[0]['p_log_date']=='2026-12-19' and '3:21' in a.edits[0]['p_detail'] and not a.deletes
    ack.logout(p)

def parent(b):
    p,a,n,f=ack.mount(b,'parent');expect(f).to_have_count(0)
    card=n.locator('.family-diary-card-v1').first;card.locator('.diary-sheet-toggle134').click()
    expect(card.get_by_role('button',name='編集',exact=True)).to_have_count(0)
    expect(n.locator('form.diary-history-edit-v1')).to_have_count(0)
    assert not a.creates and not a.edits;ack.logout(p)

def coach(b):
    a=coachfixture.Coach();p=coachfixture.mount(b,a);coachfixture.open_diary(p)
    d=p.locator('#diary39');d.get_by_label('日誌を確認する選手').select_option('a')
    card=d.locator('.coach-diary-history-card-v1').first;card.locator(':scope > summary').click()
    card.get_by_role('button',name='記録を修正').click();form=card.locator('form[data-coach-correction-v1]')
    expect(form.get_by_label('練習内容')).to_be_visible();expect(form.get_by_label('タイム',exact=True)).to_be_visible()
    assert form.get_by_label('練習内容').evaluate("e=>e.labels.length===1")
    expect(form.locator('input[type=date]')).to_have_count(0)
    expect(d.get_by_role('button',name='日誌を保存')).to_have_count(0)
    form.get_by_role('button',name='取消',exact=True).click();assert not a.posts
    p.locator('#logout20').click();expect(d.locator('.coach-diary-history-card-v1')).to_have_count(0);p.close()

with sync_playwright() as pw:
    engine=os.environ['SAKURA_TEST_ENGINE'];opts={'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {}
    with getattr(pw,engine).launch(**opts) as b:
        for w,s in ((320,125),(390,200),(390,100)):
            wb=Width(b,w,s)
            for f in (athlete,parent,coach):
                f(wb);print('PASS',f.__name__,w,s,engine,'baseline' if BASE else 'candidate',flush=True)
