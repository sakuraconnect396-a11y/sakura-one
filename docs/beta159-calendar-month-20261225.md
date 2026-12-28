# 2026-12-25 β159 — 月間カレンダー月切替
- βのみ公開済: source b8e571d91e3468bb3d2e9f378576046e78a652ea, version appgprj_6b2380ffc6188191a9feb6bcc3224176~appgver_10b8f96677e081918ff20a2a1c932028, deployment appgdep_6b2dad23b6948191990da1f2737a74a5 succeeded。配信HTML内容照合済（Cloudflare付加のみ除外）。index sha256 0a262bc3c199bbe6c63e6ce08f9bfe058e206e311e9979cd2723c9cab9d6bfd3、SW sha256 47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579。
- 既存の前/翌月と表示年月をカレンダー直上に移動、文字ラベル・44px以上・幅320px/125%で見やすく。年間は前/翌年度維持。重複ボタンは作らず既存の month state と refresh を利用。年/年度またぎ、うるう年の日数計算等は既存Dateアルゴリズム。移動後にボタンへフォーカスを戻す。
- browser 合成: coach / athlete / parent、12→翌1→2→3→4、年度ロード、前年度へ戻る、年間表示、今日へ、横はみ出しなし。今日へ個人/月/年間/非共有5ケース、日誌カレンダー3役、年間スケジュール3役回帰合格。実機iPhone未検証。DB、通常公開版、ノート/SW、費用変更なし。
