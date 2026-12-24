# 保護者の共有された振り返り（β91）
既存PR111の履歴部分をβ90へ限定統合。共有された提出済みを月間「2026年12月」などで表示、件数、本文と一覧それぞれの再取得、共有状況更新、44pxコントロール、長文折返し、権限エラーと通信失敗を区別する。
- 親の一覧は既存table/RLSで status=eq.submitted に絞り、本文を事前取得しない。既存team_id・athlete_idを選択列にも追加し、取得済み提出済みのscope/期間/キー/重複を確認してから表示。不一致は一覧全体をクリアして再取得。メモ・下書きは無視。
- 本文は既存reflection_load_052を開くたび取得、ID・チーム・選手・期間・対象キー・submittedを一致確認。非表示項目・共有権限がない本文・親コーチコメントを表示しない（従来の親閲覧範囲を維持）。イベント名の取得も元チーム限定、遅延応答・兄弟切替/タブ移動/ログアウトの古い結果を表示しない。
- docs/beta91-parent-reflections.patch は実β90 source a629e641 の dist/reflection-app-052.mjs に限定した差分（git apply --unidiff-zero、元ファイル厳密一致後のみ）。新しいDB変更、書込権限や選手本人の共有設定の変更はなし。
- tests/parent_reflections_beta91_browser.py：親の架空Auth/REST、204件提出済み＋メモ・下書き、200件途中失敗、一覧/本文403・不一致・取消、兄弟/イベント名/本文の遅延/タブ/ログアウト、320px125%、デモ。実DB・実選手・実端末は未使用。tests/reflection_real_auth.py には実親の新しい取得列と負テストを追記（隔離DBでCodexが後で実行するため。今は未実行）。
- Nodeのreflection単体88件合格、REFLECTION_PARENT_HISTORY_ONLYと新REFLECTION_HISTORY_ROLES_ONLY（Android Chromium）の親・選手・コーチ/共有解除・担当解除合格。全体training_planner_browser.py合格。
- 既存のreflection-052/browser.mjs全体実行は今回変更前v16と今回の両方で競技記録マラソンの旧連結テキストassert行556に同じタイムアウトを再現。後続テストは全体実行では未検証。親振り返りの新旧回帰、選手コーチ履歴の独立回帰、既存競技記録カードの個別テストで判断し、別途統合回帰の古いassert/実機能を照合すること。単にassertを削除しない。
