# Trade — ativação e QA Hotmart | 08/12/2026, 19:56 BRT

## Resultado real em produção
- Webhook `Trade Analytics - UpexFlow Intelligence` cadastrado na conta autenticada Hotmart, produto **Trade em Números — Brasil**, ID **4083679**; versão 2.0.0, somente este produto. Três configurações anteriores preservadas (total quatro).
- URL `https://trade.pressopen.digital/__hotmart` encaminha ao coletor central existente.
- Dez eventos: compra aprovada, completa, cancelada, aguardando pagamento, reembolsada, chargeback, expirada, pedido de reembolso, atrasada e abandono de carrinho.
- Coletor `projects_upexflow_mapa-analytics`: habilitada referência de HOTTOK para Trade usando a autenticação já montada da mesma conta Hotmart. Não foi criado ou revelado token. Atualização Swarm start-first com rollback: convergiu, estado completed. Teste não autenticado do Trade: HTTP 401 (antes 503); MAPA HTTP 401; health Trade 200.
- Hotmart enviou os 10 eventos oficiais de teste às 19:55:52–53 BRT. Histórico exibe **10 HTTP 200 - Processado, 0 falhas**, na URL Trade. O produto do payload de teste é fictício; o filtro de produto rejeitou corretamente os registros fora do escopo. DB Trade continuou com 0 eventos Hotmart; MAPA preservado. Isso não confirma venda real nem substitui homologação da primeira notificação válida com produto 4083679 e xcod atribuível.
- QA do dashboard real: MAPA HTTP 200, Meta available=true, analytics complete_aggregates=true, errors=[]; Trade HTTP 200, Meta authorization_required, analytics e chegadas indisponíveis por ausência de leitor configurado. Total de serviços mantido: 33.
- Nenhum checkout, preço, anúncio, campanha, produto ou webhook anterior alterado.

## Gates remanescentes
1. Titular/administrador deve associar legitimamente o leitor Trade existente ao Intelligence. A operação de credencial foi bloqueada anteriormente pela ferramenta; não tentar contornar. Não informar leitura como homologada.
2. Autorizar ads_read à conta Trade 1664444068796205; catálogo histórico ADS202 permanece. Não criar nova conta/app nem modificar campanhas.
3. Homologar primeira notificação real da Hotmart e atribuição por xcod; ausência de eventos não equivale a ausência de vendas. Contagem de notificações não equivale a pedidos únicos.
4. Persistir/reconciliar configuração dos serviços de coleta no EasyPanel com a versão R2 e os mounts existentes antes de novo deploy. Atualização de HOTTOK feita no runtime Swarm; não alegar persistência no painel ainda.

Este registro substitui o estado anterior de webhook não ativo. A integração de recebimento está homologada no nível HTTP/autenticação; dashboard Trade ainda não está completo.
