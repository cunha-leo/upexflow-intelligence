# Conciliação de produção — UpexFlow Intelligence, MAPA T05 e Trade
Data-base: 10/12/2026 (BRT). Estado levantado diretamente nas imagens Docker e fontes EasyPanel. Esta documentação descreve um checkpoint, não autoriza redeploy automático.

## Os três serviços ativos, preservados e separados
| Função | Serviço EasyPanel | Imagem validada |
| --- | --- | --- |
| Dashboard MAPA + Trade | ai-hub_upexflow-intelligence | mapa-t05-br-latam-20261210-r9 |
| Landing Trade | projects_upexflow_external-trade-landing | trade-hotmart-new-20261210-r5 |
| Coletor MAPA + Trade | projects_upexflow_mapa-analytics | central-hotmart-trade-new-20261210-r4 |

Todos permaneceram em 1/1. As imagens não foram substituídas nesta conciliação. O dashboard r9 havia passado em testes Linux, respondido /healthz, /readyz e consultas BR/ES. As consultas Meta podem ter atraso de entrega e não equivalem a vendas.

## Fonte versionada
- Base inicial: branch Trade fix/trade-hotmart-newproducts-20261210, commit 437d180, descendente do MAPA T05 c260203. Preservados os arquivos e hashes de landing e coletor da entrega Trade.
- A VPS executava avanços não versionados integralmente na branch: jornada Trade todas as origens / orgânico / direto, radar consolidado, parâmetros de origem e agregados comerciais. Os módulos de dashboard divergentes foram restaurados da imagem r9 e adicionados ao Git.
- Campos T05 permanecem isolados: BR mapa_criterio_t05_br_202612 -> Hotmart 9097865, prefixo xcod ma; LATAM mapa_criterio_t05_latam_202612 -> Hotmart 9205660, prefixo xcod ml. Anúncios/objetivos diferentes não devem ser somados.
- Trade: produto legado 4083679, Brasil 9217099 e Internacional 9217282; consulta comercial conserva os três IDs. Order bump internacional é opcional e não deve disparar sequência própria de carrinho.
- A versão main anterior possuía documentação arquitetural exclusiva (README); incorporada por merge, sem eliminar documentação do Trade.
- Não usar o PR histórico #14 para um merge direto: pré-snapshot Trade de produção. Esta conciliação tem precedência sobre aquele PR.

## Fonte EasyPanel e ambiente
- Dashboard: /etc/easypanel/projects/ai-hub/upexflow-intelligence/code/dashboard. Backups e snapshot: /root/deploy/intelligence-mapa-t05-br-es-20261210-r9/HOST-CODE-BACKUP-BEFORE-SYNC e BEFORE-DEPLOY-SERVICE-INSPECT.json.
- Landing: /etc/easypanel/projects/projects_upexflow/external-trade-landing/code. Atualizados sem deploy: index.html, privacidade.html, trade-analytics.js e Dockerfile.
- Coletor: /etc/easypanel/projects/projects_upexflow/mapa-analytics/code. Atualizados sem deploy: server.mjs, package.json, package-lock.json e Dockerfile.
- Backup integral pré-sincronização dos últimos dois serviços: /root/deploy/mapatrade-production-source-qa-20261210/HOST-EASYPANEL-BACKUP-BEFORE-SYNC.
- Manifesto de alteração e hashes anteriores/novos: /root/deploy/mapatrade-production-source-qa-20261210/SOURCE-SYNC-MANIFEST.json.
- Dockerfiles dos dois serviços reconstroem sobre bases anteriores testadas (landing trade-ads203-tracking-20261210-r4; coletor central-latam-r3-20261210), não sobre nginx/node genéricos. Bases verificadas na VPS. Em alteração futura de dependências, atualizar o baseline explicitamente.
- Imagens de teste foram construídas sem trocar serviço. Os arquivos críticos dos candidatos reproduziram os hashes da landing r5 e do coletor r4.
- A pasta do app Intelligence mantém documentação e integrações históricas além do dashboard; para landing/coletor consultar as pastas de serviço próprias, não seus espelhos antigos.

## Hashes críticos do runtime e da fonte reconciliada (SHA256)
| Componente | Arquivo | Hash |
| --- | --- | --- |
| Intelligence | app.js | 9ab7be85422fce9a95f592199567b9096623f9ef47f096a90eb47c7cfcd632bd |
| Intelligence | campaign_scope.py | eb21f7a6582468bcfd9c461c2605bd52f7aae63660a73986e518780c877f5650 |
| Intelligence | trade.js | 2ad756a267a5016f041295067c79fe866eea9af98dca948805af95e7c71c9184 |
| Intelligence | meta_insights.py | 9014b4a9bab3619cafaaec788f71d0226307906d39614e1cf9b62d7c8e7a45c7 |
| Landing Trade | index.html | 0eb87600eb4e0f913d21cb517ada39006dbf3fea83eda535bde5f1e2705f700b |
| Landing Trade | privacidade.html | 45ab392f272936ebb259a336037e263e4145790464e063bdeaddbf2f0722907b |
| Landing Trade | trade-analytics.js | 30a1a22bcf0666501a6e7d874921835a0ebeec30cd4b43e485821dfc9d92932c |
| Coletor | server.mjs | c3816c5afa88435118febf7be139a769ed7750ea5989eaa52a32a81422250ace |
| Coletor | package.json | c68e882757b004e5ffa19e9228aa5fa4b00e9dc2fbc1ac440b7ef1858b26abb8 |
| Coletor | package-lock.json | 606997ee9931ea727fb01d64e2dc0d9b6873cb29f4f2e385ce60b456f34a06ed |

## Regras de release futuro (gate obrigatório)
1. Partir desta versão Git reconciliada; verificar branch e commit alvo, divergência com runtime do EasyPanel e mudanças de agentes concorrentes.
2. Executar deploy/verify-production-sources.py na VPS. Falhas indicam drift e exigem revisão antes de implantação; atualizar os hashes do gate apenas por nova release aprovada e testada.
3. Rodar testes Python Linux e sintaxe JS. Para landing/coletor, construir imagem candidata e comparar hashes e eventos sem disparar webhooks reais.
4. Preservar os volumes, credenciais externas, Authelia/Traefik, projeto EasyPanel visível, SMTP e serviços compartilhados.
5. Fazer deploy somente com imagem identificada e plano de rollback; verificar saúde, endpoints, Meta/first-party/Hotmart e readback de ponta a ponta.
6. Não mudar campanhas Meta, ofertas Hotmart, webhook, cadência de carrinho, pixel ou imagens já publicadas como efeito colateral da conciliação.

Este checkpoint reduz o risco de rebuild a partir de fontes antigas. Não elimina riscos de alterações futuras sem seguir estes gates.

## QA final
- Python unittest em Linux (imagem r9, código Git conciliado): **66 testes aprovados**.
- Sintaxe JS verificada para dashboard, Trade, coletor e telemetria da landing.
- Imagens de teste de landing e coletor construídas sem alterar serviço; hashes dos arquivos ativos iguais aos candidatos.
- Verificação independente de fonte EasyPanel vs runtime: **SOURCE_RUNTIME_PARITY_OK**, 3 serviços, em leitura ao vivo.

## Delta posterior — R10 MAPA LATAM (10/12 BRT)

Este documento registra o checkpoint R9 original. A imagem de produção da Intelligence foi atualizada posteriormente, com QA e readback, para mapa-t05-latam-catalog-20261210-r10 exclusivamente para corrigir a ausência do espanhol no catálogo dinâmico do painel unificado. R10 prevalece sobre R9 para o serviço Intelligence. Trade landing r5 e coletor r4 continuam idênticos; o Git deve ser considerado canônico no commit de merge posterior do PR #16. Leia MAPA-T05-LATAM-DYNAMIC-CATALOG-20261210.md para escopos, testes e rollback.
