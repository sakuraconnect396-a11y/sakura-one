# β270 コーチ本人限定の自由タイトル予定メモ（公開デモ・実保存OFF）

本人 22:12「時間と一緒にメモしたい」、22:15「個人○○でいい」、22:16「定期以外は文言も自由に」「うちが個人○○なだけ」。既存β254個人レッスン候補を実β269のカレンダーに適合させる。チームごとに予定名を自由に決められる。『個人けいた』等は入力例で固定接頭辞ではない。通常練習の拠点・定例表示や出欠内部処理は変更しない。既存登録予定はすでに予定名・開始時間をプレビュー表示するため（β251/255）、維持。

## 変更
- コーチ本人用の予定メモ：予定名（必須、80文字以内）、開始/終了日内時間、場所・メモ、関連選手は任意。選手未登録の個人指導や他のメモにも使える。上下カレンダーに **17:30 個人架空A** のような時間と自由タイトル。長いタイトルは月間セルのみ2行省略、タップで全文・時間・場所・メモを表示、編集・取消。月間と日別の入口は同じ。既存のチーム予定が入力途中なら保持し、メモは開いている入力を消さない。
- 確認済みのメモAPIが有効な場合にのみ日付タップで「チーム予定を登録」「自分だけの予定メモを登録」を選択。選手・保護者にはボタン、表示、API呼出、通知なし。表示と実際の権限を分離。
- **β270実アプリは data-coach-memo-v2=disabled。** 公開アプリはv2の読取・書込を一切呼ばず、現行予定登録の動作を維持する。デモ /demo-private-lesson-v1.html は架空データのみ、CSP connect-src none、再読込でリセット、実保存なし。候補動作を画面で検証するテストでのみフラグを有効にして全RESTをfixture化。接続済みと説明しない。
- `drafts/coach_lesson_memos_270_review.sql` はv2のレビュー用（既存v1草案は記録として維持、**両方を同時適用しない**）。別private表、title専用列、関連選手NULL可、その場合も本人所属coachesのみ。複合FK・現在の所属/本人/session/匿名JWT拒否、直接表権限なし、同時刻衝突・revision・既存ACK照合を維持。未連携で予定・日誌・出欠・月謝へ書かない。実DB/実利用者/通常本番/費用/実通知変更なし。
- 実適用前にはPCバックアップ、隔離復元で実catalog/権限/互換、レビュー、個別承認を確認。実DB用migrationは未作成/未実行。旧v1候補や既存の他コーチ/選手/保護者向け予定機能と混同しない。Codex #118の対象指定/固定曜日/原則参加とは独立。

## 再現と検証
```sh
python scripts/prepare_beta270_coach_memo_title_v1.py <exact-beta269-dist-copy>
SAKURA_TEST_ENGINE=chromium python tests/coach_memo_browser_beta270.py <dist>
SAKURA_TEST_ENGINE=webkit python tests/coach_memo_browser_beta270.py <dist>
python tests/coach_memo_demo_beta270.py <dist>
python scripts/check_beta_auth_release_v1.py <dist> --chromium "$SAKURA_TEST_CHROMIUM"
```
Native SQLは抽出Debian PostgreSQL17.12を127.0.0.1:55441の新規空クラスタ＋PG_NODE_CLIENT=pgで `node tests/coach_memo_native_beta270.cjs` を実行。自由タイトルと更新、80文字境界・改行・空白拒否、関連選手なし、本人/他coach/他team/選手/親/匿名/anonymousJWT/不正session/期限切れsession/直接表/所属失効、同時実行、冪等・古いrevisionの拒否に合格。テスト後クラスタ停止。実端末・実DBは未検証。

候補SQL SHA256 `6ec556d70519d383fa9d849571b4e569555ec80b54dbf3de13853dd0beaeb7f3`。最終HTML `d77924422395ceb0c0ccfd63519901b8578a83bc18428588627432aa185f7a72`、memo module `55d57cabb638444c9c557629513826cd1ab6065e3381f499a3bd4a4db3fcc958`、artifact `54442f975d19834a0d943b67cc9b5cce2cce750cb67f3fca131a0dde148b999f`。

ブラウザ検証：選手/保護者のメモDOM/APIなし、コーチ上下の選択導線・日付一致・自由タイトル/関連任意、長文編集・取消、ACK消失後再送なし、権限失効時のマーカー/詳細消去、未接続時非表示、**実配信フラグOFFのままv2 RPCが架空で利用可能でも読取/書込0件**。320px125%・390px200%をChromium/WPE WebKitで合格、390px通常を目視確認。公開デモも両engineで作成/編集/取消・リロード初期化・永続storageなし・外部通信0。既存β251自由な予定名/時刻/複数日、β252上下日付と未保存保護、β255拠点名を両engine三役で回帰合格。先行フラグなし候補では汎用fixtureの未知RPCで失敗したため、最終公開を明示OFFにして修正。旧候補は公開しない。
最終フラグOFFのexact dist認証ゲート Chromium/WebKit 計20件合格。
