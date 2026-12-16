# CHECKPOINT — Migração operacional do Intelligence (16/12/2026 UTC)

## Infraestrutura e segurança
- EasyPanel: intelligence-web e intelligence-db ativos; legado upexflow-intelligence preservado.
- Novo web e PostgreSQL 17 com DATABASE_URL e INTELLIGENCE_ADMIN_TOKEN injetados pelo EasyPanel (segredos fora do repositório).
- Branch isolada feature/modular-rebuild-20261214; nenhuma alteração em main.
- Nenhum endpoint público novo, nenhuma campanha modificada na Meta/Hotmart, nenhum workflow n8n alterado.

## Dados reais importados (somente cadastro e agregados)
- 2 portfólios, 3 produtos: MAPA, Trade em Números, Travessas que Encantam.
- 14 campanhas com IDs Meta e vínculo de produto: MAPA 10, Trade 2, Travessas 2.
- Último catálogo do legado marcou 3 como ACTIVE; isso não equivale à confirmação de entrega em tempo real.
- 8 snapshots históricos agregados e sem dados pessoais de visitas, de 5 chaves de campanhas MAPA.
- Dados em marketing.legacy_scope_snapshots: leitura histórica e com janelas possivelmente sobrepostas, NÃO somar snapshots como visitas únicas.
- Não foram importados eventos individuais, PII, credenciais, compras reais ou webhooks.

## Funcionalidade nova nesta etapa
- Migrations 003_legacy_catalog e 004_legacy_aggregated_snapshots.
- tools/import_legacy_catalog.py importa catálogo por GET interno autorizado e transação idempotente.
- tools/export_legacy_aggregates.py elimina visit_id, dados recentes e eventos individuais.
- tools/import_legacy_aggregates.py recebe apenas agregados filtrados, transação idempotente.
- módulos/integrations/legacy_read.py: conector TEMPORÁRIO read-only da API do legado.
- API protegida por token: /api/operations/overview, /diagnostics e /history.
- Front: painel operacional com contagens reais do novo DB, saúde das fontes do legado e arquivo histórico resumido.
- Fonte Meta do legado estava unavailable na consulta geral; Hotmart não verificada. Indicadores não substituem fontes atestadas.

## Ainda NÃO concluído — impedimentos para apagar o legado
- Meta Ads API nativa no novo, métricas por anúncio/conjunto, gráficos e comparações reais.
- Hotmart, pagamentos/reembolsos com webhook autenticado e dedupe.
- First-party analytics e funil com ingestão própria, consentimento e reconciliação por campanha.
- Diagnósticos operacionais completos, IA, motor de PDF, conexão Desk.
- Bibliotecas de criativos/experimentos; monitoramento e minerador.
- Integração funcional de resultados dos carrinhos existentes no n8n.
- Authelia e controle por usuário/homologação da interface, cutover e rollback.
- O conector read-only depende explicitamente da existência do legado e não é uma migração definitiva.

## Regras de corte
Não parar nem destruir upexflow-intelligence enquanto qualquer fonte ou rota crítica depender dele.
Verificar paridade por portfólio, janela, campanha e fonte; assegurar backups, volumes, domínio,
credenciais, segurança e rollback; somente após isso planejar desligamento.
## QA de interface desta revisao
- Navegador Edge headless em desktop 1440px e mobile 390px com respostas simuladas.
- UI exibiu 14 campanhas, filtro operacional e ao menos um snapshot; sem erro JS e sem overflow horizontal.
- Auditoria visual identificou caracteres corrompidos na copy nova. Corrigidos por entidades HTML e escapes Unicode em JS.
- QA de interface usa mocks para as respostas; endpoints reais da VPS foram validados separadamente.
- CI do commit da funcionalidade passou nos jobs de contratos e PostgreSQL.
## Visualizacao de historico na interface
- Dashboard tem grafico de barras por snapshot de MAPA para visitas, cliques no checkout e interesse no app quando existentes.
- Sem taxa de conversao inventada: barras exibem apenas volumes brutos do mesmo snapshot.
- QA headless Edge (1440px, 390px) validou 3 metricas, nenhum overflow horizontal e nenhum erro JS.
