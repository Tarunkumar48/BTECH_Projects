# Database Connection Failure — Runbook

## Severity: Critical
## Affected Services: payment-service, auth-service, user-service

---

### Symptoms

- Application logs show `ConnectionRefusedError` or `too many connections`.
- API returns 500 errors on any database-dependent endpoint.
- Connection pool exhaustion alerts fire.
- pg_stat_activity shows connections stuck in `idle in transaction`.

### Diagnosis Steps

1. **Check connection count**
   ```sql
   SELECT count(*) FROM pg_stat_activity;
   SELECT max_conn FROM (SELECT setting::int AS max_conn
     FROM pg_settings WHERE name = 'max_connections') t;
   ```
2. **Identify idle-in-transaction connections**
   ```sql
   SELECT pid, state, query, age(clock_timestamp(), state_change)
   FROM pg_stat_activity
   WHERE state = 'idle in transaction'
   ORDER BY state_change;
   ```
3. **Network connectivity test**
   ```bash
   pg_isready -h db-primary.internal -p 5432
   telnet db-primary.internal 5432
   ```
4. **Check replication lag** — a lagging read-replica can cause stale reads or failover issues.

### Root Causes

| Cause | Likelihood |
|---|---|
| Connection pool exhaustion (leaked connections) | High |
| `max_connections` limit reached | High |
| Network partition between app and DB | Medium |
| DB server OOM or crash | Low |

### Resolution

1. **Immediate:** Kill idle-in-transaction sessions older than 5 minutes:
   ```sql
   SELECT pg_terminate_backend(pid) FROM pg_stat_activity
   WHERE state = 'idle in transaction'
     AND state_change < now() - interval '5 minutes';
   ```
2. **Restart connection pool** in the application (HikariCP reload, SQLAlchemy pool recycle).
3. **Increase `max_connections`** or add PgBouncer as a connection pooler.
4. **Fix connection leaks** — ensure all transactions are committed/rolled back in `finally` blocks.

### Prevention

- Set `idle_in_transaction_session_timeout = '60s'` in PostgreSQL.
- Use connection pool health-checks (validation query).
- Monitor `pg_stat_activity` with alerting at 80 % of max connections.
