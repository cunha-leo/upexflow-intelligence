# Correção — T05 LATAM ausente do seletor multiportfólio

**Data-base:** 10/12/2026 BRT (11/12 UTC). **Serviço:** `ai-hub_upexflow-intelligence`. **Branch:** `fix/mapa-latam-dynamic-catalog-20261210`.

## Falha reproduzida
Na interface unificada `https://intelligence.upexflow.com/trade.html#campaigns`, com portfólio **UpexFlow**, o seletor dinâmico mostrava T05 BR mas não T05 LATAM. A T05 LATAM já existia no seletor estático `/`, no banco e na API Meta.

O catálogo compartilhado (`dashboard/campaign_catalog.py`) aceitava somente a URL brasileira `https://upexflow.com/mapa/` para o produto MAPA. As peças reais LATAM usam `https://upexflow.com/mapa-es/`, por isso o registro cacheado era `product_key:null`, `association:unassigned`, excluído do retorno `campaigns[]`. Os dois IDs de anúncios ES estavam corretos e Meta tinha status `ACTIVE`.

## Correção de baixa superfície
- MAPA e Trade permanecem em seus respectivos portfólios e contas Meta, sem alterações de campanhas, conjuntos, anúncios ou criativos.
- Reconhecimento de destino estrito e explícito: `upexflow.com/mapa/` = **br**; `upexflow.com/mapa-es/` = **latam**. Domínio incorreto, rota semelhante, URL sem destino e campanhas misturando os mercados não recebem vínculo automático.
- `SCOPES` possui agora T05 BR `120253102636340503` e T05 LATAM `120253102958080503` entre os escopos registrados, preservando campanhas históricas e Trade.
- Consulta dinâmica `/api/catalog-scope` usa, para **br**, Hotmart `9097865` e `xcod=ma+ad_id`; para **latam**, Hotmart `9205660` e `xcod=ml+ad_id`. Trade segue em seu banco e identificadores próprios.
- O seletor `trade.html` não é hardcoded: lê `/api/catalog?portfolio=1626300369207995`. A nova sincronização da Meta precisa reconstruir o vínculo de destino e incluir os dois T05.
- Código de `trade.js`, dos coletores, das landings, dos webhooks, da Hotmart e do Multi-Carrinho não alterado.

## Segurança e rollback
- Guardar imagem anterior **`mapa-t05-br-latam-20261210-r9`** e backup do código EasyPanel antes de modificar a origem.
- Construir imagem **`mapa-t05-latam-catalog-20261210-r10`** apenas depois de QA sintético em Linux; conferir hash/código e rodar canário com dados descartáveis.
- `docker service update` somente com validação de que o serviço ainda roda r9 e healthcheck com rollback automático.
- Validar `/api/catalog` com as duas campanhas no mesmo portfólio; validar `/api/catalog-scope` retornando a campanha ES sem atribuição BR. Confirmar o Trade permanece saudável.
- Atualizar main/develop, documentação de deploy, `deploy/verify-production-sources.py`, Recovery e START somente após validação em produção.

**Status:** correção de código preparada e testes específicos aprovados; produção r9 preservada enquanto se executam QA, publicação controlada e readback.

## Resultado de homologação em produção — concluído

- Nova imagem: easypanel/ai-hub/upexflow-intelligence:mapa-t05-latam-catalog-20261210-r10.
- Docker Swarm: serviço ai-hub_upexflow-intelligence convergiu; container r10 healthy. /healthz, /readyz, /trade.html HTTP 200.
- API real Meta: /api/catalog?portfolio=1626300369207995 devolveu T05 BR e LATAM ativas, com association destination_verified, mercados br e latam.
- API comercial real: /api/catalog-scope HTTP 200 para ambas, errors:[], Meta disponível e Analytics disponível. Eventos Hotmart atribuídos no instante de readback: zero; não inventar vendas.
- QA Linux: 73 testes passaram. Canary independente simulou ausência de credenciais, confirmou ambas as campanhas e escopo ES HTTP 200. Nenhum outro serviço foi alterado.
- Origem EasyPanel: /etc/easypanel/projects/ai-hub/upexflow-intelligence/code/dashboard (portfolio_scope.py, campaign_catalog.py, catalog_scope.py) sincronizada por hashes após backup em /root/deploy/mapa-t05-latam-catalog-r10-build/HOST-SOURCE-BACKUP-BEFORE-R10.
- Rollback: imagem anterior r9 preservada, especificação do Swarm anterior em /root/deploy/mapa-t05-latam-catalog-r10-build/BEFORE-R10-SERVICE-INSPECT.json.

**A seção anterior marcada como código preparado/pending é histórica e foi superada por este readback.**
