"""Prepare the paired browser change; never deploy before the SQL trigger release.
Input exact beta163 or beta180. No Site push/deploy. Version assigned when safe to publish.
"""
from pathlib import Path
import hashlib,sys
ROOT=Path(__file__).resolve().parents[1]
p=Path(sys.argv[1])/'dist/index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest() in {
    '12c395292af7f95378d58e26571e759b77d431b520f6664161fe190cc779f38f', # beta163
    'bb91b7c276c8849661e5065dff3253fa5312d57f31feb0cfb622f814135d53ce', # beta180
}, 'Unsupported beta base; recheck both diary paths before rebasing'
s=p.read_text()
a="function metricMatchesEvent43(metric,event){return !metric.event_scope?.length||metric.event_scope.includes((event||'').trim());}"
assert s.count(a)==1
js=(ROOT/'drafts/metric-scope-multi-v2.mjs').read_text().replace('export function ','function ')
b="const metricScopeMatcherV2=(()=>{\n"+js+"\nreturn metricMatchesEventV2;\n})();\nfunction metricMatchesEvent43(metric,event){return metricScopeMatcherV2(metric.event_scope,event);}"
p.write_text(s.replace(a,b))
