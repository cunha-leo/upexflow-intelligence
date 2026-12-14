# ⚠️ LEITURA OBRIGATÓRIA DE AGENTES — REGRA VIGENTE (14/12/2026)

> **Release MAPA R2 (14/12/2026):** as duas landings agora carregam um único código de analytics em `/mapa/js/mapa-analytics-appfirst.js?v=mapa-unified-20261214-r2`. Imagem ativa documentada: `mapa-unified-20261214-r2`. **Antes de qualquer rebuild, leia [MAPA T06 — Analytics unificado R2](docs/MAPA-T06-ANALYTICS-UNIFICADO-20261214.md)** e utilize o fonte preservado em [releases/mapa-t06-20261214](releases/mapa-t06-20261214/mapa-analytics-appfirst.js). As descrições anteriores de R1 são históricas, não instruções de downgrade.\n\n


**ANTES de criar, importar, editar ou publicar qualquer produto, campanha, criativo, landing, Pixel, analytics, checkout ou multicarrinho, leia na íntegra:**

1. [LEIA-PRIMEIRO-ANALYTICS-E-CAMPANHAS.md](LEIA-PRIMEIRO-ANALYTICS-E-CAMPANHAS.md) — runbook obrigatório, matriz de testes, HTTP 204, PostgreSQL, privacidade e handoff.
2. [docs/ANALYTICS-INDEPENDENCIA-FONTES-20261213.md](docs/ANALYTICS-INDEPENDENCIA-FONTES-20261213.md) — contrato de independência API própria ↔ Pixel Meta e histórico Travessas.
3. [HANDOFF-INTELLIGENCE-12-20261214.md](HANDOFF-INTELLIGENCE-12-20261214.md) — estado de produção, falha HTTP 503, correções e validação completa MAPA BR/LATAM.

**PROIBIDO declarar uma campanha/produto pronto sem testar por links reais de cada anúncio que a API própria funciona sem abrir/aceitar o popup do Pixel.** Rejeição/GPC devem ser respeitados. Browser in-app sem crypto.randomUUID deve funcionar por crypto.getRandomValues, sem cookies, fingerprint ou identidade persistente. Um script emitindo eventos não basta: confirmar POST 204, persistência em PostgreSQL e leitura no Intelligence por campanha/criativo. Conferir proxy/segredo sem publicá-lo, oferta vigente na Hotmart e multicarrinho. Distinguir Meta LPV de page_view próprio; não inventar retroatividade.

**Produção de referência após auditoria 13/12:** landing MAPA BR + ES r1 com integração proxy/segredo restaurada; coleta real (204/DB) homologada em QA e base de QA limpa. Frontend Intelligence em atualização para tabela F/G/H T06; confirmar imagem ativa no Swarm antes de presumir versão. A seção R10 abaixo é registro histórico, não instrução para fazer downgrade. Não reconstruir serviços nem sobrescrever builds posteriores.

---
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
