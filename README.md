# UpexFlow Intelligence

Plataforma interna de inteligência de marketing, aquisição, checkout e conversão da UpexFlow.

## Estado desta importação

Este primeiro commit preserva a versão local existente do MAPA Intelligence V3 como baseline rastreável. Ela ainda é uma aplicação local para Windows e não está pronta para exposição pública.

A migração para Linux/VPS, autenticação, acesso PostgreSQL somente leitura e operação móvel será feita na branch develop, com validação antes de qualquer promoção para main.

## Módulo inicial

- MAPA Marketing Intelligence: campanhas, anúncios, impressões, alcance, cliques, CTR e investimento.
- Landing Intelligence: visitas, engajamento, scroll, origem e jornadas.
- Checkout/Hotmart: eventos e indicadores comerciais, respeitando limites de atribuição.
- Leitura estratégica: interpretação dos indicadores sem alteração automática de campanhas.

## Fontes e limites

- Meta Marketing API: somente leitura, usando credencial de servidor.
- MAPA Analytics: eventos first-party armazenados no PostgreSQL da UpexFlow.
- Hotmart: eventos recebidos e dados agregados autorizados.
- Atributos de campanha devem permanecer isolados por identificador e janela temporal.
- Ausência de dado não pode ser apresentada como zero.
- Não atribuir compras a anúncios sem identificador de origem validado.

## Estrutura

- dashboard/: aplicação atual (backend Python + UI estática)
- deploy/: artefatos de publicação e roteamento
- docs/: arquitetura, decisões e runbooks

## Governança

- main: versão homologada para produção.
- develop: desenvolvimento e homologação.
- Segredos, tokens, arquivos .env, exportações XLSX, snapshots de visitantes e dados de compradores nunca entram no Git.
- Mudanças na Meta, Hotmart, landing, coletor first-party ou bancos comerciais ficam fora do escopo do dashboard e exigem autorização específica.
- Deploy em produção deve ter imagem versionada, health check, readback e rollback.

## Desenvolvimento local

Requer Python 3.13. O modo local atual está documentado em dashboard/README.md.

## Próxima etapa

Adaptar a aplicação para container Linux, autenticação Authelia, integração PostgreSQL read-only e domínio intelligence.upexflow.com.
