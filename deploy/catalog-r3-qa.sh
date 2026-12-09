#!/bin/bash
set -euo pipefail
tag=easypanel/ai-hub/upexflow-intelligence:catalog-r3-20261208
c=intelligence-catalog-qa-20261208
tmp=$(mktemp -d /root/intelligence-catalog-qa.XXXXXX)
cleanup(){ docker rm -f "$c" >/dev/null 2>&1 || true; rm -rf "$tmp"; }
trap cleanup EXIT
install -o 10001 -g 10001 -m 0400 /etc/easypanel/projects/projects_upexflow/external-trade-landing/secrets/trade-intelligence-password "$tmp/trade-reader"
docker run -d --name "$c" --network easypanel \
 --mount "type=bind,src=$tmp/trade-reader,dst=/run/secrets/trade-intelligence-password,readonly" \
 --mount "type=bind,src=/root/.secrets/upexflow-intelligence/db-reader.password,dst=/run/secrets/intelligence-db-password,readonly" \
 --mount "type=bind,src=/root/.secrets/upexflow-intelligence/meta-marketing-read.token,dst=/run/secrets/meta-marketing-read-token,readonly" \
 -e TRADE_INTELLIGENCE_DB_PASSWORD_FILE=/run/secrets/trade-intelligence-password \
 -e INTELLIGENCE_DB_PASSWORD_FILE=/run/secrets/intelligence-db-password \
 -e MAPA_META_TOKEN_FILE=/run/secrets/meta-marketing-read-token "$tag" >/dev/null
for i in $(seq 1 15); do if docker exec "$c" python -c 'from urllib.request import urlopen;urlopen("http://127.0.0.1:8080/readyz",timeout=3)' 2>/dev/null; then break; fi; sleep 1; done
docker exec -i "$c" python - <<'PY'
import json
from urllib.request import urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode
base="http://127.0.0.1:8080"
def get(path,q=None):return json.load(urlopen(base+path+("?"+urlencode(q) if q else ""),timeout=60))
assert urlopen(base+"/readyz",timeout=10).status==200
assert "catalog-refresh" in urlopen(base+"/trade.html",timeout=10).read().decode()
for portfolio, account, product, campaign in [
 ("1626300369207995","1778865116534003","mapa","120253025750210503"),
 ("350666871461151","1664444068796205","trade-em-numeros","120252891242400548")]:
 c=get("/api/catalog",{"portfolio":portfolio})
 assert c["portfolio_id"]==portfolio and c["account_id"]==account
 print("CATALOG",product,c["status"],"assigned",len(c["campaigns"]),"unassigned",len(c["unassigned"]),flush=True)
 selected=next((x for x in c["campaigns"] if x["id"]==campaign),None)
 if not selected:
  print("BLOCKER",product,"known campaign not assigned after discovery",flush=True);continue
 q=dict(portfolio=portfolio,account=account,product=product,campaign=campaign,days=3)
 r=get("/api/catalog-scope",q)
 assert r["portfolio_id"]==portfolio and r["campaign"]==campaign
 print("SCOPE",product,"meta",(r.get("meta") or {}).get("available"),"analytics",(r.get("analytics") or {}).get("complete_aggregates"),"arrivals",(r.get("arrivals") or {}).get("total_requests"),"errors",r.get("errors"),flush=True)
 try:
  get("/api/catalog-scope",{**q,"account":"999999999999"})
  raise AssertionError("cross account not rejected")
 except HTTPError as e:assert e.code==400
print("Candidate isolation and HTTP routes verified.",flush=True)
PY
