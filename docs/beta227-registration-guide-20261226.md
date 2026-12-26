# β227 登録の案内と確認メールから戻れない場合の案内（P0調査）

2026-12-26。実端末の確認メール操作で localhost:3000 に遷移し、表示できないとの報告。公開β226を読み取りで検査したところ、新規登録APIは正しい redirect_to（https://sakura-one-beta.sproutingchicory65.chatgpt.site/）を指定しており、HTMLに localhost:3000 はない。β用Authログは個人を特定しない集計のみで、signup 200・verify 303・localhostを含むrefererが存在。メール確認完了や個別アカウントの状態は未確認。Google/端末年齢制限がこの転送エラーの原因という根拠はない。

## 画面改善（認証の変更ではない）

- ログイン画面にはGoogleアカウント・ストア等のアプリインストール不要、ブラウザ・メールアドレス/パスワードで利用可能と明記。新規登録では受信可能なメール（Gmail以外可）、選手・保護者は別アカウントと案内。ホーム画面に追加は任意と明記。保護者が設定した端末の利用制限を回避する案内はしない。
- 確認メールを開いた後にページを表示できなければ、SAKURA ONEに戻る（招待URLの方は元の招待URLを開き直す）→既存のメール/パスワードでログインを試す。確認未完了ならログイン不能、同じメールで登録を繰り返さずコーチに相談。確認メールなしで入れる、あるいは確認済みだとは断定しない。
- 変更は表示文言・リリース番号のみ。認証・招待・確認メール発行・受領確認・コード寿命/取消/本人の明示参加・DB/RLS/PKCE・通常版・費用は変更しない。実ユーザーの操作/アカウント作成/確認メール発行なし。

## 根本原因の確認・β用設定修正の手順（未適用）

管理画面の認証設定へのアクセスが得られていないため、実際の設定値は未確認。本人に設定ページを案内済。Supabase公式: https://supabase.com/docs/guides/auth/redirect-urls 、https://supabase.com/docs/guides/auth/auth-email-templates 。指定の戻り先が未許可の場合は既定URLに戻ることがある。既定URLは初期値 localhost:3000 の可能性がある。

1. β専用プロジェクト sakura-one-beta（ueyiqauadzsghsvwchhj）であることをUIのプロジェクト名/refと照合。本番プロジェクトには触れない。Authentication → URL Configuration の Site URL と Redirect URLs の現値を確認し、安全な復元用記録を残す。
2. Site URL が誤ってlocalhostなら正しい公開βURL https://sakura-one-beta.sproutingchicory65.chatgpt.site/ に限定修正。Redirect URLs に同じ正確なURLがなければ追加。既存の必要な許可先は維持。広範なワイルドカード / 他origin / 未知URLを追加しない。確認メール/本人確認・パスワード保護を無効化しない。
3. 確認メールテンプレートで ConfirmationURL / RedirectTo の扱いを確認する。ハードコードされたlocalhost等、不整合が明確な場合のみ、正しい安全な確認リンクを使用するよう最小修正。テンプレート・設定に秘密値を記載しない。
4. 設定変更は本人の承認・権限・対象確認のもとで実施し、保存後再読取、正確な戻り先と他の設定が維持されたことを確認。なお旧メールのリンクは再利用できるとは限らない。既存アカウント・招待コードの状態を保ち、新規登録の連続試行を避ける。実際のメール検証は別途本人の許可を得て、本人/対象者が自ら操作する。確認状態・通知等の実証前に「根本修正済み」としない。
5. 不整合時の復元は記録した変更前値のみ対象βに戻す。DBや既存アカウントは変更しない。

## 検証

旧β226 source f51b775b9d2e07aa30ddb5edece243dae485c7c5、SHA256 37f174fcac6adf7141c37cc96842720e29cd19fd2da719bf0efc151cb98276e5。候補HTML SHA256 2719a4066f7bc721d7b244f7d311274c7a79723f3fbc57fb0ad9de5cb3015a11。
`python scripts/prepare_beta227_registration_guide_v1.py <dist>`。
`SAKURA_TEST_CHROMIUM=/tmp/chromium python tests/beta227_registration_guide_browser.py <dist>`。全リクエストを架空応答に差替。旧版に明示案内がないことを選手/親で再現。候補で同案内、招待URL事前入力、signupパラメータ不変、確認前拒否、元URLを開き直し、確認後ログイン成功時のみ本人の参加操作、未承認RPCなし、招待トークン永続化なし、ログアウト、320px/125%表示を確認。実確認メールのリダイレクト自体は検証対象外。

Chrome 131旧版/候補、Linux WPE WebKit 26.5候補、β155/177/193/196/197/198/213/214/179/217 Chrome回帰、inline JS 3部構文確認はいずれも成功。物理端末、実Auth設定、実メールの検証は未実施。
