# Intelligence — publicação do catálogo dinâmico (08/12/2026, BRT)

## Publicação executada

- Serviço EasyPanel existente: `ai-hub / upexflow-intelligence` (não foi criado serviço novo).
- Fonte do EasyPanel alterada de `develop` para `feature/analytics-central-multiportfolio` e **persistência verificada após recarregar**.
- Botão **Implantar** acionado na interface do próprio EasyPanel. O Swarm substituiu o contêiner anterior pela nova imagem construída pelo EasyPanel (`easypanel/ai-hub/upexflow-intelligence:latest`), com estado `healthy`.
- Número total de serviços Swarm mantido: **33**.
- A imagem `catalog-r3-20261208` continua existindo como candidata local anterior; a implantação efetiva foi via GitHub/EasyPanel, **não** por atualização manual do Swarm.
- O volume `/app/data` e os mounts existentes do MAPA foram preservados.

## Verificações reais após a publicação

| Verificação | Resultado |
| --- | --- |
| `/healthz` | HTTP 200 |
| `/readyz` (banco MAPA) | HTTP 200 |
| `/` | HTTP 200 |
| `/trade.html` | HTTP 200 |
| `/trade.js` | HTTP 200 |
| `/api/catalog?portfolio=1626300369207995` | HTTP 200, `current`, 6 campanhas vinculadas e 1 sem associação confirmada |
| `/api/catalog?portfolio=350666871461151` | HTTP 200, `authorization_required`, ADS202 preservada no catálogo legado |
| `/api/catalog-scope` MAPA T04 | HTTP 200, Meta `available=true`, Analytics `complete_aggregates=true`, `errors=[]` |
| `/api/catalog-scope` com portfólio incorreto | HTTP 400, isolamento preservado |
| `/api/catalog-scope` Trade ADS202 | HTTP 200, Meta `authorization_required`; Analytics e chegadas indisponíveis por ausência de credencial de leitura no Intelligence |
| Navegação pelo Edge autenticado | Link `Catálogo de campanhas` aberto e seleção MAPA sincronizada |

## Pendências sem mascaramento

- Autorizar leitura Meta para a conta de anúncios do portfólio Leonardo Cunha no servidor; o conector Windsor no chat **não** equivale à credencial do serviço.
- Associar de forma autorizada a credencial já preparada do banco `trade_analytics` ao serviço Intelligence. A operação anterior de provisionamento de segredo foi bloqueada por política de ferramenta. Não tentar contornar o bloqueio; sem a credencial os indicadores Trade continuam *indisponíveis*, não zero.
- Homologar HOTTOK/webhook Trade e reconciliar leitura de vendas da Hotmart.
- Incluir uma interface de cadastro/vínculo para campanhas ambíguas, que permanecem não atribuídas por segurança.
- Planejar integração da branch ao fluxo estável `develop` sem perder o estado de produção configurado no EasyPanel. Implantação automática continuava desativada na inspeção.

**Precedência:** este registro de QA posterior substitui qualquer nota anterior que descreva o dashboard como não publicado. A equivalência total de dados Trade/Hotmart ainda não está concluída.
