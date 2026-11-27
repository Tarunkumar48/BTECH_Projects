# Disk Space Critical — Runbook

## Severity: Critical
## Affected Services: All (host-level)

---

### Symptoms

- Disk usage alert fires at > 90 % on a production volume.
- Application fails to write logs, temp files, or database WAL files.
- Database enters read-only mode (`EROFS: read-only file system`).
- Container eviction due to ephemeral storage pressure.

### Diagnosis Steps

1. **Identify the largest consumers**
   ```bash
   df -h          # overall usage
   du -sh /* 2>/dev/null | sort -rh | head -20
   # Drill into the top offender:
   du -sh /var/log/* | sort -rh | head -10
   ```
2. **Check log rotation**
   ```bash
   cat /etc/logrotate.d/app
   logrotate -d /etc/logrotate.conf   # dry-run
   ```
3. **Find large files modified recently**
   ```bash
   find / -xdev -type f -size +100M -mtime -7 -exec ls -lh {} \;
   ```
4. **Check for deleted-but-open files** (space not reclaimed):
   ```bash
   lsof +L1 | grep deleted
   ```

### Root Causes

| Cause | Likelihood |
|---|---|
| Log rotation failure / misconfiguration | High |
| Temp file accumulation (uploads, exports) | High |
| Database WAL / archive growth | Medium |
| Core dumps filling disk | Low |

### Resolution

1. **Immediate:** Clean up safely
   ```bash
   # Truncate (not delete) large log files so the fd stays valid
   truncate -s 0 /var/log/app/app.log
   # Remove old temp files
   find /tmp -type f -mtime +2 -delete
   ```
2. **Short-term:** Expand the volume (AWS: `aws ec2 modify-volume`; then `growpart` + `resize2fs`).
3. **Long-term:**
   - Fix logrotate configuration (daily rotation, 7-day retention, compress).
   - Move cold data to object storage (S3 / GCS).
   - Set up disk usage alerts at 70 % (warning) and 85 % (critical).

### Prevention

- Enforce disk usage monitoring on every host/volume.
- Automated log archival to object storage.
- Set Kubernetes `ephemeral-storage` limits on pods.
