#!/bin/bash
set -euo pipefail
umask 077
svc=projects_upexflow_mapa-analytics
tag=easypanel/projects_upexflow/mapa-analytics:central-r1-20261208
log=/etc/easypanel/projects/projects_upexflow/external-trade-landing/volumes/trade-landing-eventlogs/trade_arrivals.log
backup=/root/deploy/backups/mapa-analytics-before-central-20261208.json
test -f "$log"
test "$(docker service inspect "$svc" --format '{{.Spec.TaskTemplate.ContainerSpec.Image}}')" = easypanel/projects_upexflow/mapa-analytics:20261208-scroll-r1
docker service inspect "$svc" > "$backup"
docker service update --detach=false --no-resolve-image --image "$tag" --update-order start-first --update-monitor 20s --update-failure-action rollback \
 --secret-add source=trade_analytics_db_password,target=trade-db-password,uid=1000,gid=1000,mode=0400 \
 --secret-add source=trade_analytics_ingest_key,target=trade-ingest-key,uid=1000,gid=1000,mode=0400 \
 --secret-add source=trade_analytics_report_key,target=trade-report-key,uid=1000,gid=1000,mode=0400 \
 --env-add TRADE_ANALYTICS_ENABLED=1 \
 --env-add TRADE_ANALYTICS_DB_PASSWORD_FILE=/run/secrets/trade-db-password \
 --env-add TRADE_ANALYTICS_INGEST_KEY_FILE=/run/secrets/trade-ingest-key \
 --env-add TRADE_ANALYTICS_REPORT_KEY_FILE=/run/secrets/trade-report-key \
 --env-add TRADE_ANALYTICS_ARRIVAL_LOG=/var/log/trade-analytics/trade_arrivals.log \
 --mount-add "type=bind,source=$log,target=/var/log/trade-analytics/trade_arrivals.log,readonly" "$svc"
test "$(docker service inspect "$svc" --format '{{.Spec.TaskTemplate.ContainerSpec.Image}}')" = "$tag"
cid=$(docker ps --filter name="$svc" -q | head -1)
docker exec "$cid" wget -q -O - http://127.0.0.1:3000/healthz; echo
docker exec "$cid" wget -q -O - http://127.0.0.1:3000/v1/portfolios/350666871461151/products/trade-em-numeros/healthz; echo
echo 'Central production: both products healthy'
