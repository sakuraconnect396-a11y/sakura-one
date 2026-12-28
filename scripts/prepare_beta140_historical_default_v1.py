"""Exact beta139 default-open text, retaining all individual permission gates."""
from pathlib import Path
import hashlib,sys
dist=Path(sys.argv[1])/'dist'
for f,d in {'index.html':'fee19099d48b9ac61f1d024276843f109a4f16a9ac163d055371d59c5dd10910','historical-records-v139.mjs':'ddaa7c0b89e5b457d54ea55e6662ea52930f02108e239aa3068e926d3e08dd1f','sw.js':'47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579'}.items():
 assert hashlib.sha256((dist/f).read_bytes()).hexdigest()==d,f
p=dist/'index.html';s=p.read_text()
for a,b in [('更新139','更新140'),('./historical-records-v139.mjs','./historical-records-v140.mjs')]:
 assert s.count(a)==1,a;s=s.replace(a,b)
p.write_text(s)
s=(dist/'historical-records-v139.mjs').read_text()
a="許可された公式記録だけを、現在のチームのコーチ・選手に表示します。ネット全体への公開ではありません。"
b="チームの公開設定は初期ONです。コーチはOFFにできます。本人と保護者が公開を許可した公式記録だけを、チーム内のコーチ・選手に表示します。ネット全体への公開ではありません。"
assert s.count(a)==1;s=s.replace(a,b)
a="公開許可を取り消す'),allow=button('公開を許可する')";b="非公開にする（公開許可を取り消す）'),allow=button('公開を許可する')"
assert s.count(a)==1;s=s.replace(a,b)
(dist/'historical-records-v140.mjs').write_text(s)
