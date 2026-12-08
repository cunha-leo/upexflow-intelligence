FROM nginx:1.27-alpine
COPY index.html privacidade.html tn-v9-demo-1.webp tn-v9-demo-2.webp trade-analytics.js /usr/share/nginx/html/
COPY default.conf.template start.sh /app/
RUN chmod 755 /app/start.sh
EXPOSE 80
HEALTHCHECK --interval=20s --timeout=4s --start-period=20s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1/healthz || exit 1
ENTRYPOINT ["/app/start.sh"]
