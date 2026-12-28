# β196 個別招待URL（従来の招待コードも使用可）
本人12/25 21:51「招待コードは必須？違う紐付け方ない？」、21:53「よろしく なかなかやってくれない選手もいて」。全選手の参加手順を短縮するため、コーチが従来の選手用/保護者用招待を発行後に「招待URLをコピー」を押せるようにする。選手/保護者はURLを開き、初めてなら登録、登録済みならログイン。招待コードは入力済みになり、現在のアカウントで参加することを本人が確認して「参加する」を押す。自動参加はしない。確認メールを別タブで開いたり元画面を閉じた場合は元の招待URLをもう一度開けば手入力不要。メールアドレス、パスワード、必要な確認メールは従来通り。

## 安全設計
- 既存 create_invite / accept_invite / revoke_invite をそのまま使用するため、選手/保護者の役割、チーム、対象選手、既存の期限・単回・取消を維持。別の招待を自動生成しない。URLを知る人は招待を利用できるため対象者本人に個別で渡す。全員共通URLや名前選択による自由紐付けは作らない。既存手入力コードは維持。URLはフラグメントのみでHTTP request path/queryに載せず、開いた時点でアドレスから消去。メモリのみ。同一コードをコピーできるので従来の取消でURLも失効。コピー操作は既存権限とログイン・カード状態を確認、失敗時は端末のコピー用欄へ。発行・コピー以外の実送付なし。
- ログイン前は受付案内と登録コードの事前入力だけ。ログイン成功した本人が参加操作を明示するまで accept_invite は呼ばない。登録後の自動入力は既存の登録メール一致チェックに限定し、別アカウントなら招待消去/再開案内。既存ログイン失敗時は同じリンクをメモリで保持してやり直せる。ログアウト・別招待中は勝手にコードを上書きしない。手入力変更ならリンク保持を解除。パスワード回復・通知deep link・通常ログイン・期限/取消・通信失敗の既存処理は変更しない。
- 実βの関数定義を読取catalog確認：accept_invite(uuid) hash 769d7773ef9fb9e5b6da30caff0a2571（uid/対象/役割/行ロック/used_at/revoked_at/expires_at/単回）、create_invite(uuid,uuid,text) f71aaecaf0cfd8eb984ffb3b38a8fcfe（在籍/コーチ権限/役割）、revoke_invite(uuid) 3ee9c7c9fbc897df06e568fe4c0415f7。匿名EXECUTEなし、既存関数/ACL変更なし。実選手・実保護者・実招待・実メール・実ログインの操作なし。

## 検証・再現
旧β195 Sites source d1de7ac8e66b24a7497375f8eb8e2babff1cbbb4、HTML SHA256 cc54106df0cf18669237de43f228f6ff96166ec942b5653f4ba92a679df0b7ce、復元版 appgver_f6f4de6232e481919b6cbe29c0ee47e7。候補HTML SHA256 464f08d651e9962d88c9adebaa41bb4dd0739dfbc7501d07576dd97efec6d51d。PR source と Sites source は別。
- `python scripts/prepare_beta196_invite_url_v1.py /path/to/beta195/dist`
- `SAKURA_TEST_CHROMIUM=/path/to/chromium python tests/beta196_invite_url_browser.py /path/to/dist`。Chrome/Linux WPE WebKit26.5 320px125%実βHTML旧候補・すべて架空通信：コーチ選手/親の個別発行とURLコピー、clipboard失敗時選択、同じコード/取消、ログアウト。旧はURL未入力。候補は既存選手/親ログイン・失敗後再試行、登録選手/親メール確認後同タブ/URL再開、異なるメールログイン拒否、無効形式、期限/取消等のサーバー拒否、ログイン済みURL、異なる参加コード上書き拒否、通知deep link、local/session storageに招待なし、URL path/queryに招待なし、参加を押すまでaccept 0、押した時だけ1、月謝は選手非表示。
- 既存β155登録・招待発行取消、β177 ACK喪失・未commit/兄弟/権限7群、β193無所属参加/所属未表示、parent_access、β179パスワード回復4群 Chrome回帰PASS。実メール確認の端末間動作・実iPhone・実Authは未実施。実βDB/API/RLS/本番・費用変更なし。
