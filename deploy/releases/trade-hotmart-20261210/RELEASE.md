# Trade em Números — produção validada (10/12/2026)

## Situação verificada
As versões estão em produção e não exigem nova implantação:
- Landing: projects_upexflow_external-trade-landing, imagem trade-hotmart-new-20261210-r5, 1/1.
- Coletor MAPA+Trade: projects_upexflow_mapa-analytics, imagem central-hotmart-trade-new-20261210-r4, 1/1.
- Intelligence: ai-hub_upexflow-intelligence, imagem mapa-t05-br-latam-20261210-r9, 1/1. Não reconstruir a r9 a partir desta branch Trade.

## Hashes do runtime
O arquivo integrations/analytics-central/trade-proxy/index.html corresponde à landing ativa r5 (SHA256 0eb87600eb4e0f913d21cb517ada39006dbf3fea83eda535bde5f1e2705f700b).
O arquivo integrations/analytics-central/server.mjs corresponde ao coletor ativo r4 (SHA256 c3816c5afa88435118febf7be139a769ed7750ea5989eaa52a32a81422250ace).

Os Dockerfiles documentam a reconstrução com overlays sobre as imagens anteriores e contexto na raiz do repositório. Não executar automaticamente nem introduzir credenciais nas imagens.

## Validação comercial
- Brasil Hotmart 9217099, oferta 16mg7nk9, R$19,90.
- Internacional Hotmart 9217282, oferta uo0dtcxt, order bump opcional R$9,90.
- Pix total R$29,80 aprovado; Hotmart exibiu os dois cartões e links de acesso; Brasil teve três arquivos visíveis.
- Workflow n8n confirmou compras aprovadas nas execuções 1087/1088.
- Intelligence confirmou eventos PURCHASE_APPROVED e depois PURCHASE_PROTEST de ambos os produtos. Não confundir pedido de reembolso com estorno final PURCHASE_REFUNDED.
- Hotmart retirou acesso à entrega após solicitação de reembolso.
- Não foi demonstrado download efetivo de três arquivos da Internacional nem recuperação por abandono do Teste 1.

## Governança
- Não tocar nas campanhas, produtos e métricas MAPA Brasil e LATAM.
- A landing deste pacote preserva todos os ajustes ADS203 já ativos.
- Código Git e definição de origem do EasyPanel não são automaticamente sincronizados. Antes de usar Implantar pelo painel, verificar a origem/branch/revisão do serviço. Não forçar deploy que possa reverter estas versões.
- Imagens anteriores para eventual rollback: trade-ads203-tracking-20261210-r4 (landing) e central-latam-r3-20261210 (coletor); avaliar impacto no MAPA antes de rollback compartilhado.
- O dashboard r9 do MAPA está preservado, não foi redeployado nesta etapa.
