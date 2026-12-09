# Trade em Números / multiportfólio — preparação de homologação
Data: 2026-12-08. Issue #12. Não publicado.
## Escopo confirmado
Leonardo Cunha 350666871461151 / conta 1664444068796205 / Trade 4083679 (ID declarado na landing; confirmar no painel Hotmart) / ADS202 120252891242400548 / anúncio 120252891242410548.
UTM ads202, ad_id real (não utm_content=c01); xcod exclusivo tn120252891242410548. Preservar parâmetros de checkout. Não confundir clique com checkout carregado nem notificação com compra única.
## Implementado em branch
- Registro imutável e testes de isolamento por portfólio/conta/produto/campanha, sem fallback.
- Coletor derivado do MAPA live 20261208-scroll-r1, isolado em trade_analytics, secrets TRADE_ANALYTICS_*, webhook autenticado, idempotente e limitado ao produto Trade.
- Tracker separado do pixel: page_view, tempo ativo, scroll 5/10/25/30/40/50/75/90/100, seção, CTA, checkout, saída observada. UUID efêmero, sem cookies próprios ou fingerprint; start/stop explícitos. O tracker ainda não foi integrado à página.
- Consulta read-only trade_scope reutiliza agregação do MAPA com credencial dedicada trade_intelligence_reader; não usa banco MAPA para Trade.
## Pendências obrigatórias
1. Reconciliar o deploy Intelligence t04-hotmart-reconciliation-r3-20261208 com Git antes de integrar o trabalho. main/develop não representam integralmente o runtime atual.
2. Criar serviço Trade Analytics no EasyPanel, DB lógico trade_analytics e roles mínimas, secrets distintos. Nginx same-origin /__analytics -> /ingest com segredo exclusivamente servidor, limite de corpo/taxa e origem. /__hotmart -> /hotmart; manter HOTTOK separado. Não expor DB/coletor.
3. Integrar tracker.js na landing Trade, atribuir slots estáveis a todos CTAs e aplicar checkoutURL antes da navegação. Separar controles de medição própria e marketing; respeitar recusa/opt-out. Não ativar coleta comportamental sem base legal e aviso adequados. Requisições HTTP agregadas, sem identificação, podem medir chegada independentemente do pixel; não converter retroativamente em sessões.
4. Confirmar webhook Hotmart produto 4083679, cadastrar destino quando autorizado e homologar autenticação, deduplicação, produto incorreto, xcod real e eventos disponíveis. Não simular compra real. PURCHASE_OUT_OF_SHOPPING_CART não representa todo abandono.
5. Integração do seletor global, API de escopo, Meta token read-only autorizado no Trade, caches, creative lab, journal, AI context, radar e UI isolados. Não marcar fontes indisponíveis como zero. Validar Linux, desktop/mobile, retorno e isolamento de todos endpoints, inclusive overview e snapshots.
6. Recuperar somente agregados de acessos ADS202 anteriores; sem reconstruir scroll/duração ausentes. Validar de ponta a ponta em homologação e atualizar START/Recovery/Issue antes de produção.
## Evidência inicial
29 GET 200 da ADS202 com UA Instagram e fbclid, sem crawler conhecido, vs 21 cliques Meta; não são 29 visitas únicas. Nenhum page_view no log próprio pós-início, pois sendEvent atual retorna sem allowMetrics. Não há evidência de checkout real. Nenhuma configuração de campanha, landing, MAPA, Hotmart ou produção foi alterada.
