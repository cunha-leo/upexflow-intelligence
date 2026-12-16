#!/usr/bin/env bash
# UpexFlow VPS capacity probe — READ ONLY. No service restarts, deletes or builds.
# Example: bash scripts/vps_capacity_probe.sh 120 5
set -Eeuo pipefail

samples="${1:-120}"
interval="${2:-5}"
if ! [[ "$samples" =~ ^[0-9]+$ && "$interval" =~ ^[0-9]+$ ]] ||
   (( samples < 2 || samples > 720 || interval < 2 || interval > 60 )); then
  echo "Usage: bash scripts/vps_capacity_probe.sh [samples 2..720] [interval_seconds 2..60]" >&2
  exit 2
fi
if ! command -v docker >/dev/null 2>&1; then
  echo "Docker CLI unavailable; no changes made." >&2
  exit 1
fi

out="capacity-profile_$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -m 700 "$out"
chmod 700 "$out"
{
  echo "UTC=$(date -u -Is)"
  echo "uname=$(uname -srm)"
  echo "cpu_count=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo unknown)"
  uptime
  df -h /
  echo "=== Docker swarm services (read-only) ==="
  docker service ls --format '{{.Name}} | {{.Replicas}}' 2>/dev/null || true
  echo "=== Memory ==="
  free -m || true
  echo "=== Swap ==="
  cat /proc/swaps || true
} > "$out/baseline.txt" 2>&1

echo "timestamp_utc,container_name,cpu_pct,mem_used,mem_pct,pids" > "$out/containers.csv"
printf "timestamp_utc,load1,load5,mem_available_kb,swap_free_kb,cpu_psi_avg10,mem_psi_avg10,io_psi_avg10\n" > "$out/host.csv"

psi_avg10() {
  if [[ -r "$1" ]]; then
    awk '/^some / { for (i=1;i<=NF;i++) if ($i ~ /^avg10=/) {split($i,a,"=");print a[2];exit}}' "$1"
  else echo ""; fi
}
mem_kb() { awk -v k="$1" '$1==k":" { print $2;exit }' /proc/meminfo; }

for ((i=1;i<=samples;i++)); do
  ts="$(date -u -Is)"
  read -r load1 load5 _ < /proc/loadavg
  available="$(mem_kb MemAvailable)"
  swapfree="$(mem_kb SwapFree)"
  cpu_psi="$(psi_avg10 /proc/pressure/cpu)"
  mem_psi="$(psi_avg10 /proc/pressure/memory)"
  io_psi="$(psi_avg10 /proc/pressure/io)"
  printf '%s,%s,%s,%s,%s,%s,%s,%s\n'     "$ts" "$load1" "$load5" "$available" "$swapfree" "$cpu_psi" "$mem_psi" "$io_psi" >> "$out/host.csv"

  # Names only, not environment variables, command arguments, credentials or payloads.
  docker stats --no-stream     --format '{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}|{{.MemPerc}}|{{.PIDs}}'     2>> "$out/errors.txt" |
    while IFS='|' read -r name cpu mem mempct pids; do
      printf '%s,"%s","%s","%s","%s","%s"\n'         "$ts" "$name" "$cpu" "$mem" "$mempct" "$pids"
    done >> "$out/containers.csv" || true

  ps -eo comm,%cpu,%mem,rss --sort=-%cpu | head -n 13     > "$out/top_processes_${i}.txt" 2>/dev/null || true
  if (( i < samples )); then sleep "$interval"; fi
done

echo "Read-only profile completed: $out"
echo "Contains only performance data and container names. Review before sharing."
