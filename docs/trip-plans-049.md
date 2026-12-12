# 0.49 遠征・合宿の案内

年間・月間スケジュールでチーム共通の大会または合宿を開き、月間カレンダーの予定詳細にある「遠征・合宿の案内」から、初日の集合時刻、集合場所、移動、宿泊、持ち物を登録する。下書きは管理コーチが閲覧できる。公開する場合は集合場所が必要。

公開案内は既存の出欠に登録された在籍選手と、紐付けられた保護者に表示される。予定を中止すると、その案内は選手・保護者から閲覧できなくなる。出欠回答や通知は既存機能を使用する。引率者割当、参加費・領収書、宿泊予約、案内専用通知は後続。

## 移行と復旧

0.48適用済みの隔離DBで `psql -X -v ON_ERROR_STOP=1 -f drafts/trip_plans_049.sql` を実行する。既存予定・出欠のデータ更新はない。旧画面に戻す際にAPIも停止する場合は、管理者が次を実行する。既存の案内はDBに保持する。

```sql
REVOKE SELECT ON public.trip_plans_049 FROM authenticated;
REVOKE INSERT(team_id,event_id,meeting_time,meeting_place,transport,lodging,packing,published),
       UPDATE(meeting_time,meeting_place,transport,lodging,packing,published)
ON public.trip_plans_049 FROM authenticated;
```
