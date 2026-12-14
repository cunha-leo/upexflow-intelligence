# UpexFlow Intelligence — regra obrigatória de analytics e lançamento de campanhas

**Revisado:** 13/12/2026 · **Escopo:** MAPA BR, MAPA LATAM, PressOpen/Travessas e futuros produtos.

## Regra arquitetural inegociável

**API própria de analytics e Pixel Meta são fluxos independentes.** O Pixel não pode ser condição para iniciar `page_view`, `scroll_*`, `engaged_10/30`, `section_view`, `checkout_click` ou `page_exit`. Não é um `AND` entre Pixel e coleta própria. O Pixel publicitário é opcional, sujeito à autorização exigida; a medição própria sem cookies deve adotar base legal, transparência, minimização e respeitar opt-out e sinal Global Privacy Control. Não contornar uma recusa expressa.

**Medição própria:** identificador efêmero por visita, sem cookies de publicidade, fingerprinting, junção de identidades ou dados pessoais nos eventos. **Pixel:** módulo isolado. **Hotmart:** fonte de verdade para compra, cancelamento, estorno e produto/bump. Clique no CTA nunca é venda.

## Incidente que motivou a regra

Na campanha Travessas T03, a Meta registrava 40 visualizações da landing, enquanto o painel próprio indicava 0 visitas. A landing só ativava a API própria quando o visitante abria as preferências no rodapé e autorizava o Pixel. Isso era incompatível com o padrão de medição do MAPA.

**Correção publicada:** landing `pressopen-firstparty-origin-20261213-r10`; coletor compartilhado `pressopen-origin-20261213-r6`. Os códigos geram `src`, `sck` e `xcod` por campanha/criativo. O coletor grava `origin_src` e `origin_sck` para futuras notificações Hotmart PressOpen. Registros anteriores sem origem não podem ser retroativamente atribuídos.

**Comparação:** MAPA BR e MAPA ES já operam com scripts próprios independentes de Pixel; testes de navegador confirmaram `page_view`, rolagem, seções e `checkout_click` com Pixel desligado, preservando `xcod=ma<ad_id>` e `xcod=ml<ad_id>`. Não repetir a implantação de bloqueio por consentimento publicitário nesses scripts.

## Contrato comercial PressOpen T03

| Criativo | utm_campaign/src | utm_content | sck | xcod |
|---|---|---|---|---|
| C — Escolha | pressopen_travessas_t03 | c_escolha | pressopen_travessas_t03__c_escolha | pt03c |
| D — Valor | pressopen_travessas_t03 | d_valor | pressopen_travessas_t03__d_valor | pt03d |

Checkout principal preserva `checkoutMode=10`. Produto principal Hotmart **9229361**; order bump **9229513**, tratado por transação/produto sem duplicar ou atribuir por inferência. A Hotmart documenta `purchase.origin.src`, `purchase.origin.sck` e `purchase.origin.xcod` para eventos de compra (webhook 2.0). É necessário confirmar o retorno real desses identificadores, não bastando testar somente o link.

## Recuperação multicarrinho: verificação obrigatória por oferta, não apenas produto

O catálogo do n8n deve contemplar **cada oferta ativa** do checkout atual; a existência de uma linha do mesmo produto com oferta antiga não é suficiente.

| Mercado | Produto Hotmart | Oferta ativa T06 | Preço | Idioma |
|---|---|---|---|---|
| MAPA BR | 9097865 | 7zauurot | R$ 27 | pt-BR |
| MAPA LATAM | 9205660 | 4h6doct8 | US$ 4,90 | es-419 |
| Travessas BR | 9229361 | zytmr54k | R$ 14,90 | pt-BR |

Em 13/12/2026 foram incluídas as duas ofertas T06 no catálogo e publicada uma revisão mínima do roteamento: as mensagens antigas ficam restritas às respectivas ofertas antigas; as novas ofertas usam seu próprio `messages_json`. Cadência **2h/24h/72h** preservada. O copinho (9229513) é bump opcional; não deve gerar recuperação indevida como oferta principal.

**Atenção:** o funcionamento completo após um evento real de abandono/aprovação ainda exige conferência do webhook, da chave produto/oferta/mercado, de cancelamento de lembretes após compra e da entrega de e-mail no idioma correto.

## Checklist obrigatório antes de liberar qualquer produto/campanha

1. Identificar portfólio, produto, oferta, moeda, mercado, conta, campanha e IDs reais dos anúncios; nunca misturar portfólios.
2. Conferir JavaScript de produção **realmente servido** (incluindo montagens EasyPanel) e comparar com a imagem vigente antes de modificar código.
3. Com Pixel desligado, testar `page_view`, `scroll_25/50/75/100`, `engaged_10/30`, `section_view`, `checkout_click`, `page_exit`. Respeitar recusa explícita e Global Privacy Control.
4. Comprovar `POST /__analytics` (ou rota própria), recebimento do coletor, persistência no banco e recuperação pelo Intelligence. Usar campanha de QA isolada e excluir esses eventos dos relatórios comerciais.
5. Testar **cada CTA** (hero, meio, oferta, barra móvel); preservar `checkoutMode`, UTMs e `src/sck/xcod`; conferir a oferta Hotmart efetiva.
6. Confirmar produto principal e bump com eventos separados, sem confundir clique, abandono, compra aprovada e reembolso.
7. Conferir catálogo do multicarrinho **pelo código da oferta vigente**, idioma, preço e `messages_json`, além da cadência e supressão após pagamento.
8. Verificar as cinco áreas do Intelligence: aquisição, jornada, conversão, comércio e detalhamento. Diferenciar **0 real**, **indisponível** e **erro**.
9. Publicar apenas no serviço gerenciado pelo EasyPanel/Swarm, mantendo imagem anterior para rollback. Revalidar endpoints dos demais produtos; nunca sobrepor produção com branch ou Dockerfile desatualizado.
10. Anotar evidências e pendências. **Sem webhook real atribuído, não declarar homologação comercial completa.**

## Regra de manutenção

Sempre que um novo produto ou campanha for lançado, consultar este documento **antes de reutilizar scripts de rastreamento**. Não transportar uma exigência de autorização de Pixel para o coletor próprio. Cada nova oferta requer cadastro específico na central multicarrinho. Preserve rastreio ético, fonte de dados verificável e independência das integrações.


## Compatibilidade com navegadores in-app (r11, 13/12/2026)

Uma segunda falha independente do Pixel foi reproduzida na Travessas: `start()` retornava sem gerar evento quando `crypto.randomUUID()` não existia. Essa função pode faltar em versões antigas de browsers incorporados ao Facebook/Instagram, embora `crypto.getRandomValues()` esteja disponível. O efeito era a perda de `page_view`, rolagem e clique de CTA.

**Correção publicada:** `pressopen-firstparty-compat-20261213-r11` no serviço gerenciado pelo EasyPanel. `newVisitId()` prefere `crypto.randomUUID()` e, quando indisponível, usa `crypto.getRandomValues()` para gerar UUID v4 efêmero. Sem identificadores persistentes, `Math.random()`, fingerprinting ou cookies de publicidade. Mantidos a recusa explícita e o Global Privacy Control; o Pixel Meta continua independente e somente com autorização.

**QA:** testes de Chrome normal e navegador simulado sem `crypto.randomUUID()` passaram, gerando `page_view` e `section_view`. Testes de opt-out e GPC geraram zero eventos e não carregaram Pixel. A landing pública foi testada diretamente na r11 com HTTP 200. Teste real contra o coletor retornou HTTP 204 e persistiu 14 eventos de uma única visita de QA no PostgreSQL; os 14 registros foram apagados após a verificação. Os anúncios reais C e D da Meta foram conferidos e apontam para `utm_campaign=pressopen_travessas_t03` com `utm_content=c_escolha` e `d_valor`, respectivamente.

**Checklist obrigatório adicional para cada nova landing:** simular ausência de `crypto.randomUUID()` com `crypto.getRandomValues()` disponível; verificar inicialização da coleta, recebimento HTTP, persistência, painel por origem e respeito a preferências de privacidade. Nenhum dado comportamental anterior não coletado pode ser reconstruído. Não considerar homologação comercial completa sem visitantes reais após a correção e webhook com atribuição.


## Travessas T03: conferência de CTAs, UTMs, rolagem e anúncios (13/12/2026)

Revisão end-to-end em produção: quatro elementos `[data-checkout]` (topo, hero, oferta e barra móvel) são convertidos por `main.js` em links para o checkout `W108916222M`, mantendo `checkoutMode=10` e os parâmetros `utm_source=meta`, `utm_medium=paid_social`, `utm_campaign=pressopen_travessas_t03` e `utm_content=c_escolha|d_valor`. O `analytics.js` captura `checkout_click` no clique e acrescenta `src=pressopen_travessas_t03`, `sck=pressopen_travessas_t03__{c_escolha|d_valor}`, `xcod=pt03c|pt03d`. Os `page_view`, `scroll_5/10/25/30/40/50` e `section_view` foram reproduzidos no navegador. Links reais dos anúncios C e D foram conferidos pela API de leitura da Meta.

**Falha de apresentação corrigida na interface:** o backend `/api/catalog-scope` retornava `meta.rows` por anúncio, mas `renderPressopen` mostrava somente `meta.summary` da campanha. Release UI `easypanel/ai-hub/upexflow-intelligence:hub08-pressopen-ads-breakdown-20261213-r11` acrescenta tabela individual validada contra `selected.ads`, com anúncio, impressões, cliques no link, LPVs Meta, investimento e CTR, sem alterar dados do banco. Teste Chrome com catálogo/API simulados confirmou as duas linhas (C: 49 cliques e 42 LPV; D: 1 clique e 0 LPV) e retenção ao atualizar/sincronizar. `/healthz`, `/portfolio.html` e `/trade.js` responderam HTTP 200 na nova imagem. Os números da Meta são da janela consultada e não equivalem a `page_view` ou clique de CTA da API própria.

**Limitação irrecuperável:** cliques e LPVs anteriores à correção da landing permanecem na fonte Meta; eventos de scroll, CTA e permanência que nunca foram emitidos não podem ser recriados. É incorreto forçar conversões ou visitas próprias para igualar os números da Meta. Os eventos órfãos gerados nos testes controlados do navegador foram identificados com timestamp/ID e excluídos após verificação, sem excluir dados comerciais.

**Checklist para nova campanha:** sempre testar pelo link real de cada anúncio; comparar IDs `campaign_id/ad_id` e parâmetros `utm_campaign/utm_content`; validar HTML final e transformação dinâmica de TODOS os CTAs; confirmar código `src/sck/xcod` no link final; testar rolagem e CTA em navegador com Pixel desligado; validar `page_view` no banco sob campanha e criativo certos; verificar que `meta.rows` são exibidos por anúncio e `analytics` por origem de maneira separada. Nunca afirmar que visualização agregada do Meta equivale a medição própria.
