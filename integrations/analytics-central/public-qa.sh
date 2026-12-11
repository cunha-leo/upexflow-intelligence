#!/bin/bash
set -euo pipefail
pg=$(docker ps --filter name=projects_upexflow_products-db -q | head -1)
mid=613a0fdc-2da7-4f22-a965-b04e20261208
tid=613a0fdc-2da7-4f22-a965-b05e20261208
cleanup(){
 for db in mapa_analytics trade_analytics; do
  docker exec "$pg" psql -U postgres -d "$db" -c "DELETE FROM analytics_events WHERE visit_id IN ('$mid','$tid')" >/dev/null
 done
}
trap cleanup EXIT
for p in mapa trade; do
 if [ "$p" = mapa ]; then url=https://upexflow.com/mapa/__analytics; id=$mid; origin=https://upexflow.com; else url=https://trade.pressopen.digital/__analytics; id=$tid; origin=https://trade.pressopen.digital; fi
 for ev in page_view scroll_25 checkout_click page_exit; do
  body=$(printf '{"visit_id":"%s","event":"%s","campaign":"qa_central_public","creative":"qa","channel":"qa","slot":"qa","scroll_percent":25,"active_ms":12000,"landing_version":"qa"}' "$id" "$ev")
  code=$(curl -sS --max-time 10 -o /dev/null -w '%{http_code}' -X POST -H 'Content-Type: application/json' -H "Origin: $origin" -d "$body" "$url")
  echo "$p $ev HTTP $code"
  test "$code" = 204
 done
done
for row in "mapa_analytics $mid $tid" "trade_analytics $tid $mid"; do
 read -r db own other <<<"$row"
 n=$(docker exec "$pg" psql -U postgres -d "$db" -Atc "SELECT count(*) FROM analytics_events WHERE visit_id='$own'")
 m=$(docker exec "$pg" psql -U postgres -d "$db" -Atc "SELECT count(*) FROM analytics_events WHERE visit_id='$other'")
 echo "$db correct=$n crossed=$m"
 test "$n" = 4; test "$m" = 0
done
docker exec "$pg" psql -U postgres -d trade_analytics -Atc "SELECT source,sum(requests) FROM analytics_arrival_hourly WHERE campaign='ads202' GROUP BY source ORDER BY source"
echo 'Public end-to-end QA passed; test records removed by cleanup.'
