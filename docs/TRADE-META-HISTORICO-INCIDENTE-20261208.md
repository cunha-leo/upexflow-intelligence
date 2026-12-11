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
