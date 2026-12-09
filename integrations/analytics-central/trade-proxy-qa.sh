#!/bin/bash
set -euo pipefail
tag=easypanel/projects_upexflow/external-trade-landing:central-proxy-r1-20261208
base=/etc/easypanel/projects/projects_upexflow/external-trade-landing
c=trade-proxy-central-qa-20261208
tmp=$(mktemp -d /root/trade-proxy-qa.XXXXXX)
pg=$(docker ps --filter name=projects_upexflow_products-db -q | head -1)
id=613a0fdc-2da7-4f22-a965-b03e20261208
cleanup(){
 docker rm -f "$c" >/dev/null 2>&1 || true
 docker exec "$pg" psql -U postgres -d trade_analytics -c "DELETE FROM analytics_events WHERE visit_id='$id'" >/dev/null 2>&1 || true
 rm -rf "$tmp"
}
trap cleanup EXIT
install -o 1000 -g 1000 -m 0400 "$base/secrets/trade-ingest-key" "$tmp/ingest"
docker run -d --name "$c" --network easypanel-projects_upexflow --mount "type=bind,src=$tmp/ingest,dst=/run/secrets/trade-ingest-key,readonly" "$tag" >/dev/null
for i in $(seq 1 15); do if docker exec "$c" wget -q -O /dev/null http://127.0.0.1/healthz 2>/dev/null; then break; fi; sleep 1; done
docker exec "$c" wget -q -O - http://127.0.0.1/healthz; echo
docker exec "$c" wget -q -O /dev/null http://127.0.0.1/trade-analytics.js
for ev in page_view scroll_40 checkout_click page_exit; do
 body=$(printf '{"visit_id":"%s","event":"%s","campaign":"qa_central_trade","creative":"qa","channel":"qa","slot":"qa","scroll_percent":40,"active_ms":12000,"landing_version":"qa"}' "$id" "$ev")
 docker exec "$c" wget -q -O /dev/null --header='Content-Type: application/json' --header='Origin: https://trade.pressopen.digital' --post-data="$body" http://127.0.0.1/__analytics
done
n=$(docker exec "$pg" psql -U postgres -d trade_analytics -Atc "SELECT count(*) FROM analytics_events WHERE visit_id='$id'")
m=$(docker exec "$pg" psql -U postgres -d mapa_analytics -Atc "SELECT count(*) FROM analytics_events WHERE visit_id='$id'")
test "$n" = 4
test "$m" = 0
echo "Trade proxy -> Central -> PostgreSQL: $n events; MAPA cross-writes: $m"
docker exec "$c" ps | grep nginx
echo 'Nginx-only proxy passed real ingestion QA'
