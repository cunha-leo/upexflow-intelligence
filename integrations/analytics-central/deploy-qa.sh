#!/bin/bash
set -euo pipefail
tag=easypanel/projects_upexflow/mapa-analytics:central-r1-20261208
stage=/root/deploy/analytics-central-r1-20261208
mapa=/etc/easypanel/projects/projects_upexflow/mapa-analytics
trade=/etc/easypanel/projects/projects_upexflow/external-trade-landing
c=analytics-central-qa-20261208
tmp=$(mktemp -d /root/analytics-central-qa.XXXXXX)
cleanup(){ docker rm -f "$c" >/dev/null 2>&1 || true; rm -rf "$tmp"; }
trap cleanup EXIT
docker build -t "$tag" "$stage" >/root/deploy/analytics-central-build.log 2>&1
for k in db-password ingest-key report-key; do
 install -o 1000 -g 1000 -m 0400 "$mapa/secrets/$k" "$tmp/mapa-$k"
 install -o 1000 -g 1000 -m 0400 "$trade/secrets/trade-$k" "$tmp/trade-$k"
done
args=()
for p in mapa trade; do
 for k in db-password ingest-key report-key; do
  e="${p^^}_ANALYTICS_${k^^}"
  e="${e//-/_}_FILE"
  args+=(--mount "type=bind,src=$tmp/$p-$k,dst=/run/secrets/$p-$k,readonly" -e "$e=/run/secrets/$p-$k")
 done
done
docker run -d --name "$c" --network easypanel-projects_upexflow "${args[@]}" -e TRADE_ANALYTICS_ENABLED=1 -e TRADE_ANALYTICS_ARRIVAL_LOG=/var/log/trade-analytics/trade_arrivals.log --mount "type=bind,src=$trade/volumes/trade-landing-eventlogs/trade_arrivals.log,dst=/var/log/trade-analytics/trade_arrivals.log,readonly" "$tag" >/dev/null
for i in $(seq 1 20); do if docker exec "$c" wget -q -O /dev/null http://127.0.0.1:3000/healthz 2>/dev/null; then break; fi; sleep 1; done
docker exec "$c" wget -q -O - http://127.0.0.1:3000/healthz; echo
docker exec "$c" wget -q -O - http://127.0.0.1:3000/v1/portfolios/350666871461151/products/trade-em-numeros/healthz; echo
docker exec "$c" node -e 'const fs=require("fs");const base="http://127.0.0.1:3000";(async()=>{for(const [p,path] of [["mapa","/report"],["trade","/v1/portfolios/350666871461151/products/trade-em-numeros/report"]]){const token=fs.readFileSync("/run/secrets/"+p+"-report-key","utf8").trim();const r=await fetch(base+path+"?days=1",{headers:{Authorization:"Bearer "+token}});if(r.status!==200)throw Error(p+" report "+r.status);const d=await r.json();if(!d.summary)throw Error("missing summary");console.log(p+" real database report OK");}})().catch(e=>{console.error(e.message);process.exit(1)})'
echo 'Central candidate real database QA passed.'
