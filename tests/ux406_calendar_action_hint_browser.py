"""Editable date buttons must announce one unambiguous action; family/read-only unchanged."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from beta271_custom_joint_calendar_browser import API
from diary_calendar_browser import fixture

ROOT=Path(sys.argv[1]).resolve()
BASE='--baseline' in sys.argv
DETAIL='日付を押して詳細を確認'
ACTION={'coach':'日付を押すとチーム予定追加、予定名を押すと詳細',
        'athlete':'日付を押すと個人予定追加、予定名を押すと詳細'}

def run(b,role,w,s):
    p=b.new_page(viewport={'width':w,'height':844},is_mobile=True,has_touch=True,service_workers='block')
    p.add_init_script(f"document.addEventListener('DOMContentLoaded',()=>document.documentElement.style.fontSize='{s}%')")
    a=API(role)
    cal=fixture(p,a,ROOT,True)
    cell=lambda date:cal.locator(f'.schedule-grid037 [data-log-date="{date}"]')
    day=cell('2026-12-20')
    expect(day.locator('[data-preview-title251]')).to_have_text('スピード強化')
    def check():
        label=day.get_attribute('aria-label')
        assert '合同練習 ／ スピード強化' in label and '世田谷クラス' in label and '09:00' in label,label
        if role in ACTION:
            assert label.count(ACTION[role])==1,label
            assert label.count(DETAIL)==(1 if BASE else 0),label
        else:
            assert label.count(DETAIL)==1,label
            assert not any(x in label for x in ACTION.values()),label
        return label
    label=check()
    print('BASE' if BASE else 'NEW',role,w,s,label,flush=True)
    # Pointer on the existing event opens details; no creation or mutation.
    day.locator('[data-preview-title251]').tap()
    expect(cal.get_by_role('heading',name='2026-12-20 の予定',exact=True)).to_be_visible()
    expect(cal.locator('[data-today-schedule-target-v1]').get_by_text('合同練習 ／ スピード強化',exact=False).first).to_be_visible()
    form=cal.locator('form.schedule-editor037')
    expect(form).to_have_count(0)
    check()
    if role in ACTION:
        # Activating the date button itself, including a keyboard activation, opens the exact-date editor.
        day.press('Enter')
        expect(form.locator('[name=start]')).to_have_value('2026-12-20')
        expect(form.get_by_role('heading',name='チーム予定を登録' if role=='coach' else '個人予定を登録')).to_be_visible()
        form.get_by_role('button',name='閉じる',exact=True).click()
        expect(form).to_have_count(0)
        check()
        # A day with no preview should still advertise just the actual date action.
        blank=cell('2026-12-18').get_attribute('aria-label')
        assert blank.count(ACTION[role])==1 and DETAIL not in blank,blank
    else:
        day.press('Enter')
        expect(cal.get_by_role('heading',name='2026-12-20 の予定',exact=True)).to_be_visible()
        expect(form).to_have_count(0)
    if role!='coach':
        # Family attendance calendar dates select detail even for an athlete who can edit the main calendar.
        panel=p.locator('#member22 details.family-attendance-v1').first
        panel.locator(':scope>summary').click()
        panel.get_by_label('表示する日付').fill('2026-12-20')
        fam=panel.locator('[data-family-day="2026-12-20"]')
        expect(fam.locator('[data-preview-title251]')).to_have_text('スピード強化')
        text=fam.get_attribute('aria-label')
        assert text.count(DETAIL)==1 and not any(x in text for x in ACTION.values()),text
        fam.press('Enter')
        expect(fam).to_have_attribute('aria-pressed','true')
        expect(form).to_have_count(0)
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    assert not a.writes
    p.locator('#logout20').click()
    expect(cal.locator('[data-log-date]')).to_have_count(0)
    p.close()
    print('PASS hint/action match, event detail, date editor, family/read-only, logout',role,w,s,flush=True)

if __name__=='__main__':
    with sync_playwright() as pw:
        engine=os.getenv('SAKURA_TEST_ENGINE','chromium')
        with getattr(pw,engine).launch(**({'executable_path':os.environ['SAKURA_TEST_CHROMIUM']} if engine=='chromium' else {})) as b:
            for w,s in ((320,125),(390,200)):
                for role in ('coach','athlete','parent'):
                    run(b,role,w,s)
