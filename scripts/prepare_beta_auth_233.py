"""Apply only to the verified beta232 output. Preserve the server's configured OTP strength."""
from pathlib import Path
import hashlib, sys

page = Path(sys.argv[1]) / 'index.html'
raw = page.read_bytes()
if hashlib.sha256(raw).hexdigest() != 'c84a5bc34efd02c5f01a120ab10846b76970d650bf980250d2b187c5ed3c83b1':
    raise SystemExit('Expected unchanged beta232')
html = raw.decode()
for before, after in [
    ('更新231・認証修正1', '更新233'),
    ('メールに記載された6桁の再設定用コード', 'メールに記載された再設定用コード（8桁または6桁）'),
    ('認証コード（6桁）', '認証コード（8桁または6桁）'),
    ('pattern="[0-9]{6}" maxlength="6"', 'pattern="[0-9]{6}([0-9]{2})?" maxlength="8"'),
    ('!/^[0-9]{6}$/.test(code)', '!/^[0-9]{6}([0-9]{2})?$/.test(code)'),
]:
    if html.count(before) != 1:
        raise SystemExit('Unexpected markup: ' + before)
    html = html.replace(before, after)
page.write_text(html)
