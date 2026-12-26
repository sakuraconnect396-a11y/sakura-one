"""Clarify email registration, optional installation and failed email return without changing Auth."""
from pathlib import Path
import hashlib,sys
p=Path(sys.argv[1])/'index.html'
assert hashlib.sha256(p.read_bytes()).hexdigest()=='37f174fcac6adf7141c37cc96842720e29cd19fd2da719bf0efc151cb98276e5'
s=p.read_text()
def rep(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
rep('<p class="muted">コーチ・選手・保護者共通です。登録済みの方は招待コードなしでログインできます。</p>',
    '<p class="muted">コーチ・選手・保護者共通です。登録済みの方は招待コードなしでログインできます。</p>\n<p id="registrationGuide227" class="muted"><strong>Googleアカウント・アプリのインストールは不要です。</strong><br>ブラウザでそのまま利用できます。メールアドレスとパスワードでログインします。</p>')
rep('<form id="register23">\n<label>メールアドレス',
    '<form id="register23">\n<p id="registrationEmailGuide227" class="muted">確認メールを受け取れるメールアドレス（Gmail以外も可）で登録してください。選手と保護者は別々のアカウントです。</p>\n<label>メールアドレス')
rep('<details id="install84"><summary>ホーム画面に追加する方法</summary>',
    '<details id="install84"><summary>ホーム画面に追加する方法（任意）</summary>\n<p>登録・ログインには追加不要です。端末の利用制限は保護者の設定に従ってください。</p>')
rep('確認メールのリンクを開いてから、登録したメールアドレスとパスワードでログインしてください。メールが見つからない場合は、迷惑メールフォルダと入力したアドレスを確認してください。登録済みの方はログイン、パスワードを忘れた場合は再設定へ進んでください。',
    '確認メールのリンクを開いてから、登録したメールアドレスとパスワードでログインしてください。リンクを開いた後にページを表示できない場合も、SAKURA ONEに戻ってログインをお試しください。確認が済んでいない場合はログインできません。メールが見つからない場合は、迷惑メールフォルダと入力したアドレスを確認してください。同じメールで新規登録を繰り返さず、入れない場合はコーチにご相談ください。パスワードを忘れた場合は再設定へ進んでください。')
rep("email_not_confirmed:'確認メールのリンクを開いてからログインしてください。メールが見つからない場合は、迷惑メールフォルダと登録したアドレスを確認し、それでも届かないときはコーチにご相談ください。'",
    "email_not_confirmed:'確認メールのリンクを開いてからログインしてください。メールが見つからない場合は、迷惑メールフォルダと登録したアドレスを確認してください。リンクを開いても確認できない場合は同じメールで新規登録を繰り返さず、コーチにご相談ください。'")
rep('更新226）','更新227）')
p.write_text(s)
