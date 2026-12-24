# 歴代記録の接続準備（2026-12-24 20:15 JST）
実βのスキーマのみを読み取り確認。実利用者の記録・同意・氏名は取得していない。
PR #113 の新規隔離候補と、現用β（Site 126 / アプリ更新125）の差分。

## 発見した旧APIの権限
- 現用 `public.get_team_rankings(uuid,boolean)` は所属者を許可し、p_historical を無視して現役選手の氏名付き承認済み公式記録を返す定義。非公開設定に従わない旧入口が残っている。卒業者を返すとは断定しない。実利用者として呼び出していない。
- 現用βの index.html は ranking-share-v1.mjs を読み込み、同モジュールは新しい ranking_read_rows_v1 を使う。旧APIに依存する旧版は別途確認が必要。
- 既存 `drafts/protect_historical_competition_rankings.sql` を歴代記録候補より前に実行し、旧APIはコーチ限定（歴代=true は空）のまま守る候補にする。新歴代APIの全者同意/公開切替とは独立。本人の同意や実データを生成しない。
- 新旧APIの非コーチ拒否、旧コーチ現役表示/歴代空を架空PGliteで確認した。

## カタログ再現
`scripts/historical_records_release_catalog_v1.sql` は対象のテーブル、列、制約、索引、トリガー、RLS、ACL、関数定義ハッシュ、Authセッション契約のみ。
独立native PG17フルreplay初回 157:b2b1e1507553b3517dda6fa13b4a6cf2 と実β 157:f864e6e33ff1e6876955ddb75bc4bdf1 の差は旧ランキング関数1件だけ。実定義を**テスト専用**の `tests/fixtures/historical_beta_legacy_rpc_v1.sql` に再現、両者157:f864e6e33ff1e6876955ddb75bc4bdf1 の一致を確認。
旧関数保護＋歴代新規スキーマの独立native after 211:6aefbe5db0697388c89fe101129a28f6。before/after drift それぞれの全体rollbackを確認。
`python tests/historical_records_native_v1.py /path/to/native/bin /path/to/node_modules/pg --rpc-only`
でRPC/ACL拒否・空の新規同意テーブル・カタログguard再現（出力の /tmp/historical-guard-candidate.sql は**隔離候補のみ**）。
native TCPの row_security_active はロール非BYPASS・RLS有効にもかかわらず false を返す環境問題が残る。RPC/ACLの拒否は確認したが、実効RLS合格とは扱わない。--rpc-only無しはこの状態をリリース失敗として返す。実効RLSの別環境/実β安全sentinelが必須。
## 未完了 / 本番に適用しない
- 既存退会処理は親リンクを先に削除するため、新歴代同意が安全側で無効になる。退出処理とトランザクション順を整合し、許可済み履歴だけ保持する統合テストを次に行う。既に退出した選手へ推測で同意を追加しない。
- β実DBの旧API修正・歴代テーブル作成・実同意/公開は未実施。実データなし、費用0、本番変更なし。実際のリリースは最新カタログ、保護確認、互換確認およびオーナー承認後。
