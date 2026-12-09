#!/bin/bash
set -euo pipefail
umask 077
tag=easypanel/projects_upexflow/external-trade-landing:trade-analytics-r1-20261208
base=/etc/easypanel/projects/projects_upexflow/external-trade-landing
secrets=$base/secrets
stage=/root/deploy/trade-analytics-r1-20261208
mkdir -p "$secrets" "$stage" /root/deploy/backups
test -f "$stage/server.mjs"
test -f "$stage/landing/index.html"
# Do not replace any existing credentials. Generate only new product-scoped secrets.
for key in db-password ingest-key report-key intelligence-password; do
  f="$secrets/trade-$key"
  if [ ! -s "$f" ]; then openssl rand -hex 32 > "$f"; fi
  chmod 600 "$f"
done
pg=$(docker ps --filter name=projects_upexflow_products-db -q | head -1)
test -n "$pg"
dbpass=$(cat "$secrets/trade-db-password")
readpass=$(cat "$secrets/trade-intelligence-password")
# No password or SQL payload printed. Roles are restricted to this logical database.
for name in trade_analytics_app trade_intelligence_reader; do
  if docker exec "$pg" psql -U postgres -d postgres -Atc "SELECT 1 FROM pg_roles WHERE rolname='$name'" | grep -qx 1; then
    echo "Existing role $name; preserve"; 
  else
    if [ "$name" = trade_analytics_app ]; then pass="$dbpass"; else pass="$readpass"; fi
    printf "CREATE ROLE %s LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD '%s';\n" "$name" "$pass" | docker exec -i "$pg" psql -v ON_ERROR_STOP=1 -U postgres -d postgres >/dev/null
  fi
done
if ! docker exec "$pg" psql -U postgres -d postgres -Atc "SELECT 1 FROM pg_database WHERE datname='trade_analytics'" | grep -qx 1; then
 docker exec "$pg" psql -v ON_ERROR_STOP=1 -U postgres -d postgres -c "CREATE DATABASE trade_analytics OWNER trade_analytics_app" >/dev/null
fi
docker exec -i "$pg" psql -v ON_ERROR_STOP=1 -U postgres -d trade_analytics >/dev/null <<'SQL'
REVOKE CONNECT ON DATABASE trade_analytics FROM PUBLIC;
GRANT CONNECT ON DATABASE trade_analytics TO trade_intelligence_reader;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO trade_intelligence_reader;
ALTER DEFAULT PRIVILEGES FOR ROLE trade_analytics_app IN SCHEMA public GRANT SELECT ON TABLES TO trade_intelligence_reader;
ALTER ROLE trade_intelligence_reader SET default_transaction_read_only=on;
ALTER ROLE trade_intelligence_reader SET statement_timeout='10s';
GRANT SELECT ON ALL TABLES IN SCHEMA public TO trade_intelligence_reader;
SQL
echo 'Trade DB and roles provisioned.'
for key in db-password ingest-key report-key intelligence-password; do
  name="trade_analytics_${key//-/_}"
  if ! docker secret inspect "$name" >/dev/null 2>&1; then docker secret create "$name" "$secrets/trade-$key" >/dev/null; fi
done
# Save complete runtime specs privately, including rollback metadata.
docker service inspect projects_upexflow_external-trade-landing > /root/deploy/backups/trade-landing-before-analytics-20261208.json
docker service inspect ai-hub_upexflow-intelligence > /root/deploy/backups/intelligence-before-trade-20261208.json
python3 - <<'PY'
import json
for name in ('trade-landing-before-analytics-20261208','intelligence-before-trade-20261208'):
 s=json.load(open('/root/deploy/backups/'+name+'.json'))[0]['Spec']
 c=s['TaskTemplate']['ContainerSpec']
 print(name,'image:',c['Image'],'mounts:',[(m.get('Type'),m.get('Target')) for m in c.get('Mounts',[])],'secret names:',[m['SecretName'] for m in c.get('Secrets',[])])
PY
docker build -t "$tag" "$stage" > /root/deploy/trade-analytics-r1-build.log 2>&1 || { tail -25 /root/deploy/trade-analytics-r1-build.log; exit 1; }
echo "Built $tag"
