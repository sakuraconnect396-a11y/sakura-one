# β231 認証修正1

対象は実機確認用 Sites β231（ソース 2fb7b8d）。GitHub の #113 a8094cb から分岐。既存データ・RLS・Auth 設定・SW は変更しない。SW はログインページをキャッシュしない。後続の更新では β231 全体を戻さず、差分を再検証する。

## 再現

β231 の隔離コピーに対し次を実行する。元ファイルの SHA256 が違えば停止する。出力 index.html の SHA256 は c84a5bc34efd02c5f01a120ab10846b76970d650bf980250d2b187c5ed3c83b1。

```bash
python3 scripts/prepare_beta_auth_231.py "$DIST"
export SAKURA_TEST_CHROMIUM=/usr/bin/chromium
for engine in chromium webkit; do
  for test in tests/beta{179,196,213,214,217,227,228,229,231}_*browser.py tests/recovery_otp_ui_candidate_browser.py; do
    SAKURA_TEST_ENGINE=$engine python3 "$test" "$DIST" || exit 1
  done
done
```

メール確認のリダイレクトでは URL 内の資格情報を破棄する。元の画面で通常ログインが必要。タブ終了・再読込後はセッションを復元しない。招待を保存領域に書かず、閉じた場合は元の URL を使う。未所属はエラーではない。本人のログイン後、コーチが対象と役割を照合した有効な招待を一つだけ使い、本人の「参加する」で accept_invite を呼ぶ。応答不明時は再実行前に本人の所属・選手紐付け・消費件数を再読込する。別の招待は勝手に使わない。

未確認エラーに限り登録確認を再送。新規登録・確認再送を60秒抑止し、メール送信の429では再設定も抑止。Retry-After が読めれば60秒〜24時間で使用。CORS で読めない場合も60秒待つ。端末側の抑止は補助でありプロジェクトの上限は別。自動再送なし。再設定コード欄はコードが届いた場合のみ。リンクは送信を依頼したブラウザで開く。

## メール切替前の条件

- [Supabase](https://supabase.com/docs/guides/auth/auth-smtp) 標準は2通/時、宛先制約もある。実値は要管理者確認。
- [Mailjet](https://www.mailjet.com/pricing/) 無料200通/日、6000通/月。[送信元確認](https://documentation.mailjet.com/hc/en-us/articles/360042759253-How-to-add-a-sender-address)が必要。[フリーメールは到達リスク](https://documentation.mailjet.com/hc/en-us/articles/19308800104091-Why-you-should-avoid-free-webmail-as-a-sender-address)あり。
- [Resend](https://resend.com/pricing) 無料100通/日、3000通/月。[外部宛にはドメイン確認が必要](https://resend.com/docs/knowledge-base/403-error-resend-dev-domain)。
- 独自ドメインなしなら [Brevo](https://www.brevo.com/products/transactional-email/) の無料300通/日を第一候補とする。送信元置換や審査の条件は既存の recovery-otp-candidate-20261226.md 参照。代表管理の送信元が利用でき、自宅住所が公開されず、課金なしで停止し、認証メールの委託を承認できる場合のみ接続する。追跡・リンク書換を無効にする。

β専用管理画面で旧SMTP・配信上限・有効期限・テンプレートを安全に保管。旧認証情報が復元できない場合は停止。送信元確認後にTLS対応のSMTPを設定し、上限は無料枠内で管理。コード長が6桁であることを確認し、Reset Password のみ次を適用する。共有OTP長を無断で短縮しない。

```html
<h2>SAKURA ONE パスワード再設定</h2>
<p>再設定画面に登録メールアドレスと次のコードを入力してください。</p>
<p><strong>{{ .Token }}</strong></p>
<p>コードは誰にも教えないでください。心当たりがない場合は操作不要です。</p>
<p>リンクを使う場合は再設定を依頼したブラウザで開いてください。どちらか一方のみ使用できます。</p>
<a href="{{ .ConfirmationURL }}">パスワードを再設定する</a>
```

代表のテスト用Gmailで新規確認・再設定の受信、差出人、住所非公開、コードの使い捨て、旧パスワード拒否、通常ログインとログアウトを確認する。別送でリンク経路も確認。失敗時は案内を止め、旧テンプレート・SMTP・上限を戻す。画面のみの問題は後続変更がなければ Sites 231 に戻し、後続版があれば本差分のみ逆適用。DB復元・SQL再実行・代理認証は不要。実機と外部配信の確認まで家族への操作依頼を保留。

## 復旧の通し試験

`bash tests/run_recovery_otp_candidate_v1.sh` は外部通信のない使い捨てネットワーク内で実行する。GoTrue と Mailpit で新規登録・未確認時の拒否・確認リンク・通常ログイン・上記日本語テンプレートの6桁・変更前パスワード拒否・再ログインを検証。/user で確認した架空ユーザーの UUID だけを隔離 PostgreSQL の authenticated ロールに渡す。βと定義を照合した accept_invite(uuid) を最小構成のテーブルで実行し、所属・選手・既存練習記録・使用者・再利用拒否を照合してロールバックする。PostgREST の JWT 検証、実環境の RLS 全体、Brevo・Gmail への配信はこの試験には含まない。

## βの管理者が確認する項目

1. Supabase の Authentication → Emails → SMTP Settings で既存設定を確認。設定済みなら上書きしない。未接続の場合のみ Brevo の SMTP & API に表示された SMTP サーバー・ログイン名と専用 SMTP キーを使用する。送信元確認・無料枠・追跡無効を確認してからポート587で接続。キーは管理画面間でのみ扱う。
2. Authentication → Rate Limits で認証メール総数を確認する。無料300通/日を他で消費しない前提なら当初は10通/時以下、同一宛先60秒以上を目安にする。他の用途・再試行も含めて無料枠で停止することを配信側で確認する。ログインやコード照合の制限は緩和しない。
3. Emails の Reset password に上記テンプレートを使用。Confirm signup の確認リンクは維持。登録済みユーザーをテスト用に流用しない。代表管理の専用受信先でのみ試し、Brevo の配信記録と受信箱、迷惑メール、実際のコード照合、再ログインまで照合する。配信成功の記録だけで受信済みとは判断しない。入力したコード、URL、秘密情報は報告・記録しない。

## β233 実配信で判明した桁数差分

βの団体Gmailテスト受信箱で登録確認・再設定の両方が受信トレイに到達。実際の再設定コードは8桁で、β232の6桁制限と不一致。上記の6桁は隔離試験の設定。サーバーのコード長は変更しない。8桁でのコード確認、テスト用パスワード変更、再ログイン、ログアウトをβ Auth APIで確認した。既存ユーザーや招待は使用していない。別の受信事業者や本人端末の確認は含まない。

β232のコピーに `python3 scripts/prepare_beta_auth_233.py "$DIST"` を一度実行。出力の SHA256 は c779b00a2733e466310799306154ad1b7c9b4b3224003dab480139e9cd55806c。6桁・8桁の文字列を先頭の0を含めて送信し、認証可否はサーバーに委ねる。7桁拒否と8桁の送信は tests/recovery_otp_ui_candidate_browser.py で確認。後続版に引き継ぐ際はβ232のまま上書きしない。β232に切り戻した場合は8桁を入力できないため既存のリンク経路を利用する。
