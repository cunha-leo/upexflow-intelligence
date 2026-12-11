## DELTA vigente R10 — catálogo MAPA espanhol integrado

A versão Intelligence ativa agora é mapa-t05-latam-catalog-20261210-r10; o catálogo dinâmico multiportfólio reconhece /mapa/ como BR, Hotmart 9097865, xcod ma, e /mapa-es/ como LATAM, Hotmart 9205660, xcod ml. Ambas T05 apareceram em /api/catalog com status ACTIVE/destination_verified. Leia docs/MAPA-T05-LATAM-DYNAMIC-CATALOG-20261210.md. Relatos anteriores de ausência da LATAM, ou r9 como versão corrente, são históricos. Trade permanece r5/r4 e não foi alterado.

# START — Intelligence multiportfólio | 08/12/2026
Referência única de continuidade desta implantação. Não reconstruir nem duplicar serviços.
> **Atualização de produção — 08/12/2026, 17:46 BRT:** o dashboard multiportfólio foi implantado pelo EasyPanel e validado com leitura real. Registro de QA em `docs/INTELLIGENCE-PUBLICACAO-CATALOGO-20261208.md`. Os gates anteriores a essa publicação estão superados; permanecem as integrações Trade/Hotmart.`

## Estado verificado na VPS
| Serviço existente | Imagem ativa | Estado |
|---|---|---|
| projects_upexflow_mapa-analytics | central-r2-20261208 | API central MAPA + Trade, coleta dinâmica |
| projects_upexflow_external-trade-landing | central-proxy-r2-20261208 | Nginx, proxy para API central, sem coletor Node local |
| ai-hub_upexflow-intelligence | EasyPanel build :latest da branch feature/analytics-central-multiportfolio | Dashboard multiportfólio publicado e saudável; MAPA homologado, Trade aguardando credenciais |
33 serviços permanentes, nenhum adicional. Bancos mapa_analytics e trade_analytics na instância products-db, roles isolados.
## Candidato único
Imagem easypanel/ai-hub/upexflow-intelligence:catalog-r3-20261208 construída na VPS. Fonte /root/deploy/intelligence-catalog-r3-20261208; branch feature/analytics-central-multiportfolio contém commits anteriores e conciliação do runtime MAPA. Não publicar imagens R1/R2 intermediárias do dashboard.
QA real da imagem R3 em container temporário, removido após teste: catálogo MAPA status current, 6 campanhas vinculadas, 1 sem vínculo; Meta e Analytics MAPA disponíveis. Trade: catálogo histórico com 1 campanha, authorization_required; Analytics disponível e 29 requisições. Escopo de conta incorreta rejeitado HTTP 400. Health/readyz e assets responderam. Nenhum anúncio alterado.
## Diagnóstico de integrações Trade/Hotmart (19h BRT)
- Ver `docs/TRADE-HOTMART-DIAGNOSTICO-20261208.md`: evidências reais da VPS, ausência de HOTTOK/reader Trade, Graph Trade 403 por permissão e Hotmart aguardando autenticação de produtor. **Não tratar como concluído.**

## Ativação Hotmart Trade — 19:56 BRT
- Ver `docs/TRADE-HOTMART-ATIVACAO-20261208.md`: webhook cadastrado para produto 4083679, HOTTOK habilitado no coletor, 10 testes oficiais HTTP 200, sem falsas vendas. MAPA continua homologado. Reader Trade e autorização Meta ainda pendentes; não contornar bloqueio anterior. Persistência da configuração do coletor no EasyPanel ainda pendente.

## Leitor Trade em produção — 20:12 BRT
- Ver `docs/TRADE-LEITOR-PRODUCAO-20261208.md`: associação realizada pelo titular, consulta real Trade e MAPA HTTP 200, Analytics Trade completo e chegadas disponíveis, UI validada com 29 requisições históricas. Meta Trade adiada pelo titular. Persistência no EasyPanel ainda pendente; não redeployar antes de conciliar.

## Meta Trade em produção — 20:41 BRT
- Ver `docs/TRADE-META-PRODUCAO-20261208.md`: compartilhamento entre portfólios e vínculo UpexFlow Reader exclusivamente Ver desempenho, API e dashboard Trade homologados com indicadores reais. MAPA preservado. Gates de autorização superados. Persistência no EasyPanel pendente.

## Gates posteriores à publicação
1. **Concluído:** publicação via interface do EasyPanel, fonte GitHub configurada e versão nova saudável. **Concluído:** leitor Trade associado pelo titular e homologado na API e na interface. Persistência no EasyPanel pendente.
2. Verificar no navegador autenticado a seleção Portfólio / Produto / Campanha, sem regressão do MAPA; validar /api/catalog e /api/catalog-scope. MAPA possui módulos legados preservados; Campaign Lab, biblioteca, diário e agente ainda não generalizados.
3. **Concluído:** autorização e leitura Meta Trade na conta 1664444068796205, API e indicadores reais ADS202 homologados. Validar demais descobertas futuras conforme necessário. Não criar campanhas nem alterar orçamento.
4. **Concluído:** webhook Trade cadastrado e 10 testes oficiais HTTP 200. **Pendente:** primeira notificação real atribuível e persistência dos serviços no EasyPanel. Vínculo manual de campanhas ambíguas e cadastro de novos produtos/portfólios pela interface ainda pendentes.
5. Conciliar fontes/build/configuração EasyPanel dos serviços existentes para evitar regressão em redeploy; atualizar START/Recovery e issue #12.
## Referências e rollback
- docs/ANALYTICS-CENTRAL-DEPLOY-20261208.md (R1, arquitetura e reversão)
- docs/CAMPAIGN-CATALOG-20261208.md (R2 coleta e R3 catálogo)
- docs/INTELLIGENCE-PUBLICACAO-CATALOGO-20261208.md (publicação e QA efetivos)
- docs/INTELLIGENCE-TRADE-R2-20261208.md (credencial de leitura e dashboard, histórico)
- deploy/catalog-r3-qa.sh (QA read-only, sem publicar)
- Backups privados /root/deploy/backups/analytics-before-dynamic-r2-20261208.json e trade-proxy-before-dynamic-r2-20261208.json.
- main = produção, develop = homologação. Preservar as branches e imagens anteriores até a homologação final. Histórico de campanhas no catálogo não equivale à retenção indefinida de eventos brutos.
