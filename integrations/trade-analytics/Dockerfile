FROM node:22-alpine
RUN apk add --no-cache nginx su-exec
WORKDIR /app
COPY package*.json ./
RUN npm ci --omit=dev && npm cache clean --force
COPY server.mjs /app/server.mjs
COPY landing/index.html landing/privacidade.html landing/tn-v9-demo-1.webp landing/tn-v9-demo-2.webp /usr/share/nginx/html/
COPY tracker.js /usr/share/nginx/html/trade-analytics.js
COPY landing/default.conf /app/default.conf.template
COPY landing/start.sh /app/start.sh
RUN chmod 755 /app/start.sh
ENV NODE_ENV=production TRADE_ANALYTICS_PORT=3000 TRADE_ANALYTICS_HOST=127.0.0.1
EXPOSE 80
HEALTHCHECK --interval=20s --timeout=4s --start-period=30s --retries=3 CMD wget -q -O /dev/null http://127.0.0.1/healthz || exit 1
CMD ["/app/start.sh"]
