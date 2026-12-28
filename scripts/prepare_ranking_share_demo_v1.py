from pathlib import Path
import sys
root=Path(sys.argv[1]).resolve()
s=(root/'index.html').read_text()
css=s[s.index('<style id="ranking-cards-v1-style">'):s.index('</style>',s.index('<style id="ranking-cards-v1-style">'))+8]
helpers=s[s.index('function rankingCardV1('):s.index('function appendSharedDistance035(')]
helpers+=s[s.index('function formatResult56('):s.index('let competitionAthletes56=')]
html="""<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex"><title>SAKURA ONE ランキング確認デモ</title>
<style>*{box-sizing:border-box}body{margin:0;background:#fff5f8;color:#32232c;font-family:system-ui,sans-serif;line-height:1.45;padding:16px;overflow-wrap:anywhere}main{max-width:520px;margin:auto}header{display:flex;align-items:center;gap:8px}header img{width:48px}h1{font-size:1.3rem;color:#a30b4c}h2{font-size:1.1rem}p{margin:.45rem 0}button,select,input{width:100%;font:inherit;min-height:44px;border-radius:9px;margin:.25rem 0;padding:.4rem .65rem;border:1px solid #e8c9d6;background:white;color:#34222d}button{background:#a90b52;color:white;border:0;font-weight:600}button.soft{background:#f5e1eb;color:#8c1749}button:disabled{opacity:.55}label{display:block}section.rank-v1-setting{border:1px solid #ecdbe3;border-radius:12px;background:#fff;padding:12px;margin:8px 0}.demo-note{background:#fff0d1;padding:12px;border-radius:12px}.role{display:flex;gap:6px}.role button{flex:1;font-size:.85rem}.role button[aria-pressed="true"]{background:#a90b52;color:white}.role button[aria-pressed="false"]{background:white;color:#a90b52;border:1px solid #e8c9d6}.rank-v1-place{min-height:50px}[hidden]{display:none!important}</style>"""+css+"""</head><body><main><header><img src="sakura-one-logo-transparent.png" alt=""><h1>チームランキング</h1></header><p class="demo-note">架空データでの確認用です。公開範囲を切り替えても実際のチームには反映されません。</p><nav class="role" aria-label="表示する立場"><button data-role="coach">コーチ</button><button data-role="athlete">選手</button><button data-role="parent">保護者</button></nav><h2 id="title"></h2><div id="share"></div><section id="coach-preview"><h2>コーチの競技記録ランキング</h2><p>1500m ／ 高校生 ／ 公式・承認済み自己ベスト</p><div id="competition"></div><h2>コーチの走行距離ランキング</h2><p>今月 ／ 全拠点</p><div id="training"></div></section></main><script>"""+helpers+"""</script><script type="module">
import {mountRankingShareV1} from './ranking-share-v1.mjs';
const state=[{ranking_key:'competition',label:'競技記録',unit:'',enabled:false},{ranking_key:'distance',label:'走行距離',unit:'km',enabled:false},{ranking_key:'metric:sim-throw',label:'投てき回数',unit:'回',enabled:false}];
const cons=new Map(),names=['架空 選手A','架空 選手B','架空 選手C','架空 選手D'];
const sample=(k)=>names.map((name,i)=>({position:i===2?2:i+1,display_name:name,result_value:k==='competition'?[245.36,253.12,253.12,259.67][i]:[145.5,128,128,106.4][i],result_unit:k==='competition'?'seconds':k==='distance'?'km':'回',grade:'高校'+(i%3+1)+'年',category:'male',result_date:k==='competition'?'2026-12-15':null}));
let currentRole='coach',cleanup=null,revision=0;
const call=async(path,opts)=>{if(path.startsWith('/rest/v1/team_locations?'))return [{id:'demo-east',name:'架空の東拠点',is_active:true}];const args=JSON.parse(opts.body),r=state.find(x=>x.ranking_key===args.k);
 if(path.endsWith('ranking_read_settings_v1'))return state.filter(x=>currentRole==='coach'||x.enabled).map(x=>({...x}));
 if(path.endsWith('ranking_set_visibility_v1')){if(currentRole!=='coach'||!r)throw Error();r.enabled=args.v;return r.enabled;}
 if(path.endsWith('ranking_consent_settings_v1'))return state.filter(x=>x.enabled||cons.get(currentRole+x.ranking_key)).map(x=>({...x,allowed:!!cons.get(currentRole+x.ranking_key)}));
 if(path.endsWith('ranking_own_consent_v1')){if(!r||currentRole==='coach')throw Error();cons.set(currentRole+args.k,args.v);return args.v;}
 if(path.endsWith('ranking_event_options_v1'))return [{event:'1500m',result_unit:'seconds'}];
 if(path.endsWith('ranking_read_rows_v1')){if(currentRole!=='athlete'||!r?.enabled)throw Error();return sample(args.k).slice(0,3).map(x=>({...x,total_count:3}));}
 throw Error('unexpected request');
};
const mount=role=>{cleanup?.();currentRole=role;const g=++revision;
 document.querySelectorAll('[data-role]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.role===role)));
 document.querySelector('#title').textContent=role==='coach'?'選手への公開設定':role==='athlete'?'公開されたランキング':'お子さんの共有同意';
 document.querySelector('#coach-preview').hidden=role!=='coach';
 cleanup=mountRankingShareV1(document.querySelector('#share'),{role,team:'demo',athlete:'demo-athlete',call,current:()=>g===revision,card:rankingCardV1,list:rankingListV1,format:formatResult56,now:()=>new Date('2026-12-23T03:00:00Z')});
};
for(const b of document.querySelectorAll('[data-role]'))b.onclick=()=>mount(b.dataset.role);
rankingListV1(document.querySelector('#competition'),sample('competition'),r=>rankingCardV1(r.position,r.display_name,formatResult56(r.result_value,r.result_unit),r.grade+' ／ '+r.result_date));
rankingListV1(document.querySelector('#training'),sample('distance'),r=>rankingCardV1(r.position,r.display_name,r.result_value+' km'));
mount('coach');
</script></body></html>"""
(root/'demo-ranking-share-v1.html').write_text(html)
