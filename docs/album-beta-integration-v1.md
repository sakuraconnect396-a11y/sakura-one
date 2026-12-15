# Album beta integration boundary

The isolated session adapter accepts an authenticated Supabase client and a trusted transport. It does not deploy an endpoint or apply SQL.

- Identity must be a stable session/scope token replaced on logout, account change, membership change or team switch. Dispose the mounted session synchronously on those events.
- Transport reserve, transfer, finalize, abort and remove must independently authenticate and authorize each operation. Never expose service-role keys or grant browser access to private SQL functions.
- Remove must return true only after the trusted worker confirms object removal and quota reconciliation. On ambiguous failure refresh state rather than retry blindly.
- Before beta activation: restore backup in isolation, verify schema and grants, connect the actual worker, test coach/athlete/parent/unrelated/anonymous and revoked access, test upload and deletion lifecycle, and verify actual mobile browsers.
- No production changes or paid resources are authorized by this draft.
