# Trade — leitor Intelligence em produção | 08/12/2026, 20:12 BRT

- Administrador Leonardo executou a associação do segredo Docker existente trade_analytics_intelligence_password ao serviço ai-hub_upexflow-intelligence, com UID/GID 10001, modo 0400 e variável TRADE_INTELLIGENCE_DB_PASSWORD_FILE apontando para o arquivo montado. Log fornecido pelo titular confirma "Service ai-hub_upexflow-intelligence converged". Nenhum valor secreto registrado.
- QA real posterior: MAPA HTTP 200, Meta available=true, Analytics complete_aggregates=true, errors=[]; Trade ADS202 HTTP 200, Analytics complete_aggregates=true, arrivals available=true, errors=[], Meta authorization_required.
- Coletor central Trade HOTTOK habilitado, update completed. 33 serviços mantidos.
- Edge autenticado, tela Trade recarregada: consulta concluída 08/12/2026 20:12:31 BRT, 29 requisições históricas, visitas medidas exibidas como zero, nenhuma notificação Hotmart atribuída na janela. A falta de visitas consentidas não prova ausência de visitantes; a falta de notificação atribuída não prova ausência de vendas.
- Webhook Hotmart cadastrado e 10 testes oficiais HTTP 200 conforme docs/TRADE-HOTMART-ATIVACAO-20261208.md; primeira notificação real corretamente atribuída ainda não homologada.
- Meta Trade: autorização ad account 1664444068796205 ainda pendente, explicitamente adiada pelo titular. Não alterar Meta nesta etapa.
- Persistência do mount/variável no EasyPanel e configuração central HOTTOK ainda não conciliadas. A associação do leitor e habilitação HOTTOK ocorreram no Swarm; não redeployar pelo painel antes de reconciliar a configuração. Não criar novos serviços.
- Este registro substitui os gates anteriores que indicavam leitura Trade indisponível.
