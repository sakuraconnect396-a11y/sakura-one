# UX362 — 日誌編集時の既存「その他」天気を表示・解除可能にする

## 対象と再現
- 独立レビュー用 UX361（index SHA256 `87402555ff8d1284f8758f23677e652aa7fdf93074de04b14631919d392f6764`）。公開β314や正式候補#125への適用は行わない。
- 選手の「記録 → 練習日誌 → 過去の日誌 → 編集」で、架空の日誌に既存の正規値 `environment: {weather: "other", humidity: 0}` が保存済みの場合を再現。旧の閲覧側では「その他 ／ 湿度 0 ％」と表示されるが、編集フォームは4選択肢に限定され、選択済み0件。変更なしで保存すると画面上で見えない天気がそのまま送られる。これは隠れた既存選択値の問題であり、既存データ破損やDB側の誤保存を主張しない。
- `drafts/training_diary_environment.sql` は sunny/cloudy/rain/snow/other を許容済み。新しい種類、列、API、権限を追加しない。

## 修正
- 歴史日誌の初期値が other の場合だけ「その他」ボタンを既存の選択グループに表示し、選択中を aria-pressed と色で示す。1タップで明示解除可能。晴れ等へ変更する操作も既存のまま。新規日誌とその他以外の過去日誌は従来の4ボタンを保持。
- 追加ボタンの文字分断を避けるため、天気グループだけ文字倍率に応じ列幅を調整。共有の朝の体調5顔グリッドに変更なし。390px/200%の両engine画像で5語が縦に分断されず2列に折返すことを目視。320px/125%も各ボタンのラベル1行・その他操作領域44px以上・横はみ出しなし。
- 親は既存の共有対象日誌を閲覧するのみ、コーチ既存の日誌確認導線は不変。選手編集は既存RPCの架空fixtureで検証。

## 再現と検証
```sh
python -I -B -O scripts/prepare_ux362_diary_weather_other.py "$UX361_COPY"
unshare -Urn python tests/ux362_diary_weather_other_browser.py "$UX361" --baseline
unshare -Urn python tests/ux362_diary_weather_other_browser.py "$UX362"
unshare -Urn python tests/beta273_diary_environment_compact_browser.py "$UX362"
unshare -Urn python scripts/check_beta_auth_release_v1.py "$UX362" --chromium "$SAKURA_TEST_CHROMIUM"
```
ブラウザ各試験を Chromium と WebKit で個別に実施（WebKitは SAKURA_TEST_ENGINE=webkit）。新旧3役の合成検証：旧は other の選択表示0件・保存時に残存を再現、新は既存値の選択1件・解除で weather キーのみ省略・湿度0維持、別の既存値選択で sunny に変更。選択だけでは書込0、2回の明示保存は各1回のみ。新規フォームの4選択肢、両画面幅、親の読み取り表示、コーチ確認、ログアウトを確認。β273の環境入力・保存失敗復旧・未入力/不正値・3役回帰も両engine合格。最終候補の認証ゲートは両engine合計20/20、下記の正確なindexと成果物で合格。OS隔離/全リクエストfixture、lo送受信とも0。正規ハッシュ以外を Python -O でも拒否し入力不変。
- 最終 index SHA256: `685a34c022d86c579008560ae6d1073d6637bd8caf3d1636d453557dca310da9`
- 89ファイルの成果物ハッシュ: `271118a6e0a6463212b923bc60194f52d23c54e5c1edf7b1b1e3dcc916bb22a4`
- #125 head 645004f8 の4外部チーム画面overlayに天気グリッド/選択アンカーの直接変更なし。意味上の統合と実機/実Auth/実DBの検証は別。モコの独立draft #124のみ、配信・本番変更・費用・実ユーザー操作なし。
