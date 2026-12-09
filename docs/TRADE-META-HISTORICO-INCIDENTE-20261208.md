# ADS202 — reconciliação do histórico Meta após exclusão de anúncio

Data de apuração: 08/12/2026, BRT. Projeto UpexFlow Intelligence; conta Trade 1664444068796205.

## Evidência

- A Meta, pela leitura independente Windsor.ai, conservou os totais ADS202 de R$ 9,49, 204 impressões e 25 cliques no link.
- O dashboard Trade mostrou R$ 0 e zero impressões na consulta após a exclusão do C01, apesar de conservar 34 requisições HTTP de chegada.
- O Gerenciador de Anúncios, após descartar uma exclusão pendente com erro, mostrou exatamente dois anúncios salvos: C02 — Organização para 2027 e C03 — Clareza de resultados. Ambos estavam desativados.
- As linhas antigas no editor e a tabela principal não coincidiam durante o incidente; o editor carregava exclusões/drafts anteriores.

## Causa e correção de código

O leitor `meta_insights.py` normalizava apenas as linhas por anúncio retornadas e verificadas no catálogo. Depois que um anúncio é excluído, o detalhamento da API pode deixar de trazê-lo, apesar de os totais históricos permanecerem no nível da campanha.

No portfólio Trade, a correção torna a consulta **Meta Insights da campanha** a fonte primária e obrigatória para impressões, investimento, cliques e alcance. Os relatórios por anúncio e por dia passam a ser acessórios. A correção valida campanha e totais, identifica incompletude do detalhamento e não atribui artificialmente dados do anúncio excluído a anúncios novos. O comportamento MAPA não é alterado.

Teste regressivo: `tests/test_trade_meta_history.py`. Testes Trade e R2 também executados. A suíte completa tem quatro falhas preexistentes de `os.geteuid` nos testes de cofre POSIX executados no Windows, sem relação com o ajuste.

## Gate operacional

**Código versionado não equivale a reparo em produção.** Não atualizar a imagem do EasyPanel antes de conferir e persistir configurações já aplicadas no Swarm: leitor do banco Trade, Meta token TRADE e HOTTOK no coletor. O deploy deve envolver apenas o serviço Intelligence existente, nunca criar serviços ou bancos. Após atualização, validar `/healthz`, `/readyz`, `/api/catalog-scope`, agregados Meta Trade, chegadas HTTP, MAPA e rollback.

O presente ajuste não liga os dois anúncios desativados, não modifica campanhas/orçamentos, não edita landing, checkout ou dados comerciais.

## Implantação de recuperação — 09/12/2026 BRT

- **Publicado e validado na VPS:** serviço EasyPanel/Swarm existente `ai-hub_upexflow-intelligence` com imagem `easypanel/ai-hub/upexflow-intelligence:trade-history-a091ddc`. Não criou serviço adicional; total mantido em 33 serviços.
- Patch da imagem preparado como camada mínima sobre `easypanel/ai-hub/upexflow-intelligence:latest` (baseline preexistente), substituindo apenas `/app/meta_insights.py` e `/app/trade.js`. Diretório protegido `/root/deploy/intelligence-trade-history-fix-20261209`.
- Atualização Swarm em `start-first`, com `--update-failure-action rollback`; concluída com `Service ... converged`, serviço `1/1` e container saudável.
- **Validação real na API interna:** `/healthz=200`, `/readyz=200`, `/api/catalog-scope=200`; ADS202: gasto R$ 9,49, impressões 204, cliques no link 25, alcance 194, LPV Meta 0. Chegadas 34 (29 históricas + 5 novas), erros vazios.
- **Validação visual real:** `https://intelligence.upexflow.com/trade.html#campaigns` mostra precisamente os números acima, com aviso de detalhamento incompleto dos anúncios excluídos. Comportamento MAPA preservado por alteração limitada ao ramo TRADE.
- **Preservação da configuração em execução:** 16 variáveis de ambiente, quatro montagens e um Docker Secret no serviço Intelligence; bancos, coletor, landing e serviço Intelligence permaneceram `1/1`.
- **Backup de configuração na VPS:** `/root/deploy/backups/reconcile-20261209/` com inspeções de serviço e cópia do LMDB do EasyPanel, acesso root apenas.
- **Estado EasyPanel persistido:** a fonte do painel ainda aponta para `feature/analytics-central-multiportfolio`, com `autoDeploy=false` e 11 variáveis de ambiente registradas. O serviço runtime contém referências Trade extras e secret Docker Swarm que não foram reconciliados na persistência do painel.
- **BLOQUEIO IMPORTANTE:** não clicar em `Implantar`/deploy pelo EasyPanel antes de reconciliar as configurações permanentes de Intelligence e coletor. A implantação pelo EasyPanel pode retirar o Docker Secret e reverter para código antigo. Isto NÃO afeta a recuperação já ativa, pois `autoDeploy=false`. Para reversão controlada, usar os backups e o histórico de tarefa do Swarm; não reimplantar a partir de `latest` indiscriminadamente.
- Meta ADS202: dois anúncios aprovados `C02 — Organização para 2027` e `C03 — Clareza de resultados` preservados, ambos desativados. Nenhuma ativação, gasto adicional ou mudança na Meta nesta recuperação.
