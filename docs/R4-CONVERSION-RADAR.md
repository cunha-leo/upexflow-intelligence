# R4 — MAPA Conversion Radar (painel de qualificação observada)

**Data-base:** 05/12/2026 BRT  
**Branch:** \`feature/intelligence-r4-conversion-radar\`  
**Status:** implementação em desenvolvimento; **não publicada em produção**.

## Objetivo e onde fica

Módulo próprio **Radar de conversão** na navegação do UpexFlow Intelligence, entre Landing & jornada e Checkout & vendas. Complementa, sem substituir, o futuro Checkout Intelligence R4 completo nem o fluxo Hotmart já existente. Integra de forma conservadora dados de exploração da LP, interesse no aplicativo, primeiro clique no checkout e notificações comerciais atribuídas.

## Fonte e cálculo

A fonte é o **mesmo snapshot de campanha exata** de \`GET /api/campaign-scope\`, que consulta \`public.analytics_events\` em transação somente leitura com filtro \`campaign\`, \`since\`, \`days\` (1/3/7/14), ordenação \`happened_at ASC, id ASC\` e limite seguro de 20.000 eventos. Não foi criada nova SQL, tabela, credencial ou rede de API.

A agregação é calculada **antes** do limite de detalhamento de 120 visitas. Ela opera somente nas visitas com \`page_view\` e contabiliza cada \`visit_id\` uma vez. A função \`dashboard/conversion_radar.py::aggregate\` retorna **somente agregados**; o identificador da visita, URLs, xcod bruto e eventos individuais não entram no objeto Radar.

### Definição das métricas

- **Visitas:** \`page_view\` observado na campanha selecionada, não pessoas únicas.
- **Interesse no app:** visitas com evento \`app_interest_click\` em qualquer momento (não implica que seja antes do checkout).
- **Checkout após exploração observada:** primeira ocorrência de \`checkout_click\` na visita foi precedida por \`app_interest_click\`, \`engaged_10/30\`, \`scroll_25/50/75/90/100\` ou \`section_view\` **de seção nomeada além da primeira dobra**.
- **Checkout sem exploração anterior registrada:** primeiro \`checkout_click\` após \`page_view\`, sem um dos eventos anteriores. **Não significa que a pessoa não leu, não entendeu ou clicou só por curiosidade.**
- **Não classificável:** \`checkout_click\` anterior ao \`page_view\` na sequência disponível; nunca contar como clique precoce.
- **Interesse no app antes do checkout / seção antes do checkout:** indicadores adicionais observados antes do primeiro clique.
- **Por versão da LP:** comparação meramente descritiva; instrumentação e condições diferentes impedem inferência causal e equivalência a teste A/B.

**Alerta sobre \`section_view\`:** na instrumentação R5.9/R5.10.1, o evento é emitido por \`getBoundingClientRect\` quando uma seção aparece no viewport, inclusive \`topo\` na entrada. Portanto, \`topo\`, \`hero\`, \`dor\`, \`inicio\`, \`cabecalho\` e \`header\` são excluídos da evidência de exploração; uma seção sem \`slot\` reconhecível não é contabilizada como exploração. Mesmo uma seção profunda visível não é prova de leitura integral.

### Hotmart: não declarar venda sem deduplicação

A SQL existente de \`analytics_hotmart_events\` agrupa \`event_type, xcod\` com \`product_id=9097865\` e **xcods exclusivos dos anúncios da campanha**. O Radar apresenta contagem de notificações vinculadas e quantidade de notificações com \`event_type=PURCHASE_APPROVED\`. Não apresenta vendas únicas: \`approved_unique_purchases=null\`.

Uma aprovação pode gerar notificações repetidas ou coexistir com reembolso/cancelamento e não é conciliada com \`transaction_id\`. Também não se demonstra que todo clique levou ao carregamento efetivo do checkout. Valores da API comercial geral permanecem fora da atribuição por campanha.

## Integração com o copiloto

\`window.intelligenceScopeContext()\` expõe apenas contagens agregadas do Radar e aviso de que notificações não são compras únicas. \`GET /api/product-context\` faz projeção explicitamente permitida dos campos de Radar (contagens/versão/status agregado), descartando campos extras ou identificadores. Nenhum texto/áudio é enviado a provedor até consentimento explícito já existente no balão.

## Falha segura e versões

- Nova UI só mostra números se \`scope=exact_campaign\`, \`complete_aggregates=true\`, campanha, data inicial e janela coincidirem exatamente com a seleção; schema Radar V1 e contagens inteiras não negativas também precisam ser válidos.
- Snapshots antigos sem Radar mostram **— / aguardando nova leitura**, nunca zero ou números de outra campanha.
- Snapshots com \`_freshness.state=stale\` são marcados **DESATUALIZADO**.
- Dados ausentes da Meta não viram zero, e T03 tem objetivo de **alcance**, não vendas.
- A retenção do coletor é de até 14 dias; não reconstruir visitas fora dessa janela com dados de outra origem.

## Testes e gates

**Testes unitários sintéticos implementados** em \`tests/test_conversion_radar.py\`: classificação cronológica, deduplicação por visita, seção inicial visível automaticamente, interesse no app depois do checkout não retroativo, falta de \`page_view\`, vazios e recusa a webhook count inválido. Não consultam nenhuma API, comprador ou DB real.

**Pendências antes de merge/deploy:** executar suite completa CI e verificação sintática JS/Python; abrir em Edge headless e mobile/responsivo; validar schema real em snapshot fresco de campanha sem dados privados no log; confirmar \`Hotmart event_type\` e reconciliação por transação em projeto separado; verificar que versão R5.10.1 atual continua instrumentalizando os nomes de seção esperados. Conferir T02/T03, isolamento, Authelia, \`healthz\`, \`readyz\` e rollback.

**Nenhum deploy ou merge autorizado por esta PR.** Não alterar Meta, orçamento, checkout, landing, tracking, Hotmart, PostgreSQL, segredos, LIFE ou mecanismo de autenticação.

## QA adicional — Edge headless, dados sintéticos (05/12 BRT)

Foi iniciado um servidor HTTP de teste em 127.0.0.1 com respostas simuladas, sem credenciais, sem Meta/Hotmart/DB reais e sem deploy. A interface completa, com scripts reais da branch, foi carregada no Microsoft Edge headless:

- **Desktop 1440×900:** navegação #conversion, cartões 5/3/2/1, 3 notificações Hotmart e 2 aprovações, vendas únicas —, nenhuma exceção JavaScript.
- **Mobile 390×844:** mesmos dados e navegação, conteúdo responsivo, tabela de versões com rolagem horizontal, nenhuma exceção JavaScript.
- **Teste de isolamento:** trocar campanha T03 para T02 com API simulada indisponível limpa os indicadores do Radar para — em desktop e mobile; jamais conserva as cinco visitas da T03.
- **Fonte do ensaio:** C:\Temp\MAPA-R4-ConversionRadar-QA-20261206\qa_edge_radar.py; screenshots locais R4-RADAR-QA-desktop.png e R4-RADAR-QA-mobile.png. São evidências de homologação sintética, não fotografias da produção.

**Ainda pendente:** testar com snapshot fresco real sob autenticação e confirmar instrumentos/fluxos Hotmart. Em nenhuma etapa os números das fixtures foram apresentados como métricas reais da campanha.
