#!/bin/bash
set -euo pipefail
umask 077
central=projects_upexflow_mapa-analytics
proxy=projects_upexflow_external-trade-landing
ctag=easypanel/projects_upexflow/mapa-analytics:central-r2-20261208
ptag=easypanel/projects_upexflow/external-trade-landing:central-proxy-r2-20261208
test "$(docker service inspect "$central" --format '{{.Spec.TaskTemplate.ContainerSpec.Image}}')" = easypanel/projects_upexflow/mapa-analytics:central-r1-20261208
test "$(docker service inspect "$proxy" --format '{{.Spec.TaskTemplate.ContainerSpec.Image}}')" = easypanel/projects_upexflow/external-trade-landing:central-proxy-r1-20261208
docker service inspect "$central" > /root/deploy/backups/analytics-before-dynamic-r2-20261208.json
docker service inspect "$proxy" > /root/deploy/backups/trade-proxy-before-dynamic-r2-20261208.json
docker service update --detach=false --no-resolve-image --image "$ctag" --update-order start-first --update-monitor 20s --update-failure-action rollback "$central"
test "$(docker service inspect "$central" --format '{{.Spec.TaskTemplate.ContainerSpec.Image}}')" = "$ctag"
cid=$(docker ps --filter name="$central" -q | head -1)
docker exec "$cid" wget -q -O - http://127.0.0.1:3000/healthz; echo
docker exec "$cid" wget -q -O - http://127.0.0.1:3000/v1/portfolios/350666871461151/products/trade-em-numeros/healthz; echo
docker service update --detach=false --no-resolve-image --image "$ptag" --update-order start-first --update-monitor 20s --update-failure-action rollback "$proxy"
test "$(docker service inspect "$proxy" --format '{{.Spec.TaskTemplate.ContainerSpec.Image}}')" = "$ptag"
curl -fsS --max-time 8 https://trade.pressopen.digital/healthz; echo
curl -fsS --max-time 8 https://trade.pressopen.digital/trade-analytics.js | grep -q 'trade-analytics-r2'
curl -fsS --max-time 8 https://upexflow.com/mapa/ >/dev/null
echo 'R2 collection deployed; both landing services respond.'
