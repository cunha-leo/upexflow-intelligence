# Segurança e homologação
- API administrativa exige INTELLIGENCE_ADMIN_TOKEN para POST.
- Não publicar diretamente na internet: autenticação do gateway e autorização por usuário ainda pendentes.
- GET deve permanecer acessível apenas via túnel/loopback até RBAC implementado.
- PostgreSQL de desenvolvimento isolado; credenciais de exemplo não devem ser usadas na VPS.
- Nenhum webhook público de compra ou coleta de eventos habilitado nesta etapa.
