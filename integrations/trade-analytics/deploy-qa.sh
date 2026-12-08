#!/bin/bash
set -euo pipefail
base=/etc/easypanel/projects/projects_upexflow/external-trade-landing
tag=easypanel/projects_upexflow/external-trade-landing:trade-analytics-r2-20261208
tmp=$(mktemp -d /root/trade-qa.XXXXXX)
c=trade-analytics-qa-20261208
cleanup(){ docker rm -f "$c" >/dev/null 2>&1 || true; rm -rf "$tmp"; }
trap cleanup EXIT
for key in db-password ingest-key report-key; do
 install -o 1000 -g 1000 -m 0400 "$base/secrets/trade-$key" "$tmp/trade-$key"
done
docker run -d --name "$c" --network easypanel-projects_upexflow \
 --mount "type=bind,src=$tmp/trade-db-password,dst=/run/secrets/trade-db-password,readonly" \
 --mount "type=bind,src=$tmp/trade-ingest-key,dst=/run/secrets/trade-ingest-key,readonly" \
 --mount "type=bind,src=$tmp/trade-report-key,dst=/run/secrets/trade-report-key,readonly" \
 -e PORT=80 -e TRADE_ANALYTICS_DB_PASSWORD_FILE=/run/secrets/trade-db-password \
 -e TRADE_ANALYTICS_INGEST_KEY_FILE=/run/secrets/trade-ingest-key \
 -e TRADE_ANALYTICS_REPORT_KEY_FILE=/run/secrets/trade-report-key "$tag" >/dev/null
ok=0
for i in $(seq 1 20); do if docker exec "$c" wget -q -O /dev/null http://127.0.0.1/healthz 2>/dev/null; then ok=1; break; fi; sleep 1; done
if [ "$ok" != 1 ]; then docker logs "$c" --tail 30; exit 1; fi
echo 'QA health OK; Node and Nginx active.'
docker exec "$c" node -e 'Promise.all([fetch("http://127.0.0.1/"),fetch("http://127.0.0.1/trade-analytics.js")]).then(async ([p,j])=>{if(p.status!==200||j.status!==200||!(await p.text()).includes("c-site"))process.exit(1);console.log("QA landing, separate choice and tracker assets OK")}).catch(()=>process.exit(1))'
docker exec "$c" node -e 'const v="21c99cde-45ac-4e7c-9401-e1d41e3c5639"; (async()=>{for(const [event,scroll_percent] of [["page_view",0],["scroll_25",25],["scroll_30",30],["scroll_40",40],["scroll_50",50],["scroll_100",100],["engaged_10",100],["offer_click",100],["checkout_click",100],["page_exit",100]]){let r=await fetch("http://127.0.0.1/__analytics",{method:"POST",headers:{"Content-Type":"application/json","Origin":"https://trade.pressopen.digital"},body:JSON.stringify({visit_id:v,event,scroll_percent,active_ms:11000,campaign:"qa_trade",creative:"qa",channel:"qa",slot:"qa",device:"mobile",landing_version:"qa"})});if(r.status!==204){console.error(event,r.status);process.exit(1)}}const r=await fetch("http://127.0.0.1/__analytics",{method:"POST",headers:{"Content-Type":"application/json","Origin":"https://example.org"},body:"{}"});if(r.status!==403)process.exit(1);console.log("QA 10 events HTTP 204; foreign origin rejected")})().catch(()=>process.exit(1))'
pg=$(docker ps --filter name=projects_upexflow_products-db -q | head -1)
docker exec "$pg" psql -U postgres -d trade_analytics -Atc "SELECT event,scroll_percent FROM analytics_events WHERE visit_id='21c99cde-45ac-4e7c-9401-e1d41e3c5639' ORDER BY id"
count=$(docker exec "$pg" psql -U postgres -d trade_analytics -Atc "SELECT count(*) FROM analytics_events WHERE visit_id='21c99cde-45ac-4e7c-9401-e1d41e3c5639'")
test "$count" = 10
docker exec "$pg" psql -U postgres -d trade_analytics -c "DELETE FROM analytics_events WHERE visit_id='21c99cde-45ac-4e7c-9401-e1d41e3c5639'"
docker exec "$pg" psql -U postgres -d trade_analytics -Atc "SELECT has_table_privilege('trade_intelligence_reader','public.analytics_events','SELECT'),has_table_privilege('trade_intelligence_reader','public.analytics_events','INSERT'),has_table_privilege('trade_intelligence_reader','public.analytics_arrival_hourly','SELECT')"
echo 'QA passed; synthetic visit removed.'
