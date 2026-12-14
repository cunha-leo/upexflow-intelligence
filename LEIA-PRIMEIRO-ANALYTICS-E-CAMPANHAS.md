# LEIA PRIMEIRO — UpexFlow Intelligence | Campanhas, landing pages e analytics

> **Atualização operacional em 14/12/2026 — MAPA R2 UNIFICADO:** BR e LATAM compartilham o mesmo script `/mapa/js/mapa-analytics-appfirst.js?v=mapa-unified-20261214-r2`, com `offer_click` distinto de `checkout_click`, identificação de CTA por posição real, `ma/ml`, compatibilidade WebView e GPC. Imagem homologada: `easypanel/projects_upexflow/upexflow-land:mapa-unified-20261214-r2`; SHA-256 JS `e929cd269be2f8066083ade9b11d5b4d310beb80c119da619f82774b06b8fa79`. **Leia [relatório R2](docs/MAPA-T06-ANALYTICS-UNIFICADO-20261214.md) e [fonte canônico](releases/mapa-t06-20261214/mapa-analytics-appfirst.js)** antes de reconstruir. A seção R1 abaixo é histórico.\n\n


**Regra operacional obrigatória para qualquer agente, orquestrador, Claude, ChatGPT Work ou desenvolvedor. Vigente desde 14/12/2026.**

> **BLOQUEIO DE RELEASE:** não considerar produto/campanha homologado sem validar duas cadeias independentes: (1) Meta Ads para aquisição e (2) API própria para comportamento, CTA e atribuição. O Pixel Meta NUNCA é pré-condição de inicialização da API própria. O consentimento específico do Pixel não pode ser usado como chave geral que desligue as métricas próprias. Medição própria deve ter base legal válida, transparência, minimização, respeitar opt-out explícito e Global Privacy Control (GPC). Não contornar recusa de rastreamento.

## 1. Por que este documento é obrigatório

Em 13–14/12/2026, a Travessas T03 apresentou 42 LPVs no Meta e zero page_views próprios. Encontramos dois bugs no cliente: medição própria subordinada ao consentimento do Pixel e bloqueio completo em navegadores sem crypto.randomUUID(). O MAPA BR e LATAM repetiam o segundo bug. No MAPA, também faltavam as variáveis de proxy e o segredo do coletor no serviço da landing, produzindo HTTP 503 mesmo quando o navegador emitia eventos. Além disso, o Intelligence exibia a Meta apenas agregada por campanha, ocultando as métricas de anúncios específicos.

**Lição principal:** HTML com script presente, evento no console, CTAs instrumentados, Pixel Meta com LPVs e testes interceptados NÃO demonstram coleta real. Só eventos de navegador recebidos com HTTP 204, persistidos no PostgreSQL correto e recuperados pelo Intelligence fecham a homologação de analytics.

## 2. Contrato arquitetural invariável

- **Meta Ads (aquisição):** campanha, conjunto, anúncio, gasto, impressões, cliques no link e LPV. Conferir API Meta e UTMs dos criativos. Clique/LPV não equivale automaticamente a pessoa, rolagem ou conversão própria.
- **Pixel Meta (opcional):** módulo separado, executado apenas quando autorizado conforme exigência aplicável. Ausência de consentimento não deve desligar a API própria por efeito colateral. Não forçar Pixel, não ocultar preferência; atualizar moeda e valor em eventos do Pixel se a oferta mudar.
- **API própria (jornada):** page_view, scroll_start/scroll_5/10/25/50/75/90/100, section_view, engaged_10/30, checkout_click, page_exit. Sem cookies de publicidade ou identidade persistente; visit_id efêmero, sem fingerprinting. Respeitar opt-out explícito, GPC e requisitos legais.
- **Hotmart (comércio):** checkout/compra, abandono, aprovação, bump, reembolso; atribuição apenas por identificadores de origem efetivamente recebidos em webhook. CTA é clique, não venda.
- **Multicarrinho n8n:** configuração por produto **e por código de oferta**, preço, moeda, idioma, jornada 2h/24h/72h, deduplicação e cancelamento após compra; não herdar copy da oferta antiga.
- **Intelligence:** dimensões portfólio → produto → campanha → anúncio → mercado; Meta agregada e por anúncio, API própria por anúncio/criativo, Hotmart por origem comprovada. Não confundir zero real, indisponibilidade e pré-início de campanha.

## 3. Procedimento mínimo por nova campanha (mesmo quando produto/landing não mudar)

1. Registrar portfólio, conta Meta, campanha/conjunto/IDs de **cada** anúncio, status, datas e orçamento. Obter URLs e url_tags da API Meta em leitura. Não confiar somente no nome do anúncio.
2. Confirmar destino exato do criativo e UTMs: utm_source, utm_medium, utm_campaign, utm_content={{ad.id}}, utm_id={{campaign.id}}. Resolver macros para IDs reais no teste. Não inventar aliases; comparar com catálogo do Intelligence.
3. Revisar HTML **efetivamente servido**, JavaScript, versão/cache-busting, binds do EasyPanel, e todos os CTAs: topo, hero, oferta, barra móvel e navegação de oferta; validar links Hotmart reais e off vigente. Não misturar Brasil/LATAM.
4. Abrir a landing pelo link equivalente de cada anúncio em Chrome **sem clicar no popup de Pixel e sem conceder consentimento**. Verificar que nossa API emite page_view, rolagem, seções e checkout_click e que o Pixel não inicializa. Testar botão de recusa e sinal GPC como bloqueio da coleta quando aplicável.
5. Repetir teste simulando crypto.randomUUID indisponível mas crypto.getRandomValues disponível. Um navegador in-app antigo não pode desligar toda a medição. Gerar UUID v4 efêmero por crypto.getRandomValues; se Web Crypto não existir, não usar Math.random ou fingerprint para fabricar identidade.
6. **Nunca homologar só com interceptação de rede.** Fazer teste QA real pelo domínio/endpoint público, confirmar status HTTP 204 na API própria, verificar um page_view, scroll e CTA com market/UTM/creative correto no PostgreSQL. Separar namespace QA, registrar e remover somente eventos artificiais identificados.
7. No Intelligence selecionar portfólio/produto/campanha, validar os anúncios do catálogo mesmo antes de entregar; antes da primeira entrega usar '—' e não '0' inventado. Após entrega, confrontar Meta LPV com page_view próprio na mesma janela e origem, sem exigir números idênticos.
8. Conferir oferta ativa no catálogo do multicarrinho, idioma, preço, copy e webhooks de abandono/compra. Não enviar mensagens de teste nem alterar campanhas durante auditoria sem instrução.
9. Registrar evidências, início de coleta efetiva, pendências e versão. Preservar versão e backup para rollback antes de qualquer deploy; checar imagem ativa e arquivos montados. Não aplicar imagem antiga ou sobrescrever trabalho de outro agente.

## 4. Procedimento adicional por novo produto ou nova landing

1. Provisionar separadamente domínio/rota, produto/código de oferta, mercado, Pixel opcional, API própria, endpoint de ingestão autenticado, banco e integração do Intelligence. Não depender de inicialização do Pixel.
2. Verificar **serviço de proxy da landing** com URL interna do coletor, segredo montado e cabeçalho correto, antes de lançar. Falta de variável/chave deve ser incidente bloqueante (HTTP 503), mesmo quando os scripts geram eventos.
3. Verificar isolamento por portfólio, produto, mercado, campanha e criativo, mapeamento de src/sck/xcod no checkout e origem de webhook; order bump separado de venda principal.
4. Executar integralmente o checklist da seção 3. Publicar somente após observar a sequência browser → proxy → coletor → PostgreSQL → painel em produção, com Pixel desligado.

## 5. MAPA T06 — IDs e estado testado em 13–14/12/2026

| Mercado | Campanha Meta | UTM de campanha | Anúncios F / G / H | Checkout / oferta |
|---|---|---|---|---|
| BR | 120253148862290503 | mapa_t06_br_64comandos | 120253148862300503 / 120253148975930503 / 120253148990570503 | J108707334E / 7zauurot / R$ 27 |
| LATAM | 120253149001260503 | mapa_t06_latam_64prompts | 120253149001280503 / 120253149001290503 / 120253149001300503 | S108880262X / 4h6doct8 / US$ 4,90 |

- Brasil: https://upexflow.com/mapa/; LATAM: https://upexflow.com/mapa-es/. Todos os seis anúncios apontam corretamente a essas landings, com macros Meta em url_tags.
- O MAPA utiliza xcod=ma<ad_id> (Brasil) ou ml<ad_id> (LATAM), sem identificador pessoal; a campanha e o anúncio seguem também nos parâmetros UTM.
- **Release da landing verificada:** projects_upexflow_upexflow-land = easypanel/projects_upexflow/upexflow-land:mapa-t06-firstparty-20261213-r1. Scripts BR embutidos na imagem; ES e os HTMLs estão em arquivos individuais bind-mounted no EasyPanel. Alterar imagem sem conferir binds não garante mudança em produção.
- **Configuração obrigatória recuperada após falha HTTP 503:** MAPA_ANALYTICS_UPSTREAM=http://projects_upexflow_mapa-analytics:3000 e MAPA_ANALYTICS_INGEST_KEY_FILE=/run/secrets/analytics-ingest-key, com Docker Swarm secret já existente mapa_analytics_ingest_key montado em projects_upexflow_upexflow-land. Não publicar chave ou copiar segredo para Git.
- **Coletor compartilhado:** projects_upexflow_mapa-analytics, versão pressopen-origin-20261213-r6, encaminha para banco mapa_analytics. Mercado LATAM é determinado pela landing_version 'mapa-latam-', mercado BR caso contrário.
- **QA real:** sem aceitar o Pixel, no browser antigo simulado, BR e LATAM retornaram HTTP 204 (12 respostas cada) e geraram 13 eventos cada no PostgreSQL: page_view, scroll, section_view, checkout_click, saída etc.; 26 eventos artificiais identificados foram removidos. Teste com GPC ativo resultou em zero envios.
- **Interface T06:** UI ad breakdown preparada para listar F/G/H antes do início sem inventar métricas e mostrar dados individuais quando a Meta os devolver. Validar release/health do Intelligence antes de declarar publicação concluída.

## 6. PressOpen / Travessas T03 — precedente

- Meta: campanha 120252974321800548, anúncios C 120252974380270548, D 120252974380260548, utm_campaign=pressopen_travessas_t03, utm_content=c_escolha/d_valor.
- Landing: https://pressopen.digital/travessas/, CTA topo/hero/oferta/barra; checkout W108916222M e checkoutMode=10.
- Origem: src=pressopen_travessas_t03; sck=pressopen_travessas_t03__c_escolha/d_valor; xcod=pt03c/pt03d. Sem atribuir vendas históricas sem origem.
- Release site: pressopen-firstparty-compat-20261213-r11; release collector: pressopen-origin-20261213-r6; Intelligence criou tabela Meta por anúncio em hub08-pressopen-ads-breakdown-20261213-r11.
- Erro histórico: analytics condicionada à autorização do Pixel e à existência de crypto.randomUUID; ambos corrigidos. Nova medição não reconstrói rolagens ou CTAs de visitantes anteriores.

## 7. Comandos de diagnóstico (somente leitura; sem publicar segredos)

1. docker service ls --format '{{.Name}} {{.Replicas}} {{.Image}}'
2. docker service inspect projects_upexflow_upexflow-land (ver Env, Secrets e Mounts sem exibir valores sensíveis).
3. docker service inspect projects_upexflow_mapa-analytics (ver saúde e segregação de produto).
4. Teste do browser pelo domínio público; conferir POST /mapa/__analytics = 204 ou POST /__analytics = 204.
5. Consultar analytics_events no banco correto com filtro campaign/creative/market/event, sem imprimir dados de clientes; observar page_view e checkout_click e remover somente QA identificado.
6. Consultar /api/catalog e /api/catalog-scope pelo Intelligence (autorizado) para conferir IDs de anúncio e métricas.

## 8. Critério de aceite e handoff

**Só é 'monitoramento homologado' quando**: (A) as URLs reais dos anúncios e todas as ofertas/CTAs estão corretos; (B) ao NÃO tocar no Pixel, page_view/scroll/section/CTA são enviados e armazenados no escopo correto; (C) GPC/opt-out são respeitados; (D) browser sem randomUUID funciona; (E) Intelligence mostra campanha e anúncios individualizados sem atribuição artificial; (F) Hotmart e multicarrinho são verificados por código de oferta e compra real quando necessária. Declare separadamente teste técnico, eventos comerciais reais observados e venda/webhook atribuído.

**Orquestrador/agent:** leia este documento e docs/ANALYTICS-INDEPENDENCIA-FONTES-20261213.md ANTES de construir/publicar qualquer campanha/produto, executar landing, configurar pixel, multicarrinho ou analytics. Em todo prompt de handoff inclua explicitamente esta regra e a obrigação de teste independente do Pixel. Sem leitura e checklist, NÃO publicar.

**Governança:** somente serviços visíveis no EasyPanel; GitHub como fonte versionada de procedimentos, VPS como ambiente operacional; não reconstruir componentes funcionais; tratar mudanças de infraestrutura/release com verificação de imagem ativa, mounts, backup e rollback.