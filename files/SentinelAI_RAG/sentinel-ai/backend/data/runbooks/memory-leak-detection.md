# Memory Leak Detection — Runbook

## Severity: High
## Affected Services: api-gateway, notification-service

---

### Symptoms

- Container memory usage grows linearly over hours / days without returning to baseline.
- OOMKilled events in Kubernetes (`kubectl get events --field-selector reason=OOMKilling`).
- Increasing GC pause times and frequency.
- Gradual latency degradation that resets after a pod restart.

### Diagnosis Steps

1. **Confirm the trend**
   ```bash
   kubectl top pod -n production --sort-by=memory
   # Look for pods consuming significantly more than their baseline
   ```
2. **Capture a heap dump**
   - **Node.js:** `kill -USR2 <pid>` or use `--heapsnapshot-signal=SIGUSR2`.
   - **Java:** `jmap -dump:format=b,file=heap.hprof <pid>`.
   - **Python:** `tracemalloc` module or `objgraph`.
3. **Analyse the dump** — look for large retained object graphs, growing caches, or un-disposed event listeners.
4. **Check for common patterns:**
   - Unbounded in-memory caches (no TTL / max-size).
   - Event listeners registered on every request but never removed.
   - Large buffers held across async boundaries.

### Root Causes

| Cause | Likelihood |
|---|---|
| Unbounded cache / memoisation | High |
| Event listener leak | High |
| Large object retained in closures | Medium |
| Native/C-extension memory fragmentation | Low |

### Resolution

1. **Immediate:** Rolling restart affected pods.
2. **Short-term:** Increase memory limits to buy time while investigating.
3. **Long-term:** Fix the leak — add TTL to caches, use `WeakRef`, remove stale listeners, and add memory canary tests.

### Prevention

- Enforce memory resource limits on all deployments.
- Alert at 80 % of memory limit.
- Periodic automated heap analysis in staging.
