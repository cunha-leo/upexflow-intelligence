# Atualização canônica — MAPA LATAM no catálogo unificado (R10, 10/12 BRT)

**Status confirmado em produção:** ai-hub_upexflow-intelligence executa mapa-t05-latam-catalog-20261210-r10, health saudável. /api/catalog retornou T05 BR (market=br) e T05 LATAM (market=latam), ambas ACTIVE e destination_verified, e as consultas /api/catalog-scope de cada campanha responderam HTTP 200, Meta disponível e Analytics disponível, sem erros.

**Causa corrigida:** o catálogo dinâmico excluía a LATAM porque aceitava apenas a rota da landing BR; o destino upexflow.com/mapa-es/ agora é vinculado ao mesmo produto de apresentação MAPA, mas mantém sua identidade comercial própria: Hotmart 9205660, xcod ml + anúncio. Brasil segue Hotmart 9097865, xcod ma + anúncio. Campanhas com mistura de rotas ou destinos não verificados permanecem em quarentena. Backups e r9 para rollback preservados.

**Governança:** as imagens de landing Trade r5 e coletor central r4 não foram tocadas; o serviço Intelligence mudou somente três módulos da imagem r9 para r10. Fontes EasyPanel sincronizadas com o container e backup em /root/deploy/mapa-t05-latam-catalog-r10-build/HOST-SOURCE-BACKUP-BEFORE-R10. O gate atualizado em deploy/verify-production-sources.py deve passar antes de qualquer reconstrução.

Detalhes: [MAPA-T05-LATAM-DYNAMIC-CATALOG-20261210.md](MAPA-T05-LATAM-DYNAMIC-CATALOG-20261210.md).

---

# Estado vigente de produção — 10/12/2026 (MAPA + Trade)

**ATENÇÃO:** as seções históricas deste documento descrevem fases anteriores, NÃO o estado vigente.

- Intelligence ai-hub_upexflow-intelligence: imagem mapa-t05-br-latam-20261210-r9, saudável, MAPA Brasil e LATAM + Trade.
- Trade landing projects_upexflow_external-trade-landing: trade-hotmart-new-20261210-r5, 1/1.
- Coletor projects_upexflow_mapa-analytics: central-hotmart-trade-new-20261210-r4, 1/1.
- Fonte versionada da landing e do coletor corresponde aos arquivos efetivamente servidos (SHA256 confirmado).
- Antes do próximo deploy: comparar runtime, pasta EasyPanel e commit; confirmar credenciais/volume, executar testes, publicar imagem identificada, validar health/readback e rollback.
- Manifesto detalhado: [PRODUCTION-MAPA-TRADE-RECONCILIATION-20261210.md](PRODUCTION-MAPA-TRADE-RECONCILIATION-20261210.md).

---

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
- DNS A: 72.61.2.64 (created in Hostinger on 2026-12-05, TTL 300; verified against authoritative DNS and public resolvers 1.1.1.1/8.8.8.8).
- Domain marked primary in EasyPanel.
- HTTPS: Let's Encrypt resolver configured.
- Traefik HTTP/HTTPS routers include the existing `authelia-forward@file` middleware, requiring two_factor.
- TLS verification is still pending: the current handshake presents the EasyPanel fallback certificate (CN=Easypanel), not a trusted certificate for this host.
- Do not create a public route that bypasses Authelia.

## Environment
Copy the keys from .env.example into the EasyPanel service environment. Set the PostgreSQL password as a masked EasyPanel secret environment variable INTELLIGENCE_DB_PASSWORD (or mount a secret file and set INTELLIGENCE_DB_PASSWORD_FILE). The Meta read token can be supplied either as a masked EasyPanel secret environment variable MAPA_META_ACCESS_TOKEN or as a file mounted at /run/secrets/meta-marketing-read-token.

The service must run as UID 10001. Ensure the mounted credential files are readable by that UID.

## Database grants
The reader account is limited to SELECT on:
- public.analytics_events
- public.analytics_hotmart_events

It has no access to buyer or purchase tables, no DDL, no write permissions, and no membership in application roles.

## Current deployment state — 2026-12-05
- DNS record and EasyPanel custom domain are configured; public DNS resolves to 72.61.2.64.
- Authelia access rule is configured for the owner account with `two_factor`; unauthenticated requests redirect to `authai.upexflow.com`, while the global default remains `deny`.
- PostgreSQL reader role is constrained to SELECT on the two analytics tables, has no role memberships, and defaults to read-only transactions with a 10-second statement timeout.
- The Meta read token was validated locally against the selected T03 campaign, but its credential file has not yet been provisioned on the VPS.
- The PostgreSQL credential is present on the VPS and its login was verified; its EasyPanel file mount is still pending.
- The EasyPanel App service exists in `ai-hub`, but no Docker deployment is running yet. Do not treat this as released or promote to `main` until the credential mounts, trusted TLS certificate, `/readyz`, and live Meta checks pass.

## Release protocol
1. Build and deploy develop as a temporary homologation revision.
2. Confirm /healthz and /readyz.
3. Validate T03 Meta API values and exact-campaign landing events.
4. Test desktop and mobile behind Authelia.
5. Record image digest, Git commit and deployment evidence.
6. Only after acceptance, promote the tested commit to main and deploy production.
7. Keep previous image and EasyPanel deployment available for rollback.

No campaign settings, collector services, landing pages, checkout configuration, or commercial database schema are changed by this application deployment.
