# β155：大規模名簿・日誌の隔離性能検証とネイティブRLS検証改善（12/25 早朝）
通常版/実β・実DB・実データ・費用変更なし。実端末や商用サーバーの性能保証ではない。GitHub直前head 7cde81f のCI12/12成功。

## 隔離セットアップと再現
- Debian PG17.12を一時領域に展開。ネットワークはローカル127.0.0.1のみ、既存接続設定を継承しない。最新の退出/歴代/招待/名簿/日誌比較用catalog **371:30da79c1292ff48991ebb5f1d2350668** を独立replayで一致確認してから架空データを投入。
- 6チーム×1,003人＝6,018人、別々の選手/親/コーチ、チーム外の架空アカウント。3チームに120日分の日誌＋対象選手の長期記録・同日2件を含む362,160件、親共有は各チームの1人だけ。ID/名前/本文は完全合成。
- `python tests/beta155_scale_native.py /absolute/pg17/bin report.json` で再現。対象はβ155相当の名簿team/name・ID順200件ずつ offset 0〜1000 と、選手の日誌日付・ID降順200件／月内昇順。SQL上の行読取を測定し、HTTP/ネットワーク・画面の描画・スマホ通信は含まない。
- indexなし→名簿index候補のみ→両候補の順に同一の架空データでANALYZE/EXPLAIN ANALYZE BUFFERS各5回。各段階で24ケースの取得件数と全行・順序のSHA256を厳密比較。coach/選手/親共有あり/なし/別team/外部/匿名拒否、親共有解除・coach所属取消をトランザクション内で検証後rollbackし、結果同一。RLSが実際にactiveでないfixtureは中断する。

## 結果（中央値ms、各5回）
| 読取 | 現行schema | roster(index)のみ | 2 index |
|---|---:|---:|---:|
| 名簿最初の200人 | 16.41 | 4.26 | 3.86 |
| 名簿offset 200 | 18.59 | 17.88 | 17.20 |
| 名簿offset 400 | 21.27 | 16.19 | 18.97 |
| 名簿offset 600 | 18.44 | 17.91 | 15.92 |
| 名簿offset 800 | 16.47 | 17.46 | 17.61 |
| 名簿offset 1000 | 16.84 | 16.38 | 16.63 |
| 名簿全6ページ中央値の和（実画面時間ではない） | 108.03 | 90.08 | 90.18 |
| coach 日誌最新200件 | 36.32 | 32.85 | 33.46 |
| coach 日誌月内 | 10.60 | 10.46 | 10.30 |
| parent 共有日誌最新200件 | 38.16 | 39.49 | 40.06 |
| athlete 自分の日誌最新200件 | 46.99 | 45.22 | 47.67 |

- `(team_id,name,id)` 名簿indexで先頭pageは約74%短縮。初期200行のplanは全1,003件filter/sortから200行index scanへ。全6pageでは約17%のDB内時間短縮、現在のβは全page完了後に名簿描画するため体感改善は未検証。候補indexは6,018名時425,984 bytes（約416KiB）。
- 日誌の既存 `training_logs_athlete_date_idx(team_id,athlete_id,log_date)` が既に効いている。追加 `(team_id,athlete_id,log_date,id)` は約28MB増、今回の差はわずかで親/選手はむしろ微増。**日誌index追加は勧めない**。role別RLSの複雑さ・認可の安全性を維持する。
- 名簿候補は将来、大人数運用の実測や初期ページ描画改善が必要な場合の参考。小規模運用での無意味な実DB変更、追加index費用、未使用index削除、RLSの機械的な統合なし。どちらのindexも隔離fixtureだけに作成し、実環境へのmigrationは作成/実行しない。測定値とplanの縮約ログは [beta155-scale-native-results.json](./beta155-scale-native-results.json)。

## 重要な試験基盤の修正（実装・実βの漏洩ではない）
- 最初の隔離検証で、initdb直後にPG single-userでschemaをreplayすると、fixtureのathletes等がOID 13953, training_logs等が14048となり、RLSフラグtrueでも実際には保護が適用されなかった。新規の通常作成表はOID 16384以上でRLS active。PostgreSQL 17.12 [check_enable_rlsの実装](https://github.com/postgres/postgres/blob/REL_17_12/src/backend/utils/misc/rls.c#L48-L60) はFirstNormalObjectId未満のbuilt-in扱いの関係にRLSを適用しない。従来の一部nativeテストにも既にsentinel failureとRPC-onlyという明示的な制限があった。**実βの漏洩を見つけたという意味ではない。** 今回、実βには接続していない。
- fresh isolated clusterで正常postmasterを短時間起動して通常OIDを1件割り当てて終了してからschema replayする `Cluster.prime_normal_oids` を追加。schema/権限/関数hashの厳密fingerprintは変わらない。catalog-onlyのsingle-user試験は動作を変えず、role検証を行うランキングPostgREST、歴代・退出および今回のscale fixtureだけで使用する。
- 修正後に native PostgreSQL 17.12＋PostgREST 12.2.12のランキング実JWT/HTTPテストを **--rpc-onlyなしでPASS、raw diary RLS sentinel PASS**。親ランキング同意が生の日誌共有を許可しないこと、他チーム/偽JWT/旧共有APIの拒否を検査。歴代のnative TCP RLS sentinelと匿名/非所属・private表拒否、退出の最新前後catalog・一回receipt/失敗rollback/競合招待・他team拒否もPASS。退出にrole実行時RLS activeと他team名簿0件assertを追加。実アカウント・実データ操作なし。これまでのローカルRPC-only証拠と現在の厳密RLS証拠を区別する。
