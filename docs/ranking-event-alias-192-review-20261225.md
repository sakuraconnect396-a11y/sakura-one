# 選手公開競技ランキングの種目表記統一候補（未公開）
2026-12-25。β191の競技記録・PB・コーチランキングに続く、選手向け公開ランキングのサーバー側候補。**現在の公開βは191のまま。このSQLは実β・本番に未適用。** 本人PCのバックアップ・復元確認が未確認であり、先に半製品のUIを出さない。

## 再現と設計
従来の `ranking_event_options_v1` と `ranking_read_rows_v1` は元の種目文字列の完全一致で集計するため、架空選手3名が「１５００Ｍ」「1500」「1500m」を記録してもそれぞれが少人数になり非表示になる。
- β191の10グループの既知種目・単位の組み合わせだけを集計時に正規化する。例: 1500. → 1500m、走幅跳び → 走幅跳、５ＫＭ → 5km。
- 5000m と 5km、単位不一致、未知の種目、複数種目の誤入力は別。未知/不一致ラベルのSQLは完全に元文字列を維持する（β191のクライアント側の未知文字列trimより保守的）。
- 種目一覧と順位を同じ private helper で集約する。選手ID毎のベストを選ぶので同姓同名を混同しない。同順位、風、承認、公認、日程、競技区分、学年、チーム、在籍、本人・紐付け保護者の共有同意、公開設定、3人以上の既存条件は維持する。距離/カスタム指標、拠点、歴代記録の既存処理を変更しない。
- 既存RPCのpublic関数・引数・返却項目・権限は同じ。既存UIがRPCから返る種目と単位をそのまま選択して送り、署名も同じため、新規クライアント配信・新規公開APIは不要。旧クライアントにも同じ結果。private helperは anon/authenticated にEXECUTEを与えない。新たなテーブル/公開権限/個人情報項目は追加しない。保存済みの記録をUPDATEしない。
- 候補ファイルはレビュー専用。既に適用済みのランキングmigrationを再実行しない。観測した定義ハッシュ、RPCのEXECUTE、候補helper不在を事前検査。新ハッシュ・helper ACLを終了前検査。reverseも現候補ハッシュの完全一致時のみ、元の2定義に戻しhelperを削除する。前後はatomic。

## 出所と再現
- PR #113の直前 head 281c61d74f75c8c173ac65e5fd576f9cdb8be55f。Sites source 1c5d94791eb4d38eb701504fca9ae88ea7f13755 / β191 version appgver_d0b3ab8cc8ec81918c6dbadc256cfcf6 / HTML SHA256 614a97bf98c89723e69dbbea0505a47532f2c1ebdb187fc0e119a9708d8a942e / ranking-share-167.mjs SHA256 b7b36928dabbc531cd935fb329284ae16e9ed2e9f54aeab82382eb97c3b614ce。
- 実βへの読み取り専用catalog調査でpublic/private関数とACLを確認。archive独立再現 native PG17.12で既存ランキングbaseline 278 / 3d5de5846148fbbb743c320914416c28、対象の8関数ハッシュが厳密に一致。候補 private helper f365185d7df05666d283a3f8363ca646、event options 97e611b001923d7527175f6ad38b3dad、rows 8c4e8e6aaaac4b096658ab19ea58f451。新旧ガード・ACL、元データ保持、逆適用後元catalog/架空データ一致。
- `python scripts/prepare_ranking_event_alias_candidate_v1.py drafts/ranking_event_alias_192_review.sql` はレビューSQL/逆候補を生成するだけ。
- `python tests/ranking_event_alias_192_native.py /path/to/native/pg17/bin` — 隔離PG17.12。独立baseline、前後ガード失敗時rollback、実記録なし、正規化、元データ維持、逆適用。
- `node tests/reflection-052/ranking-event-alias-192.mjs /path/to/exact/beta191/dist/index.html` — 固定PGlite 0.3.15。449件の既知種目JS/SQL一致、同姓同名別ID、PB/同順位、単位/距離/未知名、承認/風/日付、3人floor、親同意失効、他team/親/coach/anonymous拒否、在籍失効、既存距離同一、旧APIとhelper拒否、元記録保持。既存 `team-ranking-visibility.mjs` 回帰も合格。
- `SAKURA_TEST_CHROMIUM=/path/to/chromium python tests/ranking_event_alias_192_browser.py /path/to/exact/beta191/dist` — 実β191 HTMLとJSを変更せず、全通信を架空API/SQLブリッジに置換。旧/候補の比較、coach公開、athlete種目選択・3人PB、parentランキング非表示、同意撤回後表示消去、ログアウト、320px125%。ChromeとLinux WPE WebKit 26.5で旧・候補合格。実iPhoneは未確認。
- native standaloneは実RLSの証明には使わない。PGlite/架空APIは実Auth/実iPhoneではない。実DBデータ/実アカウント/費用/本番変更なし。

## 残る安全ゲート
バックアップ・復元の確認、最新実catalog（ランキング以外の依存/ポリシーも含む）の比較、現行公開範囲と実ロール負テスト、実規模のクエリ性能と逆適用を別途確認するまで実β/通常版に適用しない。特に既知aliasをまとめた結果、既存同意済みの3名が揃う場合に初めて表示できることは仕様に合うが、同意・公開の条件を緩めてはならない。未確認のまま公開版を上げない。
