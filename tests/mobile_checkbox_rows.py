"""Exercise the real settings and location controls with local-only fixtures."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright

def check(browser, root):
    page = browser.new_page()
    source = (root / "index.html").read_text()
    head = source.split("</head>")[0]
    locations = next(line for line in source.splitlines()
                     if line.startswith("async function appendAthleteLocations58("))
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
        const epoch=0, request=async path=>path.includes('/team_locations')
          ? [{id:'1',name:'横浜'},{id:'2',name:'世田谷陸上競技場の長い拠点名'.repeat(3)}] : [];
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
    page.close()

if __name__=="__main__":
    with sync_playwright() as pw:
        for engine in (pw.webkit,pw.chromium):
            browser=engine.launch(executable_path=os.environ.get("SAKURA_TEST_CHROMIUM") if engine==pw.chromium else None)
            check(browser,Path(os.environ.get("SAKURA_LAYOUT_ROOT",Path(__file__).resolve().parents[1])))
            browser.close()
            print(engine.name,"PASS")
