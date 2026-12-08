#!/bin/bash
set -euo pipefail
service=projects_upexflow_external-trade-landing
tag=easypanel/projects_upexflow/external-trade-landing:trade-analytics-r2-20261208
base=/etc/easypanel/projects/projects_upexflow/external-trade-landing
stage=/root/deploy/trade-analytics-r2-20261208
test -f /root/deploy/backups/trade-landing-before-analytics-20261208.json
old=$(docker ps --filter name="$service" -q | head -1)
test -n "$old"
# Store only hourly aggregates, no raw request URLs, IPs, fbclid or UA in analytics DB.
docker logs --since 2026-12-08T03:00:00Z "$old" 2>&1 | python3 "$stage/backfill-arrivals.py" >/tmp/trade-arrival-aggregate-20261208.sql
pg=$(docker ps --filter name=projects_upexflow_products-db -q | head -1)
docker exec -i "$pg" psql -v ON_ERROR_STOP=1 -U postgres -d trade_analytics </tmp/trade-arrival-aggregate-20261208.sql >/dev/null
rm /tmp/trade-arrival-aggregate-20261208.sql
docker exec "$pg" psql -U postgres -d trade_analytics -Atc "SELECT COALESCE(sum(requests),0) FROM analytics_arrival_hourly WHERE source='server_backfill'" | sed 's/^/Historical ADS202 landing requests: /'
# Existing EasyPanel app, existing networks and volume remain unchanged.
docker service update --detach=false --no-resolve-image --image "$tag" \
 --update-failure-action rollback --update-monitor 30s --update-order stop-first \
 --secret-add source=trade_analytics_db_password,target=trade-db-password,uid=1000,gid=1000,mode=0400 \
 --secret-add source=trade_analytics_ingest_key,target=trade-ingest-key,uid=1000,gid=1000,mode=0400 \
 --secret-add source=trade_analytics_report_key,target=trade-report-key,uid=1000,gid=1000,mode=0400 \
 --env-add TRADE_ANALYTICS_DB_PASSWORD_FILE=/run/secrets/trade-db-password \
 --env-add TRADE_ANALYTICS_INGEST_KEY_FILE=/run/secrets/trade-ingest-key \
 --env-add TRADE_ANALYTICS_REPORT_KEY_FILE=/run/secrets/trade-report-key "$service"
current=$(docker service inspect "$service" --format '{{.Spec.TaskTemplate.ContainerSpec.Image}}')
if [ "$current" != "$tag" ]; then echo "Deployment rolled back: $current"; exit 1; fi
for i in $(seq 1 10); do
 if curl -fsS --max-time 6 https://trade.pressopen.digital/healthz | grep -q '"ok":true'; then break; fi
 sleep 1
done
curl -fsS --max-time 8 https://trade.pressopen.digital/healthz | grep -q '"ok":true'
curl -fsS --max-time 8 https://trade.pressopen.digital/ | grep -q 'id="c-site"' || { echo 'Landing HTML verification failed'; exit 1; }
curl -fsS --max-time 8 https://trade.pressopen.digital/trade-analytics.js?v=20261208-r1 >/dev/null
echo 'PUBLIC TRADE LANDING + COLLECTOR HEALTH OK'
