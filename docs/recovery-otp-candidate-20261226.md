# 数字コードによるパスワード再設定候補（未公開・未接続）

2026-12-26。βの認証メール送信制限とメールアプリ内ブラウザ/Safariの混乱により個別復旧が遅延。オーナーは保護者への反復案内を止める方針。既に作成・メール確認された実アカウント、選手情報、記録、招待は変更しない。本人による実ログイン・招待参加の完了は未確認。個人名・メールアドレス・個別ID・実トークン・実招待をこの記録に含めない。

## 採用候補と安全範囲

既存β229のパスワード再設定画面を拡張する**隔離候補**。受信メールに6桁の再設定用コードがある場合のみ、登録メールとコードを入力して `POST /auth/v1/verify` に `type: recovery` として送信する。保護者がメール内リンクを同じブラウザにコピーする必要はない。実際のメールテンプレートは現状未変更。

- メール所有者が明示して入力したメールとAuthレスポンスのメールが一致した場合のみ、復旧専用の新しいパスワード入力を表示。通常アプリのログイントークンとして採用しない。URL、local/sessionStorage、ログ、ドキュメントへコードや回復トークンを追加しない。
- 新しいパスワードの更新も本人が明示して実行する。確認コードや更新操作だけで所属登録・招待消費をしない。通常のパスワード認証と既存招待受諾が引き続き必要。本人のパスワード、コード、セッションを管理者/コーチが受け取ったり偽装したりしない。
- 検証中の再送や重複操作を抑止。受け付けたコード交換の結果が遅れ、その間に別のタブの回復状態が更新・消費された場合は上書きしない。検証後のパスワードフォームも既存の同一世代ガードで失効する。閉じた画面、別アカウント、誤コード、使用済コードを拒否。リンクの通常PKCE、β229の送信制限保護を維持。
- 429やコード確認失敗時は再送を自動実行しない。確認可能な内容（メール、コード、期限）を表示。コードの成否・リンクの消費判断はAuthサーバーに委ねる。

## 実際の認証サーバーの独立確認

`.github/workflows/recovery-otp-candidate-v1.yml` の GitHub Actions（標準runner、公開リポジトリ、費用なし）で、disposable PostgreSQL17 + GoTrue v2.177.0 + Mailpit。ネットワークなしのコンテナを共有するloopbackのみ、外部メール送信なし。テスト用メールは `example.invalid`。PKCE recovery リクエストを送信して捕捉したメールに数字コードと確認リンクを含めるテストテンプレートを使用。誤コード、他メール、正しいコード、コード再利用拒否、正しい本人のpassword更新と旧password拒否、別のアカウントの旧password維持、別メールでの通常PKCEリンク/コード交換、リンク消費後のOTP再利用拒否を確認。run **51895928286**、commit **5dabec0161ff7d473a6544beebcb24a9a2628054** の `Run bash tests/run_recovery_otp_candidate_v1.sh` success。

このfixtureは実配信メールのテンプレート変更を示すものではない。実運用テンプレートをコードのみとする場合は以前のリンクからの復旧経路の扱いも事前に決める。リンクと数字の両方を貼るとリンク先読みで単回コードが消費される恐れは残るため、コード専用テンプレートを優先候補とし、変更前後に既存ユーザーが利用できることを隔離確認する。本人の実Auth・実メール・実機は未検証。

## 追加費用0円の接続条件と候補

- [Supabase公式テンプレート](https://supabase.com/docs/guides/auth/auth-email-templates)、[変更履歴](https://supabase.com/changelog/46599-changes-to-email-template-customisation-on-free-tier) では新規Freeプロジェクトの標準SMTP利用では編集制限があり、custom SMTP / Send Email Hook / paid plan が選択肢。βは後発のFreeプロジェクト。標準メール送信は公式上2件/時、実際に429発生したが現在のSMTP/制限設定は管理画面で未確認。Free planにはcustom SMTPが含まれる。[公式価格](https://supabase.com/pricing)、[SMTP設定](https://supabase.com/docs/guides/auth/auth-smtp)。
- 新規有料サービス・有料プランへのアップグレードを行わない。例として [Brevoの無料のトランザクションメール](https://www.brevo.com/products/transactional-email/) は300通/日、送信元確認が必要。[送信元の作成](https://help.brevo.com/hc/en-us/articles/208836149-Create-a-new-sender-From-name-and-From-email)。無料メールアドレスの送信元は認証できる独自ドメインと同じではなく、[アドレスが置換される](https://help.brevo.com/hc/en-us/articles/14925263522578-Comply-with-Gmail-Yahoo-and-Microsoft-s-requirements-for-email-senders)場合や配信承認・到達性の制約がある。アカウント開設、既存の送信元アドレスで承認されるか、契約・プライバシー、無料枠で送信が止まる設定は未確認。SMTP2GOは公式上新規登録に業務用ドメインのメールアドレスを要求。既存の所有ドメインが不明なため購入やDNS変更を勧めない。配信事業者への実ユーザー情報送付・設定・登録は本人の選択と承認なしに実施しない。
- 本来の運用は、正当な送信元の認証・送信数上限・隔離環境・アカウント列挙抑止を確認して、β用メールテンプレートを **`{{ .Token }}` の6桁コード**方式にする。実際のSMTP/メールテンプレート更新、変更前値の保存と復元方法、他メール種別の保持、通常本番へ影響なしを確認。実際の設定変更は未承認/アクセス未確認のため実施しない。
- [Supabase公式復旧コード仕様](https://supabase.com/docs/reference/swift/v3/auth-resetpasswordforemail)、[OTP失効の解説](https://supabase.com/kb/troubleshooting/otp-verification-failures-token-has-expired-or-otp_expired-errors-5ee4d0)。安全な本人証明を省略した管理者リンク発行/引渡し・パスワード強制変更・RLS緩和・実アカウントを削除して作り直すことは選ばない。

## 画面候補
旧β229 source a1041d35aca53a525c31daf9729581c52e6154af SHA256 ce7d213eb6ad679c84b0aaf7ac503234b336bc5e77aa1bfdb3f66938d29b1915。未公開候補 SHA256 bae8517df057fef912e83346083b892ca7ae5780e27a18e7669657961c750ecc。
`python scripts/prepare_recovery_otp_candidate_v1.py <隔離dist>` と `SAKURA_TEST_CHROMIUM=/path/to/chromium python tests/recovery_otp_ui_candidate_browser.py <隔離dist>`。
合成Auth応答で別ブラウザ、誤/使用済コード、返却メール相違、回復中の新しい他タブの要求、途中閉じ、パスワード更新だけにtoken使用、メール/コード/回復tokenの新規永続なしを検証。Chrome131候補、既存β179/217/228/229/196/193 Chrome回帰合格。実サイトはβ229維持。

Linux WPE WebKit 26.5（320px・125%）候補の4群も合格。inline JS 3部構文確認合格。
