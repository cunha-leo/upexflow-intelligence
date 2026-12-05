# Deploy — UpexFlow Intelligence

## Projeto e serviço
- EasyPanel project: ai-hub
- App service: upexflow-intelligence
- GitHub source: cunha-leo/upexflow-intelligence
- Branch de homologação: develop
- Build path: /
- Builder: Dockerfile
- Container port: 8080
- Runtime: 1 replica, restart always
- Persistent volume: /app/data

## Domínio
- Host: intelligence.upexflow.com
- DNS A required: 72.61.2.64 (currently unresolved)
- HTTPS: Let's Encrypt
- Traefik route: `authelia-forward@file` (existing Authelia forward-auth middleware), requiring two_factor.
- Do not create a public route that bypasses Authelia.

## Environment
Copy the keys from .env.example into the EasyPanel service environment. Set the PostgreSQL password as a masked EasyPanel secret environment variable INTELLIGENCE_DB_PASSWORD (or mount a secret file and set INTELLIGENCE_DB_PASSWORD_FILE). The Meta read token can be supplied either as a masked EasyPanel secret environment variable MAPA_META_ACCESS_TOKEN or as a file mounted at /run/secrets/meta-marketing-read-token.

The service must run as UID 10001. Ensure the mounted credential files are readable by that UID.

## Database grants
The reader account is limited to SELECT on:
- public.analytics_events
- public.analytics_hotmart_events

It has no access to buyer or purchase tables, no DDL, no write permissions, and no membership in application roles.

## Release protocol
1. Build and deploy develop as a temporary homologation revision.
2. Confirm /healthz and /readyz.
3. Validate T03 Meta API values and exact-campaign landing events.
4. Test desktop and mobile behind Authelia.
5. Record image digest, Git commit and deployment evidence.
6. Only after acceptance, promote the tested commit to main and deploy production.
7. Keep previous image and EasyPanel deployment available for rollback.

No campaign settings, collector services, landing pages, checkout configuration, or commercial database schema are changed by this application deployment.
