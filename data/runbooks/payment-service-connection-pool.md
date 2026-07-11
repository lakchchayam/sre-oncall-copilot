# Payment Service — Connection Pool Exhaustion

tags: payment-service, database, connection-pool, rollback

## Symptoms
- Error rate spike > 20%
- Logs: `Connection pool exhausted: max_connections=N`
- `db_connection_pool_usage` metric at 100%
- P99 latency > 4s

## Root Cause
Usually caused by:
1. Connection leak in recent deploy
2. Pool size misconfiguration under increased load
3. Slow queries holding connections

## Remediation

### Auto-safe actions (confidence > 85%)
1. **Rollback** to previous stable version if deploy within last 2 hours
2. **Restart** pods if no recent deploy (clears leaked connections)

### Manual actions
1. Increase pool size temporarily via config
2. Kill long-running queries on payment DB
3. Enable connection pool metrics dashboard

## Escalation
If rollback doesn't resolve within 10 minutes, page payments team lead.
