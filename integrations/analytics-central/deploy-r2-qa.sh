#!/bin/bash
set -euo pipefail
stage=/root/deploy/analytics-central-r2-20261208
sed -e 's/central-r1-20261208/central-r2-20261208/g' -e 's/analytics-central-r1-20261208/analytics-central-r2-20261208/g' "$stage/deploy-qa.sh" > "$stage/deploy-r2-qa-runtime.sh"
bash "$stage/deploy-r2-qa-runtime.sh"
tmp=$(mktemp -d)
c=trade-dynamic-proxy-qa-20261208
trap 'docker rm -f "$c" >/dev/null 2>&1 || true; rm -rf "$tmp"' EXIT
printf '%064d' 0 >"$tmp/test-key"
chmod 444 "$tmp/test-key"
docker run -d --name "$c" --network easypanel-projects_upexflow --mount "type=bind,src=$tmp/test-key,dst=/run/secrets/trade-ingest-key,readonly" easypanel/projects_upexflow/external-trade-landing:central-proxy-r2-20261208 >/dev/null
for i in $(seq 1 10); do if docker exec "$c" wget -q -O /dev/null http://127.0.0.1/healthz 2>/dev/null; then break; fi; sleep 1; done
docker exec "$c" wget -q -O /dev/null 'http://127.0.0.1/?utm_campaign=qa_new_campaign&ad_id=120255555555555556'
docker exec "$c" grep -F '|200|qa_new_campaign|120255555555555556' /var/log/nginx/trade_arrivals.log
echo 'R2 candidate: new campaign HTTP arrivals validated.'
