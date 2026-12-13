# HUB07 — Diagnósticos comerciais | Estágio de homologação
Data: 13/12/2026 (BRT). **Não publicado nem conectado a dados reais.**

## Objetivo
Receber respostas dos quizzes UpexFlow, preservar o registro antes da análise, gerar orientação preliminar com IA, disponibilizar o PDF ao visitante por e-mail e apresentar o resumo na tela, encaminhando respostas e dossiê ao Desk. Independência de canais: falha no Desk não pode impedir a entrega ao visitante; falha de e-mail não pode descartar contato ou diagnóstico.

## Verificação do sistema existente
- O serviço `upexflow-intelligence` mantém dashboard Python com conectores de leitura PostgreSQL, segregados por campanha/portfólio.
- O coletor de eventos usa pools distintos para os bancos analíticos MAPA e Trade; não são repositórios de leads corporativos.
- O PostgreSQL deve ser reaproveitado fisicamente, com schema `upex_diagnostics` e um papel de ingestão dedicado **após decidir em qual banco lógico existente ele residirá**. Não reutilizar usuário de Ads/Hotmart nem credencial de leitura do Intelligence.
- O arquivo `integrations/diagnostics/001_diagnostics_schema.sql` é uma **migração proposta não executada**, com tabelas `submissions`, `events` e `outbox`.

## Implementado nesta homologação
- Nova aba **Diagnósticos** na navegação lateral do painel existente, seção **Central de Diagnósticos**, no mesmo hostname e serviço.
- Atalho em `trade.html` para a mesma seção, sem painel separado; breadcrumb do módulo indica UPEXFLOW e não MAPA.
- Cards de quiz, análise, PDF, aceite SMTP, aceite Desk, pendências, agendamentos confirmados e degustações iniciadas.
- Tabela privada de registros recentes. A API de leitura `GET /api/diagnostics-summary?days=7|30|90` opera somente se o registro já estiver configurado e homologado; caso contrário falha com HTTP 503. Nenhum zero é inventado.
- Testes locais de contrato: 8/8. Navegador Edge: 1440/390/320px, 0 overflow, 0 erros JS; navegação Trade → Diagnósticos confirmada.
- Nenhuma migração SQL executada, nenhum usuário de banco criado, nenhuma credencial salva, nenhum workflow ou envio ativado.

## Sequência obrigatória
1. Site valida consentimento, respostas, contato e limites; cria `external_id` UUID, sem segredos no navegador.
2. Intake autenticado no backend, por canal seguro, grava `submissions` de modo idempotente antes de IA/Desk/e-mail.
3. n8n existente coordena análise da IA a partir de dados consentidos, guardrails e retorno JSON validado; distingue fatos relatados, inferências e lacunas.
4. HTML institucional/PDF personalizado referenciado privadamente, sem disponibilizar PII em URL pública. Tela de sucesso mostra orientação somente após a análise real existir.
5. `outbox` independente para `email` e `desk` (sem duplicidade por destino); registra aceite do SMTP e do webhook, não confunde aceite com leitura ou contato criado.
6. Intelligence apresenta métricas por origem, etapas, eventos de acompanhamento e falhas. Desk continua responsável pelo CRM e pelo funil.
7. Links de agendamento, degustação e produto terão parâmetros de correlação; clique não é agendamento confirmado, teste nem compra.

## Entrega ao visitante e relacionamento
O PDF declara: “Este é um diagnóstico inicial elaborado a partir das suas respostas. As recomendações são hipóteses a confirmar conosco antes de definir a solução.” Cada frente terá CTA contextual. Entrega prioritária por e-mail com cópia acessível no navegador após autenticação/expiração apropriada. E-mails posteriores e IA exigem definição jurídica de finalidades e consentimentos, em separado da solicitação inicial.

## Bloqueios para ativação
1. Confirmar instância e banco lógico PostgreSQL apropriado, papel e permissões, backup, retenção e solicitação de exclusão.
2. Revisar Política de Privacidade (atual ainda descreve SQLite do contato) e base legal de análise por IA/marketing.
3. Definir provedor/modelo, prompt, filtro de dados sensíveis, custo e fallback verificável.
4. Homologar geração de PDF, endereço de remetente, SMTP Hostinger, reputação, SPF/DKIM/DMARC, expiração de link e idempotência de envio.
5. Verificar contrato real do webhook nativo do Desk antes de ampliar payload; não criar mensagens artificiais no Inbox.
6. Homologar E2E com dados fictícios, falha do Desk/SMTP/IA e readback dos estados.
7. Não publicar, migrar dados reais ou ativar workflow sem o gate de produção.

## Governança de release
O ponto de partida desta branch é o checkpoint R10 LATAM; nunca usar versão antiga para reconstruir ou publicar o Intelligence. Não foram modificados campanhas Meta, checkout/Hotmart, Landing Trade, coletor R4, dashboard R10, dados PostgreSQL, Desk ou workflow n8n.
