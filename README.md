# Fundacao do UpexFlow Intelligence

Fonte de verdade: Git, branch feature/modular-rebuild-20261214.
Leia docs/EXECUCAO-20261216.md para o estado mais recente, integrações e bloqueios de cutover.

## Execucao local (somente testes, sem Docker)
python -m unittest discover -s tests -v
node --check apps/web/app.js

## Deploy de homologacao
Uma aplicação intelligence-web, um banco intelligence-db, ambos visíveis no EasyPanel.
Não executar serviços fora do painel. Configurar segredos via Ambiente; nunca gravar segredos no Git.
Não publicar domínio sem gateway Authelia e autorização aprovada.

## Sincronização manual de agregados (sem PII)
scripts/sync_daily_aggregates.py somente no host VPS autorizado:
python3 scripts/sync_daily_aggregates.py
python3 scripts/sync_daily_aggregates.py --apply
Requer acesso ao Docker Swarm local para os bancos já existentes. Não altera bancos de origem.
A execução é manual; dados são snapshots históricos, não streaming nem compras únicas.
