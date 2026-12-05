# Arquitetura — UpexFlow Intelligence

## Finalidade
Dashboard privado e móvel para consolidar métricas de aquisição e jornada. O primeiro módulo é MAPA Marketing Intelligence.

## Execução
- Um App service independente dentro do projeto EasyPanel existente ai-hub; nome do serviço upexflow-intelligence.
- Imagem Python 3.13, backend HTTP simples, frontend estático.
- Porta interna 8080; escuta em 0.0.0.0 dentro do container.
- Persistência apenas em /app/data para snapshots técnicos e importações manuais.
- Health check em /healthz; prontidão de fonte em /readyz.

## Fontes
1. Meta Marketing API v27.0: leitura de Insights por campanha/anúncio; token somente no servidor.
2. PostgreSQL mapa_analytics: consultas read-only às tabelas public.analytics_events e public.analytics_hotmart_events.
3. Landing MAPA: health check HTTP simples.
4. Hotmart: somente eventos com xcod exclusivo de anúncio são associados à campanha. Vendas históricas sem xcod permanecem sem atribuição.

## Isolamento e segurança
- O dashboard não recebe permissão para alterar campanhas.
- Credencial PostgreSQL exclusiva, SELECT somente nas tabelas de eventos analíticos.
- Não consulta tabelas de compradores ou compras na primeira versão.
- O navegador nunca recebe token Meta ou senha do banco.
- A rota pública deve passar pelo Traefik e Authelia (two_factor).
- Sem CORS aberto; POST valida Host e Origin.
- Falhas de fonte são mostradas como indisponibilidade, nunca convertidas silenciosamente em zero.

## Rede
O serviço fica em um projeto EasyPanel independente. Para consultar o banco existente, usa o alias global do serviço PostgreSQL, projects-upexflow-products-db, na rede compartilhada do proxy. Não ingressa na rede interna do projeto upexflow existente nem acessa o container Node.

## Evolução
O versionamento nasce no repositório privado cunha-leo/upexflow-intelligence. main = produção; develop = homologação. O coletor MAPA Analytics existente permanece independente e não será substituído.
