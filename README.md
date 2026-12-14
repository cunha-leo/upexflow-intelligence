# UpexFlow Intelligence
Nova implementação modular, isolada do legado.

## Regras
- Produção legada intocável até migração homologada.
- Módulos com contratos, dados e testes independentes.
- Um painel para múltiplos portfólios, produtos e campanhas.
- Landing pages e produtos comerciais pertencem ao PressOpen.
- Configuração de UTMs e eventos por campanha, sem alterar código.
- Publicação por release versionado, testes e rollback.

## Estrutura
apps/web: painel
apps/api: API e ingestão
modules/: capacidades encapsuladas
packages/contracts: contratos estáveis
database/migrations: migrations versionadas
docs/: arquitetura e governança

Status: fundação inicial, sem serviços publicados.
