# MAPA T06 — Analytics unificado BR/LATAM (14/12/2026)

## Resultado publicado
- Serviço EasyPanel/Swarm: `projects_upexflow_upexflow-land` (1/1 no release).
- Imagem nova: `easypanel/projects_upexflow/upexflow-land:mapa-unified-20261214-r2`.
- Imagem anterior preservada para rollback: `easypanel/projects_upexflow/upexflow-land:mapa-t06-firstparty-20261213-r1`.
- **Única implementação JS ativa para ambos os mercados:** `https://upexflow.com/mapa/js/mapa-analytics-appfirst.js?v=mapa-unified-20261214-r2`.
- SHA-256 do script servido: `e929cd269be2f8066083ade9b11d5b4d310beb80c119da619f82774b06b8fa79`.
- BR `/mapa/` e LATAM `/mapa-es/` apontam para esse mesmo URL em seus HTMLs efetivamente servidos (bind mounts EasyPanel `files/2.txt` e `files/3.txt`).
- O JS anterior `/mapa-es/js/mapa-analytics-appfirst.js` ainda pode existir como arquivo legado montado, **não utilizado pelo HTML ativo**. Não ressuscitar essa implementação.

## Causa e escopo
O código antigo possuía duas implementações diferentes: BR não emitia `offer_click` e tinha rótulos de CTA por índice; LATAM emitia `offer_click`, reavaliava scroll depois da âncora e identificava CTAs pela posição real. Confirmamos que, quando uma rolagem é realizada num Chrome mobile, a API brasileira **já a recebia com HTTP 204**; zero scroll observado em poucas visitas comerciais não prova falha do coletor. A correção elimina a divergência estrutural **dentro do produto MAPA**; não se deve afirmar que todos os outros produtos compartilham o mesmo código.

## Contrato de evento
- Independência da coleta própria em relação ao Meta Pixel, mantendo opt-out explícito, GPC, sem cookies de publicidade ou fingerprint.
- `page_view`, `section_view`, `theme_view`, `engaged_10/30`, `scroll_start`, `scroll_5/10/25/50/75/90/100`, `offer_click` (âncora para a oferta), `checkout_click` (link Hotmart direto), `page_exit`.
- `offer_click` não é `checkout_click` e `checkout_click` não equivale a compra.
- `xcod=ma<ad_id>` no BR; `xcod=ml<ad_id>` na LATAM; código de oferta, idioma e origem preservados.
- Fallback de UUID efêmero por `crypto.getRandomValues()` quando `randomUUID` não existe.
- NENHUMA retroatividade para sessões que não geraram eventos.

## QA e evidências
1. Testes automatizados (Node JS) com core único: BR e LATAM emitiram `page_view`, `scroll_start/25/50`, `offer_click`, `checkout_click`, IDs de origem com prefixos distintos; GPC resultou em zero eventos.
2. Chrome mobile real, no domínio público, sem aceitar Pixel: ambos retornaram HTTP 204 para visitas, rolagem e oferta; nenhum `facebook.com/tr` observado.
3. Chrome mobile sem `crypto.randomUUID()`: ambos retornaram HTTP 204, inclusive em `checkout_click` disparado por teste sem abrir checkout.
4. GPC no navegador: zero requests próprios.
5. PostgreSQL `mapa_analytics.analytics_events`: `qa_i13_mapa`, `qa_i13_mapa-es` e testes de compatibilidade registraram `scroll_25`, `scroll_50`, `offer_click`, `checkout_click` conforme cenário. **81 eventos QA desta investigação excluídos**, verificação posterior `qa_remaining=0`.
6. Imagens/serviços de Intelligence R12, coletor R6 e PostgreSQL foram preservados; campanhas Meta, budgets e Hotmart não foram alterados.

## Rollback controlado
Os artefatos/backup foram retidos na VPS sob `/root/deploy/mapa-analytics-unified-20261214-r2/`, incluindo `service.before.json`, `br_html.backup`, `es_html.backup`, `es_js.backup` e `source_js.backup`. Antes de reverter, validar mounts e versão de produção; restaurar os HTMLs **e** a imagem em conjunto. Nunca usar backup como instrução automática de downgrade.

## Proteção contra regressões
- Uma mudança de analytics MAPA deve alterar somente a implementação canônica compartilhada e manter as duas páginas apontando para ela; nunca fazer cópias divergentes BR/ES.
- Validar Chrome mobile com GPC/opt-out, sem consentimento de Pixel, fallback de Web Crypto, navegador → HTTP 204 → PostgreSQL → Intelligence.
- Separar a contagem de cliques Meta, LPV Meta, visitas próprias, `offer_click`, `checkout_click` e compras Hotmart.
- A verificação de compras e recuperação multicarrinho ponta a ponta requer eventos Hotmart reais e não foi substituída por este QA.
- A fonte de referência geral permanece `LEIA-PRIMEIRO-ANALYTICS-E-CAMPANHAS.md`.

**Nota:** o código canônico em produção foi atualizado no diretório de build do EasyPanel `code/js/mapa-analytics-appfirst.js`, além da imagem versionada e dos HTMLs bind-mounted. Conferir versão efetivamente servida antes de outro deploy.
