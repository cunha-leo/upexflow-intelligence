# UpexFlow Intelligence — estado inicial da nova arquitetura
Data-base: 14/12/2026

## Fonte oficial
- Repositorio: cunha-leo/upexflow-intelligence
- Branch isolada: feature/modular-rebuild-20261214
- Servicos novos EasyPanel (ai-hub): intelligence-web e intelligence-db
- Legado: upexflow-intelligence (preservado, nao migrado).

## Realmente implementado
- PostgreSQL 17 novo e isolado, schemas core e marketing.
- Migrations 001_initial e 002_campaign_tracking aplicadas.
- API de portfolios, produtos e campanhas; configuracoes Meta/Hotmart/UTM.
- Contrato de tracking de leitura e preflight de configuracao.
- Painel web basico, app e API no mesmo servico intelligence-web.
- Autorizacao Bearer para todas as rotas administrativas.
- Testes de contrato/HTTP e teste SQL transacional na VPS.

## Incompleto / bloqueado
- DATABASE_URL e INTELLIGENCE_ADMIN_TOKEN configurados e verificados no intelligence-web pelo EasyPanel em 15/12/2026.
- /health retorna HTTP 200 apos deploy; banco PostgreSQL conectado.
- Sem dominio de homologacao.
- CRUD real portfólio/produto/campanha, PATCH, tracking e preflight validados com registros temporários removidos; gateway Authelia e autorização de usuários ainda pendentes.
- Captura first-party real e webhooks Meta/Hotmart ainda nao implementados.
- Integracao operacional com campanhas reais ainda nao realizada.
- Design final e migracao do legado ainda nao homologados.

## Regra
Nao alterar, reiniciar ou remover o Intelligence legado. Nenhum novo servico fora do EasyPanel.
O codigo de release sai exclusivamente do Git. Nao anunciar homologacao E2E ate
testar CRUD real, login/gateway e integracoes.

## Marco de homologacao 15/12/2026
- Ajuste feito pela aba existente do Edge autenticada no EasyPanel, usando Desktop Remote e UI Automation.
- Segredos persistidos no editor Ambiente e leitura de retorno positiva; nunca salvos no Git.
- Deploy EasyPanel, resposta /health 200 com database ok.
- CRUD HTTP real: POST portfolio 201, produto 201, campanha 201, PATCH 200, tracking/preflight 200, persistencia validada.
- Registros temporarios de QA removidos após os testes; campanhas de producao nao alteradas.
- Falta ainda homologar acesso Authelia, ingestao first-party e fontes Meta/Hotmart.
