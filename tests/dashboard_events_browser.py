"""Offline fixture for the staff dashboard and competition editor."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[1]
html = (root / 'index.html').read_text().replace('async function openStaffDashboard040(){', """
window.fixture040=()=>{
 token='fixture';staffPanelAllowed040=true;
 request=async path=>{
  if(path.endsWith('staff_workspace_040'))return [{team_id:'team',label:'Test'}];
  if(path.endsWith('staff_dashboard_040'))return {
   athletes:['800m.1500m','3000m','3000mSC','１５００ｍ','駅伝'].map((event,i)=>({
    id:String(i),name:'A'+i,event,grade:'学年',group_name:'練習グループ',locations:[i===3?'横浜':'世田谷']
   })),health:{},records:[],logs:[],meets:[],goals:[],reviews:[],standards:[]
  };
  return [];
 };
 const panel=$('staffDashboard040');
 $('cloud20').append(panel);$('cloud20').hidden=false;panel.hidden=false;panel.open=true;
};
window.fixturePicker040=raceChoices040;
async function openStaffDashboard040(){
""")
with sync_playwright() as pw:
    for engine in [pw.webkit,pw.chromium]:
        browser=engine.launch()
        page=browser.new_page(viewport={'width':375,'height':812},service_workers='block')
        def offline(route):
            if route.request.url=='https://fixture.invalid/':
                route.fulfill(content_type='text/html',body=html)
            elif route.request.url=='https://fixture.invalid/team-notes-052.js':
                route.fulfill(path=root/'team-notes-052.js')
            else:
                route.abort()
        page.route('**/*',offline)
        page.goto('https://fixture.invalid/')
        page.evaluate('fixture040()')
        panel=page.locator('#staffDashboard040')
        cards=panel.locator('.staff-cards040 h4')
        expect(cards).to_have_count(5)
        expect(panel.locator('input[type=checkbox]')).to_have_count(8)
        for name in ['学年','練習グループ']:
            expect(panel).not_to_contain_text(name)
        panel.get_by_label('800m',exact=True).check()
        expect(cards).to_have_text(['A0'])
        panel.get_by_label('1500m',exact=True).check()
        expect(cards).to_have_text(['A0','A3'])
        panel.get_by_label('所属拠点').select_option(label='横浜')
        expect(cards).to_have_text(['A3'])
        panel.get_by_label('所属拠点').select_option('')
        panel.get_by_text('種目をすべて解除').click()
        panel.get_by_label('3000m',exact=True).check()
        expect(cards).to_have_text(['A1'])
        assert panel.evaluate('el=>el.scrollWidth<=el.clientWidth')
        assert page.evaluate("""()=>{
          const p=fixturePicker040('800m.1500m');
          p.box.querySelector('input[value="駅伝"]').click();
          return p.value==='800m、1500m、駅伝' && fixturePicker040(p.value).selected().length===3;
        }""")
        browser.close()
        print(engine.name,'PASS')
