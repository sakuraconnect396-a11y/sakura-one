# Beta database preflight — 2026-12-15

Read-only Supabase project discovery confirmed separate active production and sakura-one-beta projects. Only beta was queried.

Catalog query for public relations chat_rooms, chat_messages, team_messages_052, album_assets, album_items and albums returned zero rows. This does not establish absence of other differently named relations or RPCs.

Release gate: do not activate the new chat UI against beta until the intended schema and dependencies are reviewed, applied to beta only, and RLS plus role-specific authenticated REST tests pass. Preserve legacy history and verify backup/restore before any production migration.

No database writes, deployment, or project creation performed.
