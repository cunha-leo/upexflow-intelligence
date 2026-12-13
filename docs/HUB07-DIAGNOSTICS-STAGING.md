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

## Delta de implantação — 13/12/2026
As afirmações anteriores são o histórico da fase de preparação. A execução posterior foi autorizada e realizada nesta sessão.

- Reaproveitado PostgreSQL 17 existente `projects_upexflow_products-db`, dentro do banco lógico já existente `postgres`, novo schema `upex_diagnostics`. Migrações 001–004 aplicadas; três tabelas, permissões distintas para writer/reader, tokens privados e expiração/limpeza programada de registros.
- Nenhuma outra instância PostgreSQL ou serviço permanente criado. Segredos montados apenas nos serviços autorizados via Docker Swarm Secrets; não versionados.
- Intelligence atualizado **R10 → HUB07 R2**, serviço `ai-hub_upexflow-intelligence` 1/1, healthz e readyz HTTP 200, painel `#diagnostics`, consulta PostgreSQL confirmada.
- n8n existente: workflow `fKQnl4ZOrXCbfE9R`, com credencial SMTP Hostinger já utilizada para recuperação MAPA. Entrega PDF privado e confirma o aceite do SMTP na outbox independente.
- Fluxo fictício via banco: captação → análise simulada → PDF válido → acesso privado, limpeza do registro de ensaio. Fluxo adicional com Gemini e SMTP real: status `pdf_ready`, e-mail `accepted`; não confundir com leitura humana. Site Hub testado enviando o mesmo identificador (idempotência): `POST frentes 202`, `POST status 200`, `POST pdf 200`.
- Site `upexflow-hub` atualizado 1/1, healthz 200; seis quizzes acessíveis em produção, com autorização específica IA separada de marketing. QA Edge 18 verificações (6 páginas × 3 larguras), sem overflow/erro JS, testes Hub 34/34.
- Política de Privacidade dos três idiomas atualizada com finalidade de IA, armazenamento, e-mail, retenção e permissões. Fontes EasyPanel sincronizadas com imagem candidata e backup pré-sincronização em `/root/deploy/hub07-diagnostics-20261213`.
- **PENDENTE REAL:** Desk v1.147.0 atual possui zero registros em `public.webhook_sources`; integração de entrega ao Desk não deve ser declarada concluída. A outbox `desk` fica `pending`, preservando lead e documento no PostgreSQL. Agendamento real e degustação também não têm evento confirmado: não inventar conversões.
- Retenção, acesso e exclusão deverão ser monitorados; testes reais feitos com dados fictícios e envio ao endereço institucional, não a clientes.

## PDF institucional R2 — template fixo (13/12/2026)

- A IA produz exclusivamente o **diagnóstico estruturado em JSON** (observações, hipóteses, oportunidades, perguntas e próximo passo). A diagramação é 100% determinística via ReportLab, sem prompts de design.
- Design padronizado com grafite, dourado e creme: leitura do cenário, oportunidades, respostas declaradas, próximo passo e CTA real. Exemplo sintético verificado visualmente em **duas páginas A4**, sem cortes nem páginas vazias.
- Conversão de códigos dos seis quizzes para rótulos legíveis, em PT-BR/EN/ES, usando o arquivo estático `dashboard/diagnostics_options.json` extraído diretamente das traduções do Hub.
- CTA do PDF: WhatsApp institucional `553484432671` para soluções e parcerias, com referência DX; para produtos, MAPA ou catálogo público conforme o interesse. Sem link falso de agendamento. O CTA de e-mail também foi alinhado à jornada.
- E-mail do PDF é transacional e solicitado pelo visitante; autorização de marketing/remarketing permanece independente.
- QA: 18 combinações de frente e idioma geradas; testes específicos do PDF 6/6; suíte Linux disponível 73/73; link clicável de WhatsApp validado no PDF.
- Produção: imagem `easypanel/ai-hub/upexflow-intelligence:hub07-pdf-v2-20261213` derivada da imagem R4 realmente vigente, preservando funcionalidades das campanhas. Serviços Intelligence/Hub/n8n 1/1, healthz/readyz HTTP 200. Código-fonte do Desk intacto.
- PDFs anteriores **não são substituídos automaticamente**. O reenvio manual da versão nova sobre um registro antigo foi bloqueado pela política de segurança do Desktop Commander e não foi realizado. A nova diagramação passa a valer para novos diagnósticos.
- Observação: itens anteriores desta documentação descrevem o estado histórico de preparação. A conexão nativa com o Desk foi concluída e registrada separadamente em `HUB07-DESK-NATIVE-INTEGRATION.md`.
## PDF R3 — identificação humana e CTA clicável (13/12/2026)

- O documento usa o nome completo, e-mail, telefone/WhatsApp mascarado nos últimos quatro dígitos e data de emissão em São Paulo; o ID DX fica só no rodapé técnico.
- O CTA é um botão arredondado, centralizado e de largura limitada. A área inteira é um link real no PDF, verificado por leitura da anotação.
- Soluções e automações: "Continuar no WhatsApp". Parcerias: "Conversar sobre parceria". Produtos: caminho específico do MAPA ou catálogo. Não foi criado link fictício de agendamento.
- A IA produz somente diagnóstico estruturado em JSON; identidade visual, respostas e CTA são construídos pelo template determinístico.
- QA visual com dados fictícios: 2 páginas, sem sobreposição; e-mail e nome completos, telefone apenas final 5851, protocolo discreto. Anotação clicável de 227x40 pt.
- Compatibilidade: 18 combinações de frentes e idiomas, 8 testes específicos de PDF e 73 testes Linux. Todas as verificações aprovadas.
- Publicação feita sobre a imagem R5 então vigente (PressOpen Visual), não sobre uma imagem antiga. Nova imagem: easypanel/ai-hub/upexflow-intelligence:hub07-personal-cta-20261213-r6. Serviços Intelligence, Hub e n8n 1/1, healthz e readyz HTTP 200. Fontes e banco do Desk intactos.
- A mudança vale apenas para novos PDFs; anexos já enviados não foram alterados.

## PDF R4 — rodapé personalizado para destinatário (13/12/2026)

- Removido o identificador técnico DX do conteúdo visível do PDF, inclusive o rodapé. O registro interno permanece no PostgreSQL e na fila de integrações, sem ficar exposto no relatório do cliente.
- Rodapé em PT-BR: `© UpexFlow. Todos os direitos reservados.` e `Documento personalizado e destinado exclusivamente a: <e-mail do destinatário>`, com número da página discreto à direita.
- Equivalentes institucionais em inglês e espanhol. O e-mail é extraído do contato autenticado no processo de geração, nunca do texto que a IA produzir.
- E-mails excepcionalmente extensos são reduzidos somente no rodapé quando necessário; a identificação completa continua no cabeçalho. A mensagem do rodapé atribui o documento ao destinatário, mas não equivale a DRM, assinatura digital ou garantia antifraude.
- QA no container Linux: 36 combinações (6 frentes × 3 idiomas × dois comprimentos de e-mail), 82 testes de regressão. PDF sintético renderizado em duas páginas e conferido por extração de texto e imagem: copyright e destinatário presentes, código DX ausente do texto e CTA clicável preservado.
- Publicação sobre a imagem R6 vigente com rollback Swarm e backup das fontes, sem troca do serviço ou alterações no Desk: `easypanel/ai-hub/upexflow-intelligence:hub07-footer-personal-20261213-r7`. Intelligence, Hub e n8n 1/1; healthz e readyz 200.
- PDFs anteriormente emitidos permanecem inalterados. O template R4 vale para novos diagnósticos.

## PDF R5 — relatório completo, IA consultiva, respostas reais e encaminhamento (13/12/2026)

**Causa corrigida.** O sistema capturava o objeto `investigation` com até sete respostas adicionais, mas o antigo `analyze()` descartava silenciosamente todos os objetos aninhados antes de chamar o Gemini. Assim, a IA recebia apenas as respostas superficiais, apesar de o PostgreSQL ter o questionário completo.

**Solução:**
- `diagnostics_options.json` agora incorpora os rótulos originais das perguntas e todas as opções/foco dinâmico das cinco frentes, extraídas dos 15 formulários reais renderizados em PT-BR, EN e ES, sem inventar questões.
- Para a Main, utiliza as traduções já extraídas do HTML real. O gerador enumera todas as perguntas respondidas, incluindo os detalhes de investigação, o caminho selecionado e o canal preferido. Não imprime campos técnicos, honeypot ou dados de consentimento como respostas de negócio. Os contatos permanecem no cabeçalho personalizado.
- A IA recebe apenas pares `{pergunta,resposta}` com as respostas completas e sem nome, e-mail, telefone, ID, UTM ou consentimentos. Redação básica de e-mail/telefone identificados em texto livre. O texto do visitante é tratado como entrada não confiável, e nenhuma instrução dele é seguida.
- O esquema de análise inclui `indicacao` (recomendação específica e justificada) e `plano_inicial` (etapas concretas), além de observações declaradas, hipóteses, oportunidades, perguntas de validação e próximo passo. Prompt consultivo ampliado para análise contextual, sem promessa de solução definitiva e sem IA aplicada indiscriminadamente. O LLM **não** escolhe diagramação, CTA ou estrutura.
- Ordem de leitura: (1) questionário completo, (2) análise, recomendação e plano inicial, (3) convite consultivo para aprofundar o perfil/necessidades antes de desenhar solução, WhatsApp institucional e solicitação de horário pelo **mesmo canal**. Agenda online não foi inventada ou habilitada.
- Template mantém identidade grafite/dourado/creme, personalização, copyright e e-mail do destinatário. O número de páginas é variável conforme conteúdo. Quebras condicionais evitaram folhas esparsas e perguntas órfãs.
- Ensaios: quiz de Sistemas com **15 perguntas e respostas** reconstituídas na ordem original, incluindo prompt condicionado por interesse; PDF fictício validado em **3 páginas**, links clicáveis de conversa e pedido de horário, sem número de protocolo visível. Testes Linux: **97/97**. Ensaio Gemini REAL com dados fictícios, sem persistência: síntese 479 caracteres, indicação 554 caracteres, três passos.
- Produção publicada com preservação da R7 e rollback: `easypanel/ai-hub/upexflow-intelligence:hub07-full-diagnostic-20261213-r8`. Intelligence/Hub/n8n 1/1; healthz, readyz e resumo dos diagnósticos 200; Gemini configurado. Desk, WhatsApp, campanhas e banco existentes preservados.
- PDFs anteriores **não são recalculados** sem nova solicitação. A nova versão é aplicada a análises geradas após a implantação.
