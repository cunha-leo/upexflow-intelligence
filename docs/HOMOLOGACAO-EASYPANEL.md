# Homologação EasyPanel — 14/12/2026
- Projeto: ai-hub
- Banco: intelligence-db (PostgreSQL 17) gerenciado e isolado no EasyPanel.
- Web e API: um serviço intelligence-web, Dockerfile da raiz do repositório.
- Repositório: cunha-leo/upexflow-intelligence, branch feature/modular-rebuild-20261214.
- Env de serviço web: DATABASE_URL (host interno do Postgres) e INTELLIGENCE_ADMIN_TOKEN, ambos secretos fora do Git.
- Acesso externo: não publicar antes de autenticação no gateway e testes reais.
- Deploy reprodutível por commit/branch; produção legado intocável.
- Este arquivo documenta o processo, não equivale a homologação funcional.
