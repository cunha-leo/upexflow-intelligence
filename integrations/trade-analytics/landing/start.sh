#!/bin/sh
set -eu
# Secrets mounted at runtime, not baked into the image.
key="$(cat /run/secrets/trade-ingest-key)"
case "$key" in ''|*[!0-9a-f]*) exit 1;; esac
[ "${#key}" -eq 64 ]
mkdir -p /run/nginx /var/log/nginx
touch /var/log/nginx/trade_arrivals.log
chown node:node /var/log/nginx/trade_arrivals.log
chmod 640 /var/log/nginx/trade_arrivals.log
mkdir -p /etc/nginx/http.d
sed "s/__INGEST_SECRET__/$key/g" /app/default.conf.template >/etc/nginx/http.d/default.conf
chmod 600 /etc/nginx/http.d/default.conf
nginx -t
# Confirm the source is not a default virtual host competing with this one.
su-exec node node /app/server.mjs &
api=$!
nginx -g 'daemon off;' &
web=$!
trap 'kill "$web" "$api" 2>/dev/null || true; wait || true' TERM INT
while kill -0 "$api" 2>/dev/null && kill -0 "$web" 2>/dev/null; do sleep 1; done
kill "$web" "$api" 2>/dev/null || true
wait || true
exit 1
