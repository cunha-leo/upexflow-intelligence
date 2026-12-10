# Trade em Números — Relink Hotmart e recuperação (10/12/2026)

## Escopo
Este checkpoint não altera as campanhas MAPA BR/LATAM, seus produtos, pixels, ofertas, ou a central de carrinhos compartilhada. Branch exclusiva: `fix/trade-hotmart-newproducts-20261210`, baseada em `feature/mapa-t05-br-latam-intelligence-20261210`.

## IDs comerciais novos
- Brasil: Hotmart **9217099**, oferta `16mg7nk9`, hotlink `F108897252E`, preço **R$ 19,90**.
- Internacional (order bump opcional): Hotmart **9217282**, oferta `uo0dtcxt`, hotlink `M108897514X`, preço **R$ 9,90**.
- Produtos históricos preservados. Cada novo produto contém Excel LIMPO, Excel DEMO e manual PDF, sem aulas/mensagens/comunidade.
- Checkout principal: `https://pay.hotmart.com/F108897252E?off=16mg7nk9&checkoutMode=10&split=1`.
- Hotmart Builder publicou o checkout da edição Brasil, com bump Internacional; o banner e o cronômetro configurados no Builder não foram visualizados no checkout público no QA. A apresentação do bump e preços foi confirmada em desktop/mobile.

## Alterações de código desta branch
- `trade-proxy/index.html`: checkout e Pixel content IDs do novo Brasil.
- `server.mjs`: autorização de eventos Hotmart de novos Trade BR e Internacional, além do legado, somente no escopo Trade.
- `campaign_scope.py`: consulta de eventos do Trade reconhece os três IDs.
- `trade_product_overview.py`: consolidação comercial de eventos para os três IDs; indicador histórico do produto mantém 4083679 por compatibilidade.

## Estado operacional real verificado
- Landing produção: imagem `trade-hotmart-new-20261210-r5` (atualizada a partir da versão ADS203 r4; não implantar HTML antigo do repositório sem conciliar outros deltas).
- Coletor: imagem `central-hotmart-trade-new-20261210-r4`, com suporte já ativo a MAPA BR/LATAM.
- Intelligence: durante a sessão houve deploy simultâneo do MAPA para `mapa-t05-br-latam-20261210-r9`; leitura do container r9 confirmou preservação dos agregados Trade 4083679/9217099/9217282. Não foi sobrescrito.
- ADS203 ativa; conjunto R$10/dia, dois criativos ON. ADS202 OFF.
- Hotmart webhook `Trade Analytics - UpexFlow Intelligence`: editado para marcar as seis entradas identificadas como Trade (3 com nomes Brasil, 3 Internacional), pois o selector exibia duplicatas de nomes sem IDs; **nenhuma opção MAPA marcada**. Readback confirmado 6/6 Trade e 0 MAPA.
- Webhook existente `UpexFlow Recuperacao Carrinhos n8n` usa todos os produtos; não foi modificado.
- n8n workflow central `8Kec6spIZNg1RPBf` permaneceu ativo e inalterado.
- Catálogo `ztpyhejREzWsVOBP`: adicionado 9217099/16mg7nk9/BR ENABLED com cadência 2h/24h/72h; adicionado 9217282/uo0dtcxt/BR DISABLED para não gerar sequência autônoma de order bump. Linhas MAPA inalteradas.

## Atenção: não fazer deploy desta branch diretamente
A branch contém apenas deltas mínimos do Trade sobre a base de código MAPA T05 de 10/12. O serviço ativo possui outros ajustes de runtime realizados por overlays pós-commit, inclusive o escopo LATAM do coletor e as alterações de landing ADS203 r4. **Antes de qualquer implantação, fazer reconciliação das fontes Git e configurações EasyPanel com as três imagens que estão executando em produção.** Não substituir r9 do MAPA.

## Gates que exigem validação
1. Primeiros eventos reais Hotmart do novo Brasil/Internacional no coletor e na central n8n. Nenhum webhook de teste foi disparado nesta etapa.
2. Experiência pós-compra autenticada do comprador e download de todos os arquivos, inclusive order bump.
3. Regularização separada da compra antiga que teve acesso inconsistente; novas ofertas não migram compras antigas.
4. Revisão visual opcional do banner/cronômetro no checkout público, sem comprometer bump confirmado.
5. Merge/redeploy coordenados com a equipe/agente MAPA T05, sem conflito ou perda de funcionalidades.

