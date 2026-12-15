# Chat v1 beta integration gates

- Keep legacy team_messages_052 RPC and history available until migration is verified.
- Mount the new contact panel only in the isolated beta build with explicit betaEnabled=true; use the existing authenticated request and membership provider.
- Dispose on logout, contact tab exit, and membership refresh. Never cache private API responses.
- Verify chat_rooms and chat_messages schema and RLS against beta before enabling.
- Exercise coach, athlete, parent, unrelated team, revoked membership and sibling accounts independently.
- Verify room switching, duplicate submissions, uncertain network results and history preservation.
- Do not publish to production until backup, migration and rollback checks pass.

Status: draft modules exist; actual beta integration and server verification remain pending.
