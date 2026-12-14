# Ver.1.0 移行開始前の照合

2026年12月14日、PR #59 の 5fc606f を基準に本番の定義情報だけを照合した。アプリの行は取得していない。照合後に定義が変わり得るため移行前に再確認する。

1. `python3 scripts/check_v1_legacy.py` が出力する SELECT を読み取り専用で実行する。旧版の16テーブル・137列について名前、型、NULL制約、生成列かどうか、テーブルのRLS有効化を比較する。今回は差分なし。対象外テーブル、デフォルト値、生成式、キー、ポリシー内容、関数、権限、データ整合性の一致は保証しない。
2. `scripts/check_beta_schema_052.sql` で移行先の前提を確認する。今回は base_missing_or_unprotected。前提8項目と候補17項目が未達。team_locations、staff_permissions_040、health_access_history_040 と read_health_040 の対象シグネチャは存在しない。athletes.competition_category と training_logs の location_id、environment、session_kind も検査を通らない。confirm_monthly_fees の本体に FOR UPDATE がなく、候補版のロックを前提にできない。
3. **この状態で候補版を公開しない。** 0.40 を前提とする更新を直接実行しない。旧版との差分があれば先に差分を精査する。差分なしでも既存の tests/run_release_recovery_040.sh catalog は架空環境専用。旧版から0.35、0.36〜0.40、以降の順で復元と権限の検証に使い、本番にそのまま流さない。
4. 実際の移行には全対象の定義と権限の照合、承認済み差分と戻し手順、バックアップ復元の確認、個別承認が必要。移行後は旧版との不一致が正常なので、候補版のスキーマ検査と scripts/check_beta_access_052.sql および独立アカウントの操作検査で判定する。
