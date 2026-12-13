# HUB07 | Integração nativa DeskcommCRM — execução sem navegador

Data: 13/12/2026. Desk em produção: **1.147.0**, imagem oficial `ghcr.io/melgarafael/deskcommcrm:1.147.0`.

## Governança inegociável
- Zero alterações no código-fonte, na imagem Docker, em SQL ou em tabelas do Desk.
- Usar exclusivamente API REST e MCP oficiais, com conta e escopos autorizados.
- Sem navegador ou controle do mouse; Desktop Remote é apenas o terminal SSH da VPS.
- Preservar WhatsApp institucional final 2671 e automações de atendimento.
- O Intelligence retém resposta/diagnóstico e trata a outbox `desk` de forma autônoma; falha do Desk jamais bloqueia e-mail do PDF.

## Inspeção somente de leitura na instalação 1.147.0
- `api_tokens`: **0** tokens nativos; `webhook_sources`: **0** fontes.
- `crm_pipelines`: **1** funil, **Pedidos**, com 8 etapas. Não reutilizá-lo para diagnósticos.
- `POST /api/v1/pipelines` tem autenticação nativa `config:write` com papel administrador no token.
- `crm_create_webhook_source` do MCP requer `mcp:write` e papel manager ou superior. Recebe nome, pipeline/stage UUID e `secret`, que o Desk cifra antes de armazenar. Uma fonte recém-criada nasce ativa.
- `POST /api/v1/webhooks/in/[token]` é a entrada nativa pública, com assinatura `X-Deskcomm-Signature = HMAC-SHA256(raw JSON, secret)`. Campo `external_id` de cada diagnóstico garante deduplicação. Resposta esperada `{ data: { lead_id } }`.
- Origem dos anúncios `utm_*` e `fbclid` é reconhecida nativamente. Campos simples adicionais são preservados como atributos do lead.
- Nenhuma senha, token ou segredo foi obtido, copiado ou presumido da instalação.

## O que já foi instalado fora do Desk
- Arquivo `dashboard/diagnostics_desk.py`, executor nativo de saída do Intelligence. Só é ativado quando as duas credenciais da fonte estiverem montadas:
  - `DIAGNOSTICS_DESK_WEBHOOK_URL_FILE`: caminho privado do arquivo contendo a URL do webhook `https://desk.upexflow.com/api/v1/webhooks/in/<token>`.
  - `DIAGNOSTICS_DESK_HMAC_SECRET_FILE`: caminho privado do segredo forte para assinatura HMAC.
- O worker usa o PostgreSQL existente: lê `upex_diagnostics.outbox` com destino `desk`; envia respostas resumidas e diagnóstico; registra `lead_id` do Desk no aceite; aplica até cinco tentativas e conserva os registros durante falhas.
- Bloqueio positivo: sem URL/segredo válido, não tenta contato com Desk, não altera filas, não gera lead fictício.
- Testes Linux na VPS: **84/84 aprovados**, serviço Intelligence 1/1, health HTTP 200 e módulo `desk unconfigured`.

## Gate estrito de autenticação nativa
O endpoint para criar fontes de captação **não** aceita operação administrativa anônima. Não existe token de API na organização. Não podemos criar a fonte, o funil ou os IDs no Desk sem autenticação nativa legítima.

O administrador precisa conceder **uma única credencial API temporária** do próprio Desk, com escopos `config:read`, `config:write`, `mcp:read`, `mcp:write` (papel admin) para criação de funil e fonte. Não enviar a credencial no chat; armazená-la temporariamente em arquivo local privado na VPS por canal seguro, e revogá-la no Desk após o cadastro das fontes. Também é possível o uso de sessão admin autorizada via API oficial, se disponível, sem uso do navegador pelo assistente.

## Próximos passos após autorização
1. GET nativo lista funis, sem alterar `Pedidos`.
2. POST nativo cria um funil **Diagnósticos UpexFlow**, a partir das etapas padrão oficiais, caso ainda não exista.
3. MCP nativo identifica primeira etapa ativa e cria uma fonte assinada **UpexFlow · Diagnósticos do site**, com segredo.
4. Salvar URL e segredo somente em Docker Secrets e montar no serviço Intelligence. Nunca registrá-los em Git ou no chat.
5. Validar com um único lead fictício, checar via resposta nativa / MCP leitura e a outbox; testar reenvio idempotente, erro e recuperação.
6. Remover lead fictício pela API oficial, caso a API ofereça essa ação; não limpar tabelas Desk diretamente.
7. Revogar o token administrativo temporário, deixando apenas o segredo de webhook para os envios.

**Histórico da fase anterior:** adaptador preparado, aguardava autorização do administrador. O bloqueio foi solucionado pela interface oficial do Desk em 13/12/2026.

## Homologação final — 13/12/2026 (HUB07)

- Desk 1.147.0 **intacto**: nenhuma modificação no código, Docker oficial ou banco interno. Configurações criadas somente pela interface oficial do Edge; inspeções SQL foram estritamente leitura.
- Funil nativo `Diagnósticos UpexFlow` criado com as etapas originais Novo, Em andamento, Ganho e Perdido; `Pedidos` segue padrão e não foi alterado.
- Fonte nativa `UpexFlow - Diagnósticos do site` criada no funil Diagnósticos, etapa Novo; HMAC-SHA256 ativo, autorização de IA do Desk desativada. Não mexer em WhatsApp 2671.
- Segredos de runtime no Docker Swarm: `upex_hub07_desk_hmac` e `upex_hub07_desk_url`. As variáveis `DIAGNOSTICS_DESK_HMAC_SECRET_FILE` e `DIAGNOSTICS_DESK_WEBHOOK_URL_FILE` estão configuradas no serviço existente `ai-hub_upexflow-intelligence`. Evitar copiar segredos em git/documentos/logs.
- Preservada a imagem de produção então vigente `easypanel/ai-hub/upexflow-intelligence:hub07-pressopen-portfolio-20261213-r4`, que já continha o adaptador; nenhuma imagem antiga foi aplicada por cima. Swarm 1/1, `healthz` e `readyz` HTTP 200.
- Teste sintético: registrou submissão apenas na base do Intelligence, disparou uma única vez pela outbox para a API de webhooks Desk, confirmou `desk|accepted|1` com `lead_id`, verificou exatamente um card no funil. Reenvio da **mesma** submissão retornou o mesmo `lead_id` e continuou com exatamente um card (idempotência).
- Limpeza por meios permitidos: lead sintético excluído por `POST /api/v1/leads/bulk` com token temporário; contato sintético excluído pela interface oficial; submissão sintética removida apenas do schema próprio do Intelligence. Reconciliação: zero leads e contatos sintéticos remanescentes.
- Token administrativo de 24h usado exclusivamente para a homologação, **revogado na interface oficial** e arquivo local da VPS apagado. A assinatura específica do webhook permanece no Docker Secrets, necessária para o funcionamento contínuo.
- Verificações finais: fonte ativa+assinada+auto-IA desligada, token temporário não ativo, `upexflow-hub` 1/1, Intelligence 1/1/200.
- Limite de escopo: o Desk recebe dados e resumo do diagnóstico e atribuição de origem; PDF integral permanece sob custódia do Intelligence, com entrega por e-mail já homologada em teste anterior. Tags automáticas, agendamentos/degustações e envio real de cada um dos seis quizzes com usuário final não foram declarados homologados nesta etapa.

**Situação final: conectividade nativa Hub/Intelligence → Desk em produção e validada, sem alterações no código-fonte do Desk.**
