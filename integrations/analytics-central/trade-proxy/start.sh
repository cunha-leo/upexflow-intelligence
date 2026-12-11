#!/bin/sh
set -eu
key="$(cat /run/secrets/trade-ingest-key)"
case "$key" in ''|*[!0-9a-f]*) exit 1;; esac
[ "${#key}" -eq 64 ]
touch /var/log/nginx/trade_arrivals.log
chown 1000:1000 /var/log/nginx/trade_arrivals.log
chmod 640 /var/log/nginx/trade_arrivals.log
sed "s/__INGEST_SECRET__/$key/g" /app/default.conf.template >/etc/nginx/conf.d/default.conf
chmod 600 /etc/nginx/conf.d/default.conf
nginx -t
exec nginx -g 'daemon off;'
