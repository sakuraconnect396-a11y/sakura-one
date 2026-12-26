"""Apply only to a local copy of the reviewed beta220 bundle."""
from hashlib import sha256
from pathlib import Path
import sys

page = Path(sys.argv[1]) / 'index.html'
source = page.read_bytes()
if sha256(source).hexdigest() != '61391ec8ed2be96e97d4abbad6633a49caa14b0fb6f5b6a1c8a85b32576a430b':
    raise SystemExit('Expected beta220 HTML. Review newer changes before applying.')
html = source.decode()
# Offer reset only after a successful empty read, never during the first POST.
for old, new in [
    ("action.dataset.mode!=='home'||action.dataset.lock", "action.dataset.lock"),
    ("""   }else{
    $('joinStatus22').textContent='参加中のチームはまだありません。""",
     """   }else if(!joinRejected214){
    $('joinStatus22').textContent='参加中のチームはまだありません。受付結果は未確認です。時間をおいて参加状況を再確認してください。コーチに確認済みの場合はコードを入力し直せます。';
    showJoinReadback177('check',true);
    $('joinReset214').hidden=false;
   }else{
    $('joinStatus22').textContent='参加中のチームはまだありません。"""),
]:
    if html.count(old) != 1:
        raise SystemExit('Unexpected invite handler')
    html = html.replace(old, new)
page.write_text(html)
