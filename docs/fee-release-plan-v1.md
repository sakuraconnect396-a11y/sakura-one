# 月謝コース登録API：段階導入の事前照合（候補）
対象は「月謝コースを選択」に選択肢がない件。既存β108はコース0件の説明・更新導線が表示されているが、実DBへの登録APIは未接続。現在のカタログの再確認と隔離復元が先。画面だけ直して登録できると扱わない。

## 導入手順（Codex/オーナー向け、未実施）
- PCバックアップはオーナー担当。認証込みで隔離先に復元できたこと、対象DB識別子・PostgreSQL版・プロジェクト識別子を別途確認。一般公開DBには実行しない。実データや資格情報をテスト、Git、ログへ出さない。
- `node scripts/fee_release_plan_v1.mjs --catalog-sql` は読み取り専用のカタログSQLを標準出力するだけ。アプリデータ行は取得しない。管理者が承認済みの隔離DBで取得する。同一版/同一owner/role/設定の隔離基準（既知のschema-only migration履歴）から段階ごとのカタログを独立に作成し、すべてを `[{stage:0,rows:[...]},...,{stage:9,rows:[...]}]` にまとめる。現在のDB内容をそのまま期待値に採用しない。PG版差等も未知として止める。カタログ定義に秘密が入っていないか確認し、実環境の出力は非公開で管理。
- 順序: 0=基礎、1=weekly_attendance_090、2=sibling_fee_settings_v1、3=sibling_fee_issue_v1（ここまでが必須の既存基礎）、4=enrollment、5=course_price、6=deadlines、7=preview_breakdown、8=receipt_expected、9=family_course_age。履歴が順不同なら無理に順序へ合わせず、差異をレビューして別途隔離基準を作る。
- `node scripts/fee_release_plan_v1.mjs actual.json reviewed-reference.json next.sql` はローカルのファイルを読むだけ。既知の途中段階なら次の1段階だけ生成（既存出力は上書きしない）。全部済なら何も生成しない。基礎未導入/違う定義/余分なAPI/一部導入/権限、RLS、policy、制約、trigger、index等の差異ならコード55000の検証以前に生成を拒む。
- SQLの生成は実行許可ではない。別途承認済みの隔離DBでのみ、他のデプロイ・管理者DDLとの同時作業を停止し、ロック制限付き1トランザクションで適用。適用直前と直後のカタログを照合し、違えばロールバック。新しいカタログを読み改めて次段階を判断。すべて既存データに触らないDDL候補であり、実際のコース名や価格、割当、請求は登録しない。
- 実際のAuth/RLS、REST公開設定、キャッシュ更新、既存請求/設定・旧クライアントを確認してから画面切替を判断。Sakuraの価格は小学生1万/1.6万、中学生以上1.2万/2万、兄弟割2千/3千/4千だが、チーム設定であり移行SQLに入れない。
- これは対象カタログの厳格な差分検出であって、任意の外部関数からの漏えい、全体DBの安全性、実データ整合性、同時管理者DDL、実Authや料金を自動証明するものではない。実Native PGは未検証、PGliteを正式なnative referenceにしない。

## 検証
`npm run --prefix tests/reflection-052 test:monthly-fees`、追加 `fee-release-plan.mjs` は隔離PGliteの独立した２DBを使用。既知6段階の導入/再判定、未知8種類（grant、policy、RLS、同名異定義、trigger/index、片方のAPIのみ等）、重複カタログ、適用前に変更された場合、適用中の期待値不一致による巻き戻し、発行済み請求・既存コースUUID・割当に不変性。導入後に架空の親子コース/年齢区分同期、料金選手非表示、兄弟割、支払期限、プレビュー、発行、同ID再確認、受領/取消、保護者紐付け解除まで一続きで動かす。

## 12/24 11:51–11:55 JST：実β113への接続完了（6段階すべて導入済み）
- 最新β112で既存3段階のカタログ205構成、MD5 c66cfe0980d171d9a8c389ec39638ae5。独立repo schema+現β112ランキングtrigger+既存週次/反省/料金保護のレビュー済みplatform差分 `tests/fixtures/fee_beta112_reconciliation_v1.sql` で完全一致。差は旧3RPCのservice_role grant、既存親限定の4policy、4表のtable→column grant、月謝通知を保護者だけに出すnotify_fee_guardians_037/trigger。実データを読まず、既存保護を保持する。
- `tests/fee_native_beta112_v1.py` native PG17.12 2独立クラスタを構築、9段階参照と実βの既知3段階一致を検証。6段階の正確事前事後guard、前後不正ACL注入rollback、4表の既存コース/割当/期限/発行済請求を架空データで保全。native local RLS自身は先の異常があるためnative RLS証明としない。PGlite `tests/reflection-052/fee-release-plan.mjs` 8差・rollback・6段階既存行保全、親子共有・選手価格非表示・兄弟割/期限/発行再確認/受領取消・紐付け解除 PASS。
- `scripts/fee_release_live_negative_v1.py` による実ロールRLS active、架空非所属/匿名拒否sentinelを各段階の同一atomic transaction内に追加。本人の「保留しないで進めよう」指示の範囲でβ限定・非破壊API/権限強化の段階のみ適用。実DB ueyiqauadzsghsvwchhj に以下を順次適用SUCCESS、各状態read-onlyカタログ照合完全一致。**再適用しないこと**。実既存行の価格/割当/請求/受領を登録・更新・削除せず、本人PC最新完全バックアップは未確認・こちらでは作成していない。通常公開・本番DB未変更。
  - fee_beta112_guarded_stage_4 enrollment、209構成 b84326213f7fd4aefe86e5b116c4c915、SQL SHA256 defeb730d07ea1b47dfe5d5e5a5552b730109acb9ab15437c5a91aab65caae39
  - stage_5 course price、210 a1e402a89f7cc27f4989851978d52dfe、SQL 22a562849b1a8a1257b28bc55b49bfcc089678e4264eeca91478ec7cbefe6531
  - stage_6 deadlines、211 d2354023365fb2ea1d98ce6557fded74、SQL bb2ea4bc62c989c3a6c2f9e73278228e96606640ee529434942886923acef2b7
  - stage_7 preview breakdown、211 0b255e46efff69549b5d2626b028c533、SQL 76a5297eab760c7d4549c089a026557d067710fce08f4aa6545efd7a50bc9f0e
  - stage_8 expected receipt、213 580307d74fa5720ae073ce78f5cef225、SQL cc9b89462ac311494d990facd33a8254cada0bf1a0fa9b4660e3ccc7c0b89241
  - stage_9 family course age、216 16c3f1384a5c48f080741a8faadb69a4、SQL 83e45cb4e0289e45985846d179d4e54a39cb22d62d60da6e1ea9594ce3ba4f95
- 実β113 source 65669278a3e477ac4463e5780900c57851af09cd, version appgprj_6b2380ffc6188191a9feb6bcc3224176~appgver_dbf779db9d148191ba20b129522400b6, deploy appgdep_6b2c8985bf288191bce591e3ac90a94f succeeded。β112 sourceの2ファイル限定変更: 管理の「月謝管理・兄弟割」、コース/選手割当/価格/支払期限/兄弟割/発行前確認/受領・取消の既存候補モジュール接続、親子コース・年齢区分同期、未登録時コース設定へジャンプ。既存ランキング・日誌等は維持。index fbf0306d3d4375653434a926a154bd680e149f1ee81b7f45c95e07712162af5d、sw ecb79237cd9543f1d733a56b46d62d11d1f656b8ac9ec615b10d5ff8923a8930。公開HTTP200/footer113、CDN末尾scriptだけ差、SW/fee/ranking module exact、実anonymous enrollment REST HTTP401。最新実画面の隔離架空Auth/RESTで月謝設定・発行、受領取消、兄弟まとめ、親子同期、親明細、旧機能、選手金額非表示の7操作合格。実利用者ログイン操作/実機・実発行/受領は意図的に未検証。本人11:55通知URL https://sakura-one-beta.sproutingchicory65.chatgpt.site/?v=113 。実チーム設定は本人が管理画面から登録/確認。
