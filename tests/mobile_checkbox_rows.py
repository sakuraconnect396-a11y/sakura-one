"""Exercise the real settings and location controls with local-only fixtures."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

def check(browser, root):
    page = browser.new_page()
    source = (root / "index.html").read_text()
    head = source.split("</head>")[0]
    locations = source[source.index("async function appendAthleteLocations58("):].split("\n}",1)[0]+"\n}"
    locations=source[source.index("const locationViews58="):source.index("let locationRevision58=")]+locations
    def respond(route):
        url = route.request.url
        if url == "https://fixture.invalid/":
            route.fulfill(content_type="text/html", body=head + """</head>
              <body class="signed-in31"><section id="cloud20"><div id="cloudCard31">
              <div id="locations"></div><section class="diary036" id="settings"></section>
              </div></section></body>""")
        elif url.startswith("https://fixture.invalid/reflection-") and url.endswith(".mjs"):
            route.fulfill(path=root / url.split("/")[-1],content_type="text/javascript")
        else:
            route.abort()
    page.route("**/*", respond)
    page.goto("https://fixture.invalid/")
    page.evaluate("""async () => {
        window.writes=0;
        const selected=new Set(),epoch=0;
        const request=async (path,options={})=>{
          if(options.method){
            window.writes++;
            if(options.method==='POST')selected.add(JSON.parse(options.body).location_id);
            else selected.delete(new URL(path,location.href).searchParams.get('location_id').slice(3));
            if(window.writes===1)throw Error('lost response');
          }
          return path.includes('/team_locations')
          ? [{id:'1',name:'横浜'},{id:'2',name:'世田谷陸上競技場の長い拠点名'.repeat(3)}] : Array.from(selected,location_id=>({location_id}));
        };
    """ + locations + """
        await appendAthleteLocations58(document.querySelector('#locations'),'team',{id:'1'},0);
        document.querySelector('details').open=true;
        const mod=await import('./reflection-settings-view-052.mjs');
        mod.mountReflectionSettings(document.querySelector('#settings'),{
          initial:{enabled:true,period:'monthly',fields:[],submissionMode:'memo'},
          onSave:async()=>{}
        });
    }""")
    page.get_by_text("横浜",exact=True).wait_for()
    assert page.get_by_role("checkbox", name="練習回数").count()==0
    for width in (320,375,390,412):
        page.set_viewport_size({"width":width,"height":844})
        assert page.evaluate("""() => {
            const boxes=[...document.querySelectorAll('label > input[type=checkbox]')];
            return boxes.length===9 && document.documentElement.scrollWidth<=innerWidth &&
            boxes.every(box=>{
                const b=box.getBoundingClientRect(), l=box.parentNode.getBoundingClientRect();
                return l.height>=44 && b.width>=20 && b.right<=innerWidth &&
                    Math.abs(l.right-b.right)<5 && Math.abs(b.top+b.height/2-l.top-l.height/2)<2;
            });
        }"""), width
        for name in ("横浜","練習日数","コーチコメントを利用する"):
            control=page.get_by_role("checkbox",name=name,exact=True)
            before=control.is_checked()
            page.get_by_text(name,exact=True).click(position={"x":8,"y":20})
            assert control.is_checked()!=before
    update=page.get_by_role("button", name="所属拠点を更新")
    page.get_by_role("checkbox",name="横浜").check()
    assert page.evaluate("writes")==0
    update.click()
    page.get_by_text("一部の変更",exact=False).wait_for()
    update.click()
    page.get_by_text("所属拠点を更新しました。").wait_for()
    assert page.evaluate("writes")==1
    page.get_by_role("checkbox",name="横浜").uncheck()
    update.click()
    assert page.evaluate("writes")==2
    page.get_by_role("checkbox",name="練習日数").check()
    page.get_by_text("未保存の変更",exact=False).first.wait_for()
    page.get_by_role("button",name="振り返り設定を更新").click()
    page.get_by_text("振り返り設定を更新しました。").first.wait_for()
    page.close()

if __name__=="__main__":
    with sync_playwright() as pw:
        for engine in (pw.webkit,pw.chromium):
            browser=engine.launch(executable_path=os.environ.get("SAKURA_TEST_CHROMIUM") if engine==pw.chromium else None)
            check(browser,Path(os.environ.get("SAKURA_LAYOUT_ROOT",Path(__file__).resolve().parents[1])))
            browser.close()
            print(engine.name,"PASS")
