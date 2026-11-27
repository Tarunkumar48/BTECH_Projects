# API Latency Spike — Runbook

## Severity: High
## Affected Services: api-gateway, payment-service

---

### Symptoms

- p99 latency exceeds 2 000 ms (normal baseline: 200–400 ms).
- Increased timeout errors from upstream clients / load balancer.
- Dashboard shows latency spike correlated across multiple endpoints.
- Thread pool / worker saturation warnings.

### Diagnosis Steps

1. **Check downstream dependencies**
   ```bash
   curl -w "@curl-format.txt" -o /dev/null -s https://payment-api.internal/health
   ```
   Identify which dependency is slow.
2. **Review slow query logs**
   ```sql
   SELECT query, calls, mean_exec_time, total_exec_time
   FROM pg_stat_statements ORDER BY mean_exec_time DESC LIMIT 10;
   ```
3. **Distributed tracing** — find the slowest span in Jaeger / Tempo traces for the affected time window.
4. **Check for N+1 query patterns** — a single API call triggering hundreds of DB queries.
5. **Resource utilisation** — check CPU, memory, disk I/O on the affected service and its dependencies.

### Root Causes

| Cause | Likelihood |
|---|---|
| Slow downstream dependency (DB, 3rd-party API) | High |
| N+1 query pattern in new code | High |
| Missing database index | Medium |
| Network congestion / DNS resolution delay | Low |

### Resolution

1. **Immediate:** Enable circuit breakers on slow dependencies (timeout: 1 s, fallback: cached response).
2. **Short-term:** Add a Redis / Memcached caching layer for hot queries.
3. **Long-term:**
   - Fix N+1 queries (use eager loading / batch queries).
   - Add missing indexes (`EXPLAIN ANALYZE` the slow queries).
   - Implement request coalescing for duplicate concurrent requests.

### Prevention

- SLO alerting: p99 latency > 500 ms fires a warning; > 1 500 ms fires critical.
- Mandatory `EXPLAIN ANALYZE` review for new queries in PR checks.
- Load test critical paths before each release.
