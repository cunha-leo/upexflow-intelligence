#!/bin/bash
set -euo pipefail
tag=easypanel/ai-hub/upexflow-intelligence:trade-multiportfolio-r2-20261208
tmp=$(mktemp -d /root/intelligence-trade-qa.XXXXXX)
c=intelligence-trade-qa-20261208
cleanup(){ docker rm -f "$c" >/dev/null 2>&1 || true; rm -rf "$tmp"; }
trap cleanup EXIT
install -o 10001 -g 10001 -m 0400 /etc/easypanel/projects/projects_upexflow/external-trade-landing/secrets/trade-intelligence-password "$tmp/trade-reader"
docker run -d --name "$c" --network easypanel --mount "type=bind,src=$tmp/trade-reader,dst=/run/secrets/trade-intelligence-password,readonly" -e TRADE_INTELLIGENCE_DB_PASSWORD_FILE=/run/secrets/trade-intelligence-password "$tag" >/dev/null
ok=0
for i in $(seq 1 15); do if docker exec "$c" python -c 'from urllib.request import urlopen;urlopen("http://127.0.0.1:8080/healthz",timeout=2)' 2>/dev/null; then ok=1; break; fi; sleep 1; done
if [ "$ok" != 1 ]; then docker logs "$c" --tail 20; exit 1; fi
docker exec "$c" python -c 'import json;from urllib.request import urlopen;u="http://127.0.0.1:8080";p="/api/trade-scope?portfolio=350666871461151&account=1664444068796205&product=trade-em-numeros&campaign=ads202";d=json.load(urlopen(u+p,timeout=25));assert d["arrivals"]["available"],d["errors"];assert d["arrivals"]["historical_requests"]>=29;assert d["analytics"]["complete_aggregates"],d["errors"];print("Trade QA: historical",d["arrivals"]["historical_requests"],"new",d["arrivals"]["live_requests"],"measured visits",d["analytics"]["summary"]["visits"]);assert "portfolio-select" in urlopen(u+"/").read().decode();assert "Chegadas reais ao servidor" in urlopen(u+"/trade.html").read().decode()'
echo 'Intelligence candidate QA passed.'
