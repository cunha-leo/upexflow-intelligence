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
- DATABASE_URL e INTELLIGENCE_ADMIN_TOKEN ainda nao configurados no intelligence-web.
- /health retorna HTTP 503 enquanto faltam credenciais.
- Sem dominio de homologacao.
- Gateway Authelia e autorizacao de usuarios nao homologados.
- Captura first-party real e webhooks Meta/Hotmart ainda nao implementados.
- Integracao operacional com campanhas reais ainda nao realizada.
- Design final e migracao do legado ainda nao homologados.

## Regra
Nao alterar, reiniciar ou remover o Intelligence legado. Nenhum novo servico fora do EasyPanel.
O codigo de release sai exclusivamente do Git. Nao anunciar homologacao E2E ate
testar CRUD real, login/gateway e integracoes.
