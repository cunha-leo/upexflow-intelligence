# MAPA — T05 Brasil + T05 LATAM | Integração Intelligence e Multi-Carrinho
**Data:** 10/12/2026, BRT  
**Branch:** `feature/mapa-t05-br-latam-intelligence-20261210`  
**Base:** `87ba08c` (`origin/fix/trade-site-diagnostics-20261209`, inclui melhorias multiportfólio).  
**Status:** código de Intelligence implementado e testado localmente; **NÃO IMPLANTADO NA VPS** nesta execução por ausência de autenticação ao host e verificação do runtime atual. Não declarar produção homologada.

## Dois recortes inteiramente independentes

| | Brasil | LATAM |
| --- | --- | --- |
| Chave first-party/UTM | `mapa_criterio_t05_br_202612` | `mapa_criterio_t05_latam_202612` |
| Conta Meta | 1778865116534003 | 1778865116534003 |
| Campanha Meta | 120253102636340503 | 120253102958080503 |
| Conjunto | 120253102637010503 | 120253102959640503 |
| Ads | 120253103353010503 (Clayton), 120253103343250503 (Apresentadora) | 120253103368230503 (Clayton ES), 120253103375560503 (Presentadora ES) |
| Objetivo | Traffic / LPV | Sales / Purchase |
| Meta orçamento total | BRL 30 | BRL 60, CBO |
| LP | https://upexflow.com/mapa/ | https://upexflow.com/mapa-es/ |
| Hotmart produto | 9097865 | 9205660 |
| Oferta | eg4fhh9d | 9vxisdxo |
| Checkout comercial | BRL 37 | USD 7,90 |
| Código de origem no checkout | `ma` + adID | `ml` + adID |
| Padrão audience | Brasil 18–55 mobile FB+IG | mundial espanhol 18–55 mobile FB+IG, excl. BR SG TW IN MY TH |

**Importante:** gasto Meta em BRL não equivale a receita Hotmart em USD; não somar moedas nem comparar objetivos LPV/Purchase como se fossem iguais.

## Alterações técnicas

- `dashboard/meta_insights.py`: IDs Meta e criativos separados; leitura de LPV a partir de actions, indisponível quando faltam dados; anúncio desconhecido não é incorporado.
- `dashboard/campaign_scope.py`: whitelist de ambas UTMs + adIDs; consulta first-party filtrada por campanha; consulta Hotmart `product_id=9097865` para Brasil e `9205660` para LATAM; códigos `ma` e `ml` por mercado. Não inferir compra única de contagem de notificações.
- `dashboard/app.js` e `index.html`: dois recortes com nomes, seleção e marco inicial próprio; ambos rastreiam carregamento, tempo, rolagem, CTA e LPV quando houver fonte oficial; outras campanhas continuam acessíveis/históricas.
- `dashboard/ai_providers.py` e `server.py`: campanhas permitidas no escopo do copiloto e mensagens de disponibilidade.
- `dashboard/campaign-lab.js`: cruzamento e segmentações de T05 incluídos sob demanda, mantendo ressalva sobre diferentes objetivos e amostras pequenas.
- `tests/test_t05_separate_markets.py`: valida isolamento de anúncios e métricas, filtro produto Hotmart, prefixo xcod e rejeição de campanhas desconhecidas.

## Coletor first-party em produção (leitura HTTP pública, sem navegador)
Em 10/12, as duas LPs retornaram HTTP 200. Seus scripts `js/mapa-analytics-appfirst.js` compartilham o endpoint `/mapa/__analytics` e transportam `utm_campaign` e `utm_content`; ambos registram `checkout_click`, profundidade de rolagem e sessão. ES também registra `offer_click`. Isso demonstra presença do código, não completude da ingestão no DB para qualquer visita real. Verificar recepção/visibilidade no dashboard pós-deploy.

A LP ES atribui `xcod=ml<adid>` e BR usa `xcod=ma<adid>`. Este detalhe foi auditado no JS publicado; evitar copiar o mapeamento BR para ES.

## Multi-Carrinho n8n central
- Workflow único `8Kec6spIZNg1RPBf` — **ativo e publicado** no fim do trabalho: `activeVersionId=346ae0a0-b376-48a6-b1c3-6e4aef060274`, 40 nós.
- BR: oferta já existente `9097865|eg4fhh9d|BR`, preservada sem duplicação de sequência e sem apagar contatos. Copy app-first 3 e-mails PT-BR com comparação promocional R$ 197 → R$ 37. Mensagens aplicadas na camada de roteamento, sem modificar a linha legada da Data Table.
- LATAM: adicionada uma nova linha `9205660|9vxisdxo|LATAM` à Data Table de ofertas `ztpyhejREzWsVOBP` (inserção confirmada), em `es-419`, checkout ES e sender institucional existente. 3 e-mails em espanhol com comparação US$ 39,90 → US$ 7,90. `allowed_countries=['*']` com exclusões BR SG TW IN MY TH; idioma espanhol é segmentação Meta, o e-mail só segue Hotmart real da oferta ES.
- Cadência existente 2/24/72h, antes de cada mensagem consulta compra/opt-out; unsubscribe existente preservado; não foram enviados e-mails reais de teste.
- Roteamento positivo foi simulado localmente para BR, MX e US; países excluídos foram bloqueados; 3 e-mails e faixas promocionais verificadas por HTML. Não equivale a entrega SMTP, callback Hotmart real nem prova de pagamento.
- Não criar rota de carrinho diferente por ad set/campanha; a chave de recuperação é produto+oferta+mercado+email (BR preserva legado). Não repetir mensagens para mesmo comprador ao criar T06.

## Gates para implantação Intelligence
1. Reconciliar serviço `ai-hub/upexflow-intelligence` do EasyPanel: obter imagem/digest/branch/Git SHA reais; não construir direto em cima do `develop` antigo, nem substituir alterações recentes do Trade.
2. QA de build Docker/CI e teste com Postgres read-only, Meta token existente e Authelia; fazer snapshot e plano de rollback da imagem anterior.
3. Publicar commit de homologação; conferir `/healthz`, `/readyz`, painel BR/ES em tela real, ids corretos, status HTTP e timestamps.
4. Confirmar consultas de ambas UTMs na tabela first-party e `analytics_hotmart_events` por produto; dado ausente não deve virar venda zero confirmada. Cross-check Hotmart compra externa única, reembolso e QA do proprietário.
5. Confirmar descadastro/compra antes do segundo e terceiro e-mails usando eventos controlados da Hotmart (sem SMTP comercial para endereços reais durante QA).
6. Se houver mudança de tracking na landing, proceder pelo produto MAPA com versionamento e QA separado; nenhuma edição de página é autorizada por esta integração.

## Testes
- `python -m pytest -q tests --ignore=tests/test_ai_providers.py`: **58 passed**, 5 subtests passed; warning preexistente do pytest anyio.
- A suíte completa no Windows mostrou 4 falhas preexistentes em `test_ai_providers.py` por uso de `os.geteuid` (Linux-only) e uma expectativa antiga em `test_product_context.py`; a expectativa foi atualizada para incluir T05, restando o bloqueio Linux.
- `node --check dashboard/app.js`, `node --check dashboard/campaign-lab.js` e `compileall`: passaram.
- Não há homologação de resultados comerciais, Pixel Purchase real ou impressão de anúncios neste documento.

**Precedência:** este registro documenta implementação de código; estado da infraestrutura ao vivo prevalece para todas as afirmações de deploy/entrega.
