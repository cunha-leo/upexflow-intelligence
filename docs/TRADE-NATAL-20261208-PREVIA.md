# TRADE — Natal 2026 | Prévia isolada — 08/12/2026 BRT

## Status verificado
**PRÉVIA LOCAL — NÃO PUBLICADA.** Branch: feature/trade-natal-2026, criada a partir de feature/analytics-central-multiportfolio, sem modificar a branch original de produção.

Landing: https://trade.pressopen.digital/. Fonte: integrations/analytics-central/trade-proxy/index.html.

## Escopo da mudança
- Mantidos integralmente marca Trade, azul-petróleo, verde-turquesa #35b8a9, tipografia Inter/Manrope, logo TN e capturas reais da planilha.
- Ambientação natalina discreta: tarja superior, selo na abertura, preço R$ 19,90 em destaque, organização para 2027 e cartão de compra refinado.
- CTAs preservados com os mesmos seletores, destino e lógica de atribuição.
- CTA final ajustado para evitar quebra do texto no mobile: “Quero a edição Brasil”.
- Oferta complementar Internacional mencionada conforme order bump existente, sem alterar sua configuração.
- Mantidos trade-analytics.js, pixel Meta, consentimento, UTMs, ad_id, xcod, envio à Hotmart, duas capturas reais e endpoints Nginx.
- Nenhum novo temporizador, cookie, script de tracking ou serviço.

## QA — prévia local
HTTP local, com trade_analytics_off=1 e trade_analytics_test=1 para não contaminar analytics.

| Tela | Status | Largura excedida | Erros JS | CTA compra | Imagens reais | Tracker |
|---|---|---|---|---|---|---|
| Desktop 1440px | HTTP 200 | Não | 0 | Habilitado | 2 | Carregado |
| Mobile 390px | HTTP 200 | Não | 0 | Habilitado | 2 | Carregado |
| Mobile 360px | HTTP 200 | Não | 0 | Habilitado | 2 | Carregado |

Capturas em C:\Dev\trade-qa\desktop-after.png, mobile-after.png e small-mobile-after.png. Capturas originais na mesma pasta com sufixo -before.png.

### Checkout público inspecionado (somente leitura)
- Brasil R$ 19,90; order bump Internacional R$ 9,90, presente.
- Contém banner institucional, contador de visita e selo de garantia de 7 dias.
- Contador exibido é “desta visita”; não demonstra prazo final real. Não intensificar urgência artificial.
- Nenhum campo, preço, webhook, produto, meio de pagamento ou order bump alterado.

## Gates antes de publicar
1. **Preço de referência:** prévia mostra “De R$ 49,90 por R$ 19,90” conforme briefing, sem evidência documental de R$ 49,90 efetivamente praticado. Não publicar o preço riscado sem comprovação; alternativamente remover a comparação. Venda R$ 19,90 confirmada no checkout.
2. **EasyPanel:** persistir/conferir reader Trade, Meta e HOTTOK em configuração permanente antes de redeploy. Não perder mounts/segredos e ajustes do Swarm.
3. **QA produção:** depois dos gates, testar Nginx, healthz, HTML, tracking/consentimento, UTMs, ad_id, xcod, checkout e Intelligence Trade/MAPA sem contaminar dados dos anúncios.
4. **Meta:** ADS202 intacta (ID 120252891242400548). Novo conjunto convencional C01/C02 e criativos ainda não criados/publicados.
5. **Checkout Hotmart:** banner natalino adicional ainda não publicado. Preservar o order bump Internacional e webhook; validar mobile/desktop após mudanças.

## Referências técnicas
docs/START-MULTIPORTFOLIO-ATUAL.md, docs/TRADE-META-PRODUCAO-20261208.md, docs/TRADE-HOTMART-ATIVACAO-20261208.md e issue #12. Nenhum serviço novo, deploy, alteração de campanha ou histórico efetuado.

## Próxima execução
Concluir gates de preço e EasyPanel, preparar materiais reais do banner Hotmart e dois anúncios independentes C01 (dor/identificação), C02 (solução/benefícios), homologar, publicar landing/checkout antes da transição controlada dos anúncios.
