# Homologação EasyPanel — v0.1
Ambiente: isolado; não alterar upexflow-intelligence legado.

1. Criar serviço de banco intelligence-db (PostgreSQL 17) no projeto ai-hub.
2. Criar banco intelligence e credencial forte dedicada.
3. Aplicar database/migrations/001_initial.sql apenas no banco novo.
4. Criar serviço intelligence-web com Dockerfile apps/web/Dockerfile.
5. API: enquanto houver backend separado no código, usar serviço de homologação intelligence-api; consolidar em intelligence-web antes da arquitetura definitiva, se possível.
6. Configurar DATABASE_URL e INTELLIGENCE_ADMIN_TOKEN como secrets; nunca commitar.
7. Não expor API diretamente na internet. Exigir gateway e autenticação antes de publicar rota.
8. Realizar testes HTTP, CRUD, contrato, regressão e rollback antes de anunciar homologação.
9. Não conectar Meta, Hotmart ou campanhas reais durante esta etapa.
10. Não executar deploy via docker run ou compose fora do EasyPanel.
