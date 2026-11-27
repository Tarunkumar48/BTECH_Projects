# High CPU Usage — Runbook

## Severity: High
## Affected Services: api-gateway, user-service

---

### Symptoms

- CPU utilisation sustained above 90 % for more than 5 minutes.
- Increased request latency (p99 > 2 s).
- Health-check timeouts or intermittent 504 Gateway Timeout errors.
- Auto-scaler may be spawning additional replicas.

### Diagnosis Steps

1. **Identify the hot process**
   ```bash
   top -b -n1 -o %CPU | head -20
   # or inside a container:
   docker stats --no-stream
   ```
2. **Thread / goroutine dump** — capture a CPU profile for 30 s to pinpoint hot paths.
3. **Check for runaway regular expressions** — regex back-tracking on untrusted input is a common culprit.
4. **Review recent deployments** — correlate the spike with the last release tag.
5. **Look at GC pressure** — high GC frequency can masquerade as CPU load.

### Root Causes

| Cause | Likelihood |
|---|---|
| Infinite loop in business logic | High |
| Regex catastrophic back-tracking | Medium |
| Memory pressure → excessive GC | Medium |
| Sudden traffic spike (legitimate) | Low |

### Resolution

1. **Immediate:** Restart the offending pod / container to restore service.
2. **Short-term:** Scale horizontally (`kubectl scale deployment api-gw --replicas=4`).
3. **Long-term:** Profile, fix the hot path, add CPU alerts at 70 % threshold, and enforce load-testing before releases.

### Prevention

- Configure CPU-based HPA with a 70 % target.
- Run automated load tests in CI/CD.
- Set resource limits on all containers.
