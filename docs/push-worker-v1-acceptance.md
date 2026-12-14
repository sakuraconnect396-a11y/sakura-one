# Push worker integration acceptance checklist

Candidate SQL and injectable server-side worker only; no live worker, cron, deployment or credentials are installed.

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

## Isolated worker checks

Run `node tests/push-worker-v1.test.mjs` for the offline provider simulation.
Run `python3 tests/push_concurrency_v1.py` as a non-root user with PostgreSQL 16+ tools and psycopg 3 for independent database connections. These checks use separate fixtures.

`drafts/push-worker-v1.mjs` accepts a server-only client with Supabase-style RPC results and a local `prepare(subscriptionId, signal)` callback. Preparation must bind the exact subscription and perform no delivery. Its returned function accepts a generic notice and abort signal, and must issue one request with redirects and retries disabled, returning a numeric HTTP status. No provider adapter is installed. A successful status means provider acceptance only.

Treat unresolved counts as requiring reconciliation. Never replay a batch on timeout. The next claim runs bounded queue maintenance which cancels attempts abandoned for 30 minutes, including final-attempt preparation failures. A worker without a confirmed ticket must never finalize another worker's attempt.

After installing the pinned dependencies with `npm ci --prefix tests/reflection-052 --ignore-scripts`, run `node tests/reflection-052/push-worker-db.mjs`. This connects the worker to the candidate SQL under the service role in a transient PGlite database. Only the provider is simulated. It checks the stored queue status and a subsequent claim, including a simulated crash after authorization.

## Notification entry

The root development worker (sw.js) displays fixed text and opens only its sibling index.html#notices. It ignores message text, URLs and user IDs from push data. Login and membership lookup precede navigation, and a pending invitation takes precedence. The notification list is fetched under the current session. The separate beta offline worker does not register these push handlers.

The mobile test suite simulates worker events and checks the landing page with synthetic accounts. Before release, verify actual notification delivery on installed devices, including a device shared by two separate accounts. Test revoked membership, OS permission withdrawal, subscription removal at logout, and lack of connectivity. Subscription enrollment, provider credentials and live delivery are outside this fixture.

Local logout independently closes displayed notices and requests browser unsubscription for the matching application scope and active worker. Both operations are best effort and stop before acting if another login has started in the same page. Browser rejection, concurrent tabs and server-side subscription invalidation still require verification. The browser fixture substitutes a registration without contacting a push service.

Across tabs, a successful authentication replaces a path-scoped random marker in local storage. It contains no account or credential information. Logout checks the marker before starting cleanup and after asynchronous lookups. A newer login or inaccessible storage prevents cleanup of an unverified subscription without delaying local logout. This cannot retract an unsubscribe request already submitted to the browser. The two-tab browser test covers both login orderings and quota errors. Real push service revocation remains a separate release check.
