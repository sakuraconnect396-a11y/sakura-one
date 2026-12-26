# β157 選手登録の種目・学年選択（12/25 08:25 JST）
本人08:20「種目は複数選択式にしよう」、08:23「学年も選択式に」。

- コーチの選手登録/編集の種目を分類別チェックに。短距離・中長距離・ハードル/障害物・リレー・跳躍・投てき・混成・ロード/駅伝/競歩＋その他追加。選択済みを上に表示、複数解除可、既存100文字上限維持。例「1500.3000」「800m.1500m」などの保存済み形式を選択表示に変換しつつ、選択自体を変えない限り保存する元の文字列はそのまま。未知登録済み項目を勝手に削除しない。
- 学年・所属区分は小1〜6、中1〜3、高1〜3、大1〜4、高専・専門学校、未就学児/大学院生/一般/実業団/マスターズ/その他/未設定。旧「中2」「中学2年」「高1」等は同じ選択表示、無変更時は元文字列のまま。未知登録済み学年も維持。選手一覧の学年/種目フィルタは1種目ずつ、既存複数種目の選手も一致。既存raceNames画面で登録種目の表示・個別照合も改善。
- Athletes.event/gradeの既存text列を利用。DB・実登録データ・通常本番変更なし。既存の種目別練習集計項目のサーバー側制限は現在の正確な文字列一致（旧仕様）のまま維持し、クライアントだけ解禁して保存エラーにしない。今後、複数種目の独立一致を全対応するには既存設定の保持とサーバー/クライアント双方の隔離検証が必要。
- coach権限・所属/退会手続き・未確認保存の二重送信防止・team/logout reset維持。選手/保護者はcoach登録画面非表示。架空320px/125%全3roleテスト `tests/beta157_athlete_events_browser.py` PASS、既存 grade/compoundイベント無変更の原値、編集・追加・削除・独自項目、単独種目と学年絞込、team変更・logout・横overflowなしを確認。β156全tab/β127home/diary calendar/β155 roster regression PASS。
- 実β157 published source **ca3a1ac0d83f2b787297f94bda80382572647e0b** version appgprj_6b2380ffc6188191a9feb6bcc3224176~appgver_914e1c9da3c08191837bf540c3904b01 deployment appgdep_6b2da9f0dc2c81919e3ebee9782107f5 succeeded。配信確認 index SHA 96ed4a325dff8095aee4a80a970b8f41c74b8779a50c01ba6ba38936c871b84f（CF末尾注入除く）、notes f7ec8158.../SW 47e897...変更なし。URL https://sakura-one-beta.sproutingchicory65.chatgpt.site/?v=157 。iPhone実機・実入力書込は未検証。
- 再現 `python scripts/prepare_beta157_multi_event_v1.py /path/to/exact-beta156-checkout`。
