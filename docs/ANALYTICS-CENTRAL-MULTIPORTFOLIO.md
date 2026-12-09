# Analytics Central — arquitetura multiportfólio
Data: 08/12/2026. Branch feature/analytics-central-multiportfolio.
## Decisão
Evoluir o serviço existente projects_upexflow_mapa-analytics para Analytics Central, sem criar novo serviço permanente. Nome técnico legado e DNS interno permanecem até haver migração segura do EasyPanel. Landing Trade permanece ativa até cutover.
## Núcleo
Uma instância HTTP, registry de portfólio/produto, pools PostgreSQL isolados, chaves de ingestão/report por produto, webhook validado por produto e token. Rotas legadas /ingest /hotmart /report /healthz seguem MAPA. Rotas novas /v1/portfolios/{id}/products/{key}/{operation}. Produto não cadastrado: 404; indisponível: 503. Sem fallback de credenciais ou dados.
## Testes
scope.test.mjs passou com pools simulados: compatibilidade MAPA, credenciais cruzadas rejeitadas, produto Hotmart incorreto ignorado, rota cruzada 404, Trade 40%, DB override rejeitado, produto desativado 503 sem afetar MAPA. Não equivale a homologação PostgreSQL em produção.
## Cutover pendente
1. Homologar imagem candidata com os dois bancos e credenciais autorizadas, preservando contratos MAPA e seus webhooks. Montar log agregado Trade em leitura no coletor central e avaliar rotação/reconciliação.
2. Publicar central no serviço mapa-analytics existente, manter aliases e /healthz legado. Validar MAPA e Trade com eventos sintéticos removidos após teste.
3. Trocar upstream Nginx Trade para rota central autenticada, preservando tracker, consentimento e contagem agregada; remover processo Node local apenas após validar ponta a ponta. Backup e rollback em ambos serviços.
4. Conciliar configuração EasyPanel, documentação e registry Intelligence. Renomeação técnica só após validar dependências.
5. Hotmart Trade e Meta Trade ainda requerem homologação própria.
Nenhum ambiente produtivo alterado nesta etapa.
