# Push worker integration acceptance checklist

Candidate SQL only; no live worker, cron, deployment or credentials are installed.

| Stage | Required result |
|---|---|
| Claim | Bounded eligible jobs, exact attempt number |
| Prepare | No network send; local failure may defer before ticket |
| Authorize | Exactly one ticket; false means no send |
| Send | One external request; no automatic HTTP retries |
| Finish | Report known success only; uncertain result is terminal |
| Maintenance | Bounded cancellation, aggregate counts only |
| Retention | Owner preview; explicit policy approval before deletion |

Before rollout, verify actual schema, backup/restore, legacy cron ownership and direct table grants. Run two concurrent workers against synthetic jobs; verify at most one ticket per attempt, revoked access, deleted message, disabled subscription, timeout, process crash, and ambiguous provider response. Confirm authenticated deep-link authorization and generic notification text. No production changes until these gates pass. The SQL ticket does not guarantee atomicity with an external provider.

Rollback requires stopping workers first and restoring a reviewed compatible schema; do not automatically requeue ambiguous sends. No additional paid service is authorized.
