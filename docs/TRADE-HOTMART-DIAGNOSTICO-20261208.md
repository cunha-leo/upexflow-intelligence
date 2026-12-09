# Trade em Números — diagnóstico de integrações Meta + Hotmart (08/12/2026, 19h BRT)

## Escopo e estado comprovado
- Portfólio Leonardo Cunha: `350666871461151`, conta de anúncios Trade `1664444068796205`, campanha ADS202 `120252891242400548`, anúncio `120252891242410548`.
- Produto Trade na Hotmart: ID `4083679`. Não confundir com MAPA `9097865`.
- Intelligence ativo pelo EasyPanel/GitHub: `ai-hub_upexflow-intelligence`, branch `feature/analytics-central-multiportfolio`, serviço saudável.
- Coletor compartilhado existente: `projects_upexflow_mapa-analytics:central-r2-20261208`, bases `mapa_analytics` e `trade_analytics` isoladas.
- Landing Trade já aponta ao coletor central, rota pública `https://trade.pressopen.digital/__hotmart` encaminhada internamente a `/v1/portfolios/350666871461151/products/trade-em-numeros/hotmart`.
- Verificação do PostgreSQL Trade via consulta agregada: `analytics_hotmart_events` = **0 registros**; `analytics_events` = **6** (não presumir que sejam visitas reais, podem ser testes); `analytics_arrival_hourly` total = **29 requisições**; role `trade_intelligence_reader` existente.
- Inspeção do serviço Intelligence: não há `TRADE_INTELLIGENCE_DB_PASSWORD_FILE` na configuração do EasyPanel nem o mount do leitor Trade. O segredo Docker `trade_analytics_intelligence_password` já existe **sem divulgar seu valor**.
- Inspeção do coletor central: `TRADE_ANALYTICS_HOTTOK_FILE` ausente e segredo `trade_analytics_hottok` não criado/anexado; `MAPA_ANALYTICS_HOTTOK_FILE` presente e `mapa_analytics_hottok` anexado, preservar.
- Teste real Graph API com token do Intelligence (sem revelar token): Meta `act_1778865116534003` → HTTP **200**; Trade `act_1664444068796205` → HTTP **403**, OAuthException code **200** (falta autorização à conta Trade).
- Hotmart: a aba pública de webhook abriu, mas o seletor de produto continha apenas “Todos os produtos”. A navegação para `https://app.hotmart.com/` mostrou **Login - Hotmart** (sessão não autenticada no Edge). Não cadastrar webhook para “Todos os produtos” nem presumir conta correta.
- URLs públicas de saúde Trade e MAPA responderam HTTP 200 na VPS. Nenhuma credencial, anúncio ou produto foi alterado nesta auditoria.

## Ativações pendentes, em ordem segura
1. **Hotmart — autenticação do produtor do Trade:** entrar na conta Hotmart titular do produto ID 4083679, confirmar o produto no seletor e conferir se já existe configuração de webhook. Não criar duplicatas. Configurar recebimento de `PURCHASE_APPROVED`, `PURCHASE_COMPLETE`, `PURCHASE_CANCELED`, `PURCHASE_REFUNDED`, `PURCHASE_CHARGEBACK`, `PURCHASE_EXPIRED` conforme opções do portal, somente para esse produto, na rota `https://trade.pressopen.digital/__hotmart`. Eventos adicionais de cancelamento/reembolso a conferir na UI.
2. **Autenticação Hotmart:** criar/associar um HOTTOK autorizado para a conta Trade ao serviço central existente sob `TRADE_ANALYTICS_HOTTOK_FILE` como segredo protegido; não reutilizar automaticamente o segredo MAPA, não expor HOTTOK em Git ou chat. O código compara `X-HOTMART-HOTTOK`, valida product.id 4083679 e grava hash de transação, sem dados pessoais. Não testar evento com dados reais não autorizados; usar teste oficial após configuração.
3. **Leitor do banco Trade:** anexar o segredo Docker já existente ao serviço Intelligence usando o processo administrativo autorizado e persistido no EasyPanel; configurar `TRADE_INTELLIGENCE_DB_PASSWORD_FILE` e validar a role SELECT `trade_intelligence_reader`. Atenção: a tentativa anterior de provisionamento administrativo via ferramenta foi bloqueada por configurações de segurança. **Não contornar esse bloqueio por automação alternativa.** Solicitar execução autorizada pelo proprietário quando necessário.
4. **Meta Trade:** conceder legitimamente ao token/app de leitura do Intelligence acesso à conta `1664444068796205` com `ads_read`; manter conta MAPA funcionando, não alterar anúncios, campanhas nem criar apps Meta paralelos. Confirmar Graph HTTP 200 no Trade.
5. **Homologação:** coletor /healthz, webhook teste oficial 200 e evento correto apenas na DB Trade, relatório Trade via role read-only, `/api/catalog-scope` para ADS202 com `meta.available=true` e `analytics.complete_aggregates=true`, MAPA `/readyz` e seus relatórios inalterados. Lembrar: `xcod=tn+ad_id` na jornada do checkout com consentimento aplicável; evento sem xcod não deve ser atribuído indevidamente à campanha.

## Sem conclusões falsas
- Webhook ainda **não ativo**; nenhuma venda da Hotmart Trade foi recebida nesta verificação. Isso não prova ausência de vendas.
- O catálogo Trade com ADS202 existe, porém sem permissão Meta o status é `authorization_required` e sem reader analytics retorna indisponível.
- Não alegar integração concluída ou deploy de novas credenciais.
- Não criar serviço, API ou banco adicional para estes ajustes.
