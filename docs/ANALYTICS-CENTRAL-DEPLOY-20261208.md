# Analytics Central — implantação R1
Data: 2026-12-08. Estado: centralização publicada e homologada nas rotas públicas.
- Serviço existente projects_upexflow_mapa-analytics: imagem central-r1-20261208. Mantém DNS interno mapa-analytics e rotas legadas MAPA; rota Trade /v1/portfolios/350666871461151/products/trade-em-numeros.
- Serviço existente projects_upexflow_external-trade-landing: imagem central-proxy-r1-20261208. Nginx apenas, sem Node.js local, sem credencial de DB ou report. A ingest key de proxy permanece.
- Quantidade de serviços Swarm permanentes antes/depois: 33. Um único processo coletor Node.js compartilhado. Bancos mapa_analytics e trade_analytics preservados, pools e roles isolados.
- Imagem candidata testada em container temporário removido, health e relatórios dos dois bancos reais OK.
- Proxy candidato: quatro eventos gravados no banco Trade, zero no MAPA, removidos após teste. Publicação dos dois serviços convergiu.
- QA público MAPA e Trade: page_view, scroll_25, checkout_click, page_exit HTTP 204; 4 eventos em cada banco, zero cruzados; eventos sintéticos excluídos. GET MAPA 200, Trade health OK. Trade 29 requisições históricas preservadas.
- Logs agregados Trade mantidos no volume original, compartilhados em leitura pelo serviço central. Rotação e contagem de novas chegadas a acompanhar (não alterar inode sem revisar mount).
- Backups privados: /root/deploy/backups/mapa-analytics-before-central-20261208.json e /root/deploy/backups/trade-landing-before-central-proxy-20261208.json. Imagens anteriores preservadas. Ordem de reversão: Trade proxy primeiro, depois central; validar health de ambos.
- Build VPS: /root/deploy/analytics-central-r1-20261208 e /root/deploy/trade-proxy-central-r1-20261208.
- Não renomear tecnicamente o serviço sem revisar aliases, upstreams e configuração EasyPanel. Atualização Swarm existente, ainda falta conciliar fontes/build/segredos no painel antes de redeploy via UI.
- Pendências independentes: publicar dashboard Intelligence multiportfólio (candidato homologado no turno anterior, publicação bloqueada); Meta Trade ads_read; Hotmart Trade HOTTOK e cadastro externo. Nenhuma campanha, checkout ou configuração comercial modificada.
