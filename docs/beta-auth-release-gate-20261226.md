# 認証不具合の再発防止・β公開前ゲート（12/26）

目的は実会員・保護者を再度テスターにしないこと。12/26の問題では、認証メールが開発用 localhost に遷移する設定、再送上限、別ブラウザでの回復手順、実際の8桁と画面の6桁制限が重なった。現在β235の認証・招待参加は実利用で個別復旧済み。すべての端末・メール事業者で将来の不具合が起きないという保証ではない。

## すべてのβ更新の公開直前（アプリ提供側のみ）
1. 最新のSites保存版ソース・公開URL・ハッシュと共同作業の有無を確認する。既存の現行認証差分・ユーザー指定文言を基点にし、ページ公開を承認範囲内に留める。本番/DB/Auth設定を勝手に変えない。
2. 実際に配信予定のローカル dist で **python scripts/check_beta_auth_release_v1.py <candidate_dist> --chromium <local_chromium>** を実行。ChromiumとWebKitの両方を必須とし、実メール、実招待、実Authには接続しない（架空のルーティングのみ）。失敗、旧版/スキップ、未取得ブラウザ、候補ハッシュ変化は公開停止。失敗時は原因修正と同じ候補の全再検査。証拠として成功行と index/artifact SHA256 を記録。部分実行は合格扱いしない。古いβ232の6桁制限はこのゲートで拒否される。
3. ブラウザ内の送信先は正しいβ origin、localhostではないこと。新規登録（選手・保護者）、既存パスワードのログイン（コーチ含む）、メール未確認/期限切れ、429時の待機・再送禁止、6桁/8桁（先頭0維持、7桁拒否）、誤コード・使用済み・別メール、別tab・中止、リンクでの回復、同じ本人アカウントで明示招待参加、重複/期限切れ/通信不明/ログアウト、他者データ非表示を既存の架空回帰で確認。
4. Auth/SMTP/テンプレート/DBの変更を伴う更新は、上のブラウザゲートに加え隔離GoTrue + Mailpitの6桁/8桁 CIを両方通す。DBの指定対象は使い捨てfixtureだけ。既存 accept_invite の架空権限・履歴保持・一回限りも確認する。サーバーの実設定を変更したり、OTP長を短縮したりしない。
5. 公開後に公開HTMLのハッシュと画面の確認をする。Auth設定差分がある時のみ、代表が管理する専用テストアカウント/受信箱へのテストを別途承認・実施する（費用0円）。実利用者・保護者への繰り返し試行要求禁止。実配信のエラーや制限値はテスト用の事実だけ報告、実メールを送り続けて上限確認しない。
6. もし不具合が発生したら追加送信・再登録を止め、同じアカウントの認証/所属を必要最小限で確認。既存データ削除・本人確認スキップ・管理者からの強制紐付け・権限緩和は禁止。元の安全な最新版を戻す時も他の改善を上書きしない。

## 実メール配信の確認は別（今回未変更）
β専用の管理画面で Site URL/Redirect URLs を表示のみ確認し、正しい https URL、許可リスト、SMTP・テンプレート・配信上限をチェックする。既存設定や秘密を外部記録に出さない。現在の外部メール供給元、他の受信先・実機、配信上限設定値はこの自動テストの対象外。新しいauth設定を実適用する前だけ、専用テスト受信先で1回限りの確認・復旧を行う。ユーザーのメール設定・費用・安全性制約を維持。

## 自動化の範囲
- 公開前ゲートは開発者が exact dist 上で実行する（Sitesプラットフォーム自体の強制ロックではない）。AGENTS.mdと作業指示に明記し、今後の変更で必ず実施する。
- 既存GitHub Actionsの隔離Authテストを6/8桁両方に拡張。公開repoの既存無料ランナーのみ、ネットワーク分離コンテナ・架空メール、秘密/実DB設定なし。CI結果を確認してからAuth関連差分を承認する。
- β235の公開はこの作業で変更しない。

## β235実行結果
- 2026-12-26 Chromium131 / Linux WPE WebKit26.5 の10テストファイル各エンジン全成功。実際のβ235 source 735ae03718c6b15baf8832995c4a52884172a17f のHTML SHA256 5ebfd567b8a7b5872b6b2ebbb87ecbaee4bc61112f686c1023eb9cbeafa608d1、全dist artifact SHA256 291a52d1146dcf5a87a1c4adab2be8abd3d06b90d9018a88747f4e0b84df2f84。
- 実際の旧β232 HTMLからの再現は6桁 maxlength でゲートが失敗。8桁UIのテストを必ず実行するフラグを採用し、歴史的検証の旧版分岐で合格することを禁止。
- Codex #117のフル登録/回復/招待架空試験を再利用。同一の独立GoTrue/Mailpit SQL検証はCIで6/8桁に分けて実行。CI完了を別途確認する。
- CI run 51919886429 at head e2951755bd52bbfce14d69b68b7997c9b3dd0dd1: isolated auth (6) job 160524403308 and auth (8) job 160524403633 both completed successfully. This proves the fixture GoTrue/Mailpit and same-ID registration/confirmation/recovery/invite/record-preservation/replay path for both lengths (not live external mail delivery).
- All 13 workflows on e2951755bd52bbfce14d69b68b7997c9b3dd0dd1 completed success. The new guardian-only β236 candidate also passed the exact-dist full auth gate independently; no real app writes.
