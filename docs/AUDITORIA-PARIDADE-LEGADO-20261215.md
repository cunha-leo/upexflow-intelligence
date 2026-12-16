# Auditoria de paridade e migração do Intelligence legado
Data-base: 15/12/2026. Auditoria read-only na VPS e no repositório de homologação.

## Evidências do estado atual
- EasyPanel ai-hub: upexflow-intelligence legado, intelligence-web e intelligence-db coexistem.
- Novo /health 200 com PostgreSQL conectado e token administrativo configurado no EasyPanel.
- Novo PostgreSQL: 2 portfólios, 0 produtos, 0 campanhas e 0 eventos no momento da auditoria.
- Novo Core/Marketing: CRUD e PATCH de campanha testados na homologação, CI aprovado.
- Novo front: responsivo, estilos separados, JS dinâmico para cadastro/edição/filtro e preflight; NÃO possui gráficos reais de aquisição ou funil.
- Legado /healthz, /readyz e /api/overview?days=3 respondem 200; retorna analytics, Meta, Hotmart, landing e limites.
- Visão geral do legado apresentou aviso de histórico indisponível e meta.available=false nesse recorte; saúde das fontes NÃO presumida.

## Matriz de paridade
| Capacidade | Legado | Novo | Pendência |
| --- | --- | --- | --- |
| Portfólios, produtos, campanhas | Catálogo e escopos existentes | CRUD em DB novo | Importar e reconciliar cadastros |
| Meta anúncios e conjuntos | Meta insights, meta-live, campaign-lab | Não integrado | Adaptador read-only e paridade |
| Analytics da landing e funil | campaign_scope, conversion_radar | Tracking_events vazio; cálculo puro migrado | Ingestão, escopo, consentimento |
| Hotmart checkout, compras, reembolsos | Consultas no legado, fontes por verificar | Não integrado | Webhooks autenticados, dedupe |
| Trade e multiportfólio analítico | trade_scope e catálogo | Cadastro apenas | Escopos e confrontação de KPIs |
| Experimentos e criativos | creative_library, journal, campaign_lab | Não migrado | Leitura primeiro, escrita depois |
| Diagnósticos | engine/runtime, PDF, Desk | Placeholder | Contratos, processamento e QA |
| IA | ai_providers e endpoints | Não migrada | Vault, autorização, limites |
| Carrinhos | n8n externo no ecossistema | Placeholder | Integração sem duplicar automação |
| Dashboard operacional | 37 títulos/seções no HTML e scripts | Admin inicial responsivo | Recriar KPIs e drill-down |
| Segurança | Authelia do ecossistema | Token API, sem gateway validado | Perfis, autenticação, auditoria |

## Primeira migração segura
- modules/marketing/analytics/conversion_radar.py copiado do container legado para branch isolada.
- Cálculo determinístico: cliques de checkout com exploração, sem sinal prévio ou não classificáveis.
- Quatro testes de escopo, classificação, notificações Hotmart e privacidade.
- Não conectado ao banco/eventos ainda: nenhuma alegação de dashboard funcional.

## Portões para desligar legado
1. Inventário de endpoints, fontes, esquemas, contratos e volumes atuais.
2. Adaptadores read-only Meta, Hotmart, analytics e relatórios por campanha.
3. Reconciliação de cadastros e histórico com janelas temporais e UTMs iguais.
4. Ingestão first-party/webhooks: consentimento, autenticação e idempotência.
5. Completar dashboard, diagnósticos e IA; sem duplicar funções nativas de Desk/n8n.
6. Homologação de paridade, segurança, UX, transações e rollback.
7. Cutover controlado e observação; exclusão do legado somente depois de evidências e backups.

Nunca parar nem remover o legado antes de equivalência operacional comprovada.
