#!/bin/bash
set -euo pipefail
umask 077
svc=projects_upexflow_external-trade-landing
tag=easypanel/projects_upexflow/external-trade-landing:central-proxy-r1-20261208
backup=/root/deploy/backups/trade-landing-before-central-proxy-20261208.json
test "$(docker service inspect "$svc" --format '{{.Spec.TaskTemplate.ContainerSpec.Image}}')" = easypanel/projects_upexflow/external-trade-landing:trade-analytics-r2-20261208
docker service inspect "$svc" > "$backup"
docker service update --detach=false --no-resolve-image --image "$tag" --update-order start-first --update-monitor 20s --update-failure-action rollback \
 --secret-rm trade_analytics_db_password --secret-rm trade_analytics_report_key \
 --env-rm TRADE_ANALYTICS_DB_PASSWORD_FILE --env-rm TRADE_ANALYTICS_REPORT_KEY_FILE \
 --env-rm TRADE_ANALYTICS_INGEST_KEY_FILE "$svc"
test "$(docker service inspect "$svc" --format '{{.Spec.TaskTemplate.ContainerSpec.Image}}')" = "$tag"
curl -fsS --max-time 8 https://trade.pressopen.digital/healthz; echo
curl -fsS --max-time 8 https://trade.pressopen.digital/trade-analytics.js >/dev/null
cid=$(docker ps --filter name="$svc" -q | head -1)
docker exec "$cid" ps
echo 'Trade central proxy live'
