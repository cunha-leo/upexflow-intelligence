# Release vigente R10 — catálogo MAPA BR + LATAM (10/12 BRT)

**Não sobrescrever a r10 com documentação ou fontes r9.** O serviço Intelligence agora usa mapa-t05-latam-catalog-20261210-r10; a landing Trade permanece r5 e o coletor compartilhado r4. Leia docs/MAPA-T05-LATAM-DYNAMIC-CATALOG-20261210.md e docs/PRODUCTION-MAPA-TRADE-RECONCILIATION-20261210.md. O guard de release é deploy/verify-production-sources.py; as três fontes EasyPanel possuem backup e hashes de produção. Meta, Hotmart e n8n não foram modificados pelo patch.

﻿# AGENTS — UpexFlow Intelligence

## Papel
Este repositório é a fonte versionada do produto interno UpexFlow Intelligence. O repositório é independente do monorepo cunha-leo/upexflow e do ai-hub/LIFE MCP.

## Fonte canônica MAPA+Trade — 10/12/2026

Antes de qualquer atualização, leia docs/PRODUCTION-MAPA-TRADE-RECONCILIATION-20261210.md. O serviço Intelligence ativo usa mapa-t05-br-latam-20261210-r9. A reconciliação preserva Trade (4083679, 9217099, 9217282) e MAPA (9097865, 9205660) em escopos distintos. Não reconstruir a imagem ativa a partir de commit antigo; verificar a origem do EasyPanel e os hashes das três imagens. PR histórico #14 não deve ser mergeado diretamente.

## Regras
- Preservar o baseline importado; não reconstruir o dashboard do zero.
- Separar aplicação, integrações, configuração de deploy e documentação.
- Não armazenar credenciais, tokens, senhas, chaves, dados de compradores, exports de anúncios, snapshots pessoais ou dumps de banco.
- A Meta Marketing API deve operar somente com permissões de leitura.
- PostgreSQL deve usar credencial dedicada com privilégios mínimos; evitar acesso a tabelas comerciais com dados identificáveis.
- Não expor a aplicação diretamente à internet sem Authelia.
- Não alterar campanhas, orçamento, checkout, Hotmart, landing, coletor ou banco comercial a partir do dashboard.
- Falhas de fonte devem aparecer como indisponibilidade, nunca como zero ou fallback silencioso para outro período/campanha.
- Cada alteração relevante deve ter commit pequeno, teste, evidência e atualização do README/runbook.
- main representa produção; develop representa homologação. Não fazer commit direto na main após a importação inicial.

## Publicação
- Serviço App independente dentro do projeto EasyPanel existente `ai-hub`.
- Nome do serviço: `upexflow-intelligence`.
- Serviço da aplicação visível no EasyPanel.
- Roteamento HTTPS pelo Traefik e autenticação Authelia.
- Segredos provisionados fora do Git.
- Health check, smoke test por domínio, confirmação de versão e rollback documentado.
