# R5-C — AI Gateway / MCP Intelligence: arquitetura, evidências e gates

**Data-base:** 2026-12-05 (BRT)  
**Status:** ADR de investigação e preparação; **não implementa nem publica um endpoint MCP**.  
**Base:** MAPA 21.1, revisão consolidada; preserva R5-A/R5-B e as frentes R4/R5-D+.  
**Decisão:** avançar com MCP externo read-only e investigação de franquias sem associar identidade, assinatura e cobrança como se fossem o mesmo mecanismo.

## 1. Evidências observadas, não presumidas

### VPS / Intelligence — consulta read-only em 05/12/2026

- Swarm `ai-hub_upexflow-intelligence` com **1/1**, contêiner **healthy**, imagem `easypanel/ai-hub/upexflow-intelligence:latest`. ID local de imagem no momento da leitura: `sha256:b3985f25888b16b3dc5c9a7cb23ed0c094e28b114e7f23a3390650a2170defab`, criada 2026-12-05T21:29:59Z.
- `/healthz`, `/readyz` e `/api/ai-status`: **200** no contêiner. `/readyz` implica conexão de leitura ao PostgreSQL conforme implementação atual.
- Cofre montado em `/run/secrets/intelligence-ai`: diretório presente e sete arquivos. `/api/ai-status` retorna `configured: true` para OpenAI, Anthropic, Gemini, DeepSeek, xAI, ElevenLabs e Deepgram. **Não** comprova geração, saldo, entitlements de áudio ou estabilidade de chamadas. Nenhum valor de segredo foi consultado.
- Os Git blob hashes de `dashboard/server.py`, `dashboard/ai_providers.py`, `dashboard/index.html`, `dashboard/app.js` e `dashboard/product_context.py` na imagem em execução correspondem à branch `develop` na data da inspeção. O arquivo `/app/VERSION` não está no contêiner; **não** afirmar hash integral do commit de build sem evidência complementar.
- HTTPS de `https://intelligence.upexflow.com/` validado e acesso não autenticado encaminhado por HTTP 302 ao Authelia. **Não** criar bypass do painel web.
- Meta T03 via `/api/meta-live`: resposta `available=true`, `source_mode=meta_api`, timestamp 2026-12-05 19:17:06 BRT; 5.057 impressões, 1 clique no link, R$ 6,84; Sofia 4.893 impressões / alcance 4.573 / 1 clique / R$ 6,65; Skyo 164 impressões / alcance 161 / zero clique / R$ 0,19. Não somar alcances de anúncios como alcance único. Snapshot, não status permanente, e nenhuma mudança Meta autorizada por estes números.

### LIFE / OAuth — consulta read-only em 05/12/2026

- Serviço LIFE MCP visto operante em 1/1 na listagem inicial, imagem histórica `life-mcp:m56-oauth-search`; confirmação de serviço e versão deve ser repetida no gate de implantação.
- `https://authai.upexflow.com/.well-known/openid-configuration` e `/.well-known/oauth-authorization-server`: HTTP 200, TLS válido.
- `https://lifemcp.upexflow.com/mcp` e `/.well-known/oauth-protected-resource/mcp`, consultados anonimamente via GET: **302 para o login Authelia**, não descoberta OAuth MCP demonstrada. Resposta GET não substitui ensaio do handshake MCP/Streamable HTTP nem do fluxo OAuth/PKCE.
- O checkpoint LIFE M2.6 encontrado no Git descrevia preview de resource server e dados não disponíveis; é histórico. Não modificar OIDC, proxy, grants ou role de DB com base apenas nele.
- `START-ATUAL.md` e `RECOVERY-ATUAL.md` do MAPA foram lidos na pasta canônica; R19 FULL continua indicado como vigente, com snapshot 03/12. A atualização 21.1 e as evidências de 05/12 têm precedência sobre estados de deploy descritos nesses índices anteriores. **Não** criar FULL apenas por mudança de chat.

## 2. Quatro modalidades rigorosamente distintas

| Caminho | Cliente e inferência | Dados | Custos e status |
|---|---|---|---|
| A | ChatGPT Business (interface nativa; plano) | Ferramentas MCP Intelligence | Cliente oficialmente suporta custom MCP; ainda **não conectado**. Sem chamada paga de LLM pela aplicação se tool só lê dados; limites do plano e infra permanecem. |
| B | Claude (interface nativa; plano) | Ferramentas MCP Intelligence | Custom remote MCP oficialmente suportado; ainda **não conectado**. |
| C | Balão Intelligence (APIs) | Contexto interno + LIFE quando autorizado | Backend R5-A; credenciais R5-B presentes. Cobrança API/áudio conforme provedor; testes reais e limites financeiros pendentes. |
| D | Balão Intelligence (uso da franquia ChatGPT/Claude) | Contexto interno + LIFE quando autorizado | **Não homologado**. `Sign in with ChatGPT` tem fluxo de franquia apenas para aplicações elegíveis/participantes, separado da identidade; Claude não tem equivalente genérico comprovado, mas alguns planos oferecem créditos mensais de API. |

Nunca chamar o mecanismo de login de `MCP` ou apresentar um botão de assinatura como operacional por mera presença de uma API key.

### ChatGPT: elegibilidade e limites

- OpenAI documenta suporte a usar o plano em *aplicativos comerciais participantes* para Go/Plus/Pro/Business, com consentimento e controles administrativos; isto **não** concede acesso automático a um aplicativo privado proprietário. O quickstart declara trial comercial selecionado, open source e clientes privados selecionados.
- Pedir/confirmar elegibilidade específica do Intelligence privado hospedado em VPS, aplicação, workspace Business, cliente OAuth e `Responses` com permissão de plano. Autenticação de identidade não é permissão para inferência. Não copiar sessão ChatGPT nem usar automação de navegador como substituto.
- O fluxo de prévia da franquia limita `Responses`: `store:false`, `stream:true`, sem ferramentas hosted MCP, sem áudio/vídeo e com várias restrições de request. Mesmo se autorizado para texto/imagem, não cobre o roadmap de voz contínua.
- `Secure MCP Tunnel` é alternativa oficial para conectar ChatGPT a MCP privado via saída HTTPS; envolve configuração e cliente gerenciado. **Não** dá acesso ao Claude e **não** habilita consumo de plano dentro do balão por si. Não instalar cliente permanente oculto fora do EasyPanel.

### Claude: assinatura, créditos e rede

- Conector remoto Claude exige um endpoint HTTPS acessível **da nuvem Anthropic pela porta 443**; túnel privado exclusivo da OpenAI não resolve este requisito.
- Planos Claude **Max/Ultra/Team**, conforme documentação Anthropic consultada em 05/12/2026, anunciam créditos mensais de Claude API (Max US$ 100, Ultra US$ 200, Team US$ 20 por seat Standard / US$ 100 Premium, pool até US$ 500). Créditos exigem plano elegível, 7 dias, claim e vínculo da **organização Console correta**. Não presumir assinatura/claim/vínculo vigente.
- Créditos API ≠ franquia de conversas. Podem alimentar `Anthropic API` no balão caso a key já cadastrada pertença à Console vinculada. Excedente pode consumir créditos comprados/reload: controlar orçamento; não habilitar contratação ou recarga automática.

## 3. Decisão de desenho para R5-C

**Uma única fonte lógica de contexto comercial**, não três bancos paralelos:

```text
ChatGPT (A) ---- MCP/OAuth ----+
                              |                         +-- Meta read-only
Claude (B) ----- MCP/OAuth ----+-- Intelligence Gateway --+-- Analytics/Hotmart agregados
                              |                         +-- Campaign Lab, criativos e diário
Balão (C/D) --- API interna ---+                         +-- LIFE MCP (memória autorizada)
```

- **Primeira opção a estudar:** publicar ferramentas Intelligence pelo LIFE MCP, aproveitando transporte/autorização já existentes *se comprovadamente completos e apropriados*; nunca transferir automaticamente escopos LIFE aos dados de marketing.
- **Alternativa:** servidor MCP separado, **gerenciado no EasyPanel** ou adaptador explicitamente incorporado ao Intelligence, com resource server OAuth próprio e uma camada de leitura que chama somente contratos existentes. Comparar custo de implementação, isolamento, manutenção e rollback antes da escolha.
- Necessidade potencial de rota pública para Claude não justifica tornar pública a interface web do Intelligence nem reutilizar cookie de sessão humana. O caminho machine-to-machine precisa de validação OAuth real, scopes, audiência, revogação, rate limit e negação por padrão.
- Aproveitar `/api/product-context` para dados autorizados e campos estruturados; essa API hoje aceita somente `mapa`, campanhas cadastradas e períodos 1/3/7/14, exige `since` timezone-aware. Não presumir produtos/campanhas dinâmicos. Resposta atual contém metadados de contexto/histórico; fazer projeção e redaction de campos **antes** da exposição MCP.
- Endpoint privado existente não é prova de segurança de um novo endpoint público: validar token **no resource server** e não confiar apenas em cabeçalhos de proxy ou `Origin`. A aplicação atual usa Authelia/Host/Origin; isso não substitui OAuth para MCP.

## 4. Ferramentas propostas (somente leitura)

| Família | Ferramentas sugeridas | Fonte e limites |
|---|---|---|
| Descoberta | `list_products`, `list_campaigns` | Só chaves permitidas do produto/campanha, sem PII |
| Contexto | `get_product_context`, `get_experiment_history` | `/api/product-context`, diário; revisão de redaction e janelas |
| Mídia | `get_campaign_metrics`, `compare_campaigns`, `get_campaign_configuration`, `get_segment_performance` | Meta + Campaign Lab, fontes/recortes/atualidade e limites de consulta |
| Conversão | `get_landing_metrics`, `get_checkout_metrics` | Analytics first-party; agregado, deduplicação e atribuição explicitadas |
| Criativos | `get_creative_summary` | Resumo estruturado, sem URLs de prévias privadas nem HTML arbitrário |

Contrato mínimo para toda ferramenta: `product_key`, `campaign_key` quando aplicável, `since` ISO8601 com offset, `days` de conjunto permitido, `source`, `as_of`, `freshness`, `state`, `warnings`; erro explicitamente diferenciado para *sem dado*, *zero real*, *indisponível*, *escopo inválido* e *acesso negado*. Validar autorização do ator **antes** de acessar fontes. Não introduzir write tool, `ads_management`, publicação ou edição de diário nesta versão.

## 5. Segurança e critérios de aceite antes de ativar

1. **AuthN:** descoberta OAuth apropriada, Authorization Code + PKCE S256, issuer/JWKS, audiência/resource exata, expiração, refresh quando suportado, autorização individual. Distinguir sessão humana Authelia da identidade do MCP client.
2. **AuthZ:** produto, campanha, período e permissões por ator/cliente; testes negativos de escopo cruzado (MAPA ↔ UpexNote), token ausente/inválido/revogado, audience e issuer errados; negação falha-fechada. Não assumir grants LIFE equivalentes a marketing.
3. **Transporte:** Streamable HTTP seguro; HTTPS 443 para Claude; testar discovery, initialize, tools/list e tools/call em ChatGPT e Claude com autorização real; sem portas admin públicas. ChatGPT pode usar tunnel privado apenas no seu próprio canal.
4. **Privacidade:** nenhum token, key, e-mail, comprador, identificador de audiência, URL de preview privada ou dados pessoais em payload, logs, console, Git e Recoveries.
5. **Operacional:** limites de payload/tempo/paginação, rate limiting, alarmes, controle de concorrência, idempotência de consultas, rollback preparado, sem segunda fonte de verdade.
6. **Custo:** tools read-only não invocam LLM externo; sem fallback pago silencioso; registros de uso identificam modalidade assinatura/MCP vs API vs áudio e estimativa em cada provedor.
7. **Produto:** ao mudar filtro, contexto analítico selecionável (gráfico/página/total), referência temporal preservada, separação por produto, nenhuma interpretação de clique como compra. Não promover fixtures fictícias a resultado comercial.
8. **Deploy:** PR/CI/QA com fixtures + testes ponta a ponta autenticados; preservar imagem e cofres; somente depois rollout no serviço existente. Teste de `/healthz`, `/readyz`, Meta, PostgreSQL e Authelia antes/depois.

## 6. Sequência incremental e dependências

- **R5-C.0 (esta ADR):** verificar código/produção/fontes, definir fronteiras OAuth e modalidades de cobrança, registrar bloqueios; **somente documentação na feature branch**.
- **R5-C.1:** implementar adaptador de ferramentas sem exposição pública, projeção de payloads, testes unitários e snapshots fake; validar limites e redaction.
- **R5-C.2:** escolher broker LIFE vs endpoint próprio após prova de OAuth resource server, preparar rota/proxy/tunnel **em ambiente isolado**; nenhuma alteração de Authelia e nenhuma exposição de dados sem avaliação de segurança específica.
- **R5-C.3:** conectar ChatGPT e Claude, testar positivo/negativo, contexto real read-only e auditoria. Publicar plugin na workspace Business somente após teste e autorização apropriada.
- **Trilha paralela D:** confirmar elegibilidade `Sign in with ChatGPT` privado e créditos Claude Console sem alterar billing; se não elegível, indicar "não disponível" no seletor e manter A/B/C.
- **R5-D+ e R4:** manter copiloto universal, ditado, TTS, conversa contínua e visão no roadmap; manter Checkout Intelligence/Hotmart Send em paralelo. Os fluxos de voz não são desbloqueados pelo MCP nem pela franquia SIWC.

## 7. Fontes oficiais revalidadas em 05/12/2026

- OpenAI: https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt
- OpenAI Secure MCP Tunnel: https://developers.openai.com/api/docs/guides/secure-mcp-tunnels
- OpenAI `Sign in with ChatGPT` quickstart: https://developers.openai.com/siwc/quickstart
- OpenAI uso de assinatura em apps: https://help.openai.com/en/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites
- OpenAI SIWC preview: https://developers.openai.com/siwc/token-sharing-open-source/preview-limitations
- Anthropic custom remote MCP: https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp
- Anthropic créditos mensais API: https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-ultra-and-team-plans

**Governança:** não atualizar `main`, deploy, DNS, Authelia, Meta, billing ou chaves com base nesta ADR. Decisões futuras devem ser validadas por estado vivo, QA e aceite específico quando implicarem exposição/alteração sensível.

## 8. Atualização de investigação: franquias e créditos oficiais (05/12/2026)

**Contexto:** a demanda do proprietário para R5-C é **conversar no próprio balão Intelligence usando, se houver suporte autorizado, o plano ChatGPT Business, Claude, Gemini/Google AI Pro ou Antigravity**. Um conector MCP nativo no ChatGPT/Claude é útil, porém NÃO satisfaz esse requisito de interface. O LIFE MCP permanece o motor corporativo de memória autorizado; o DB/telemetria do Intelligence permanece próprio.

### Dois mecanismos OpenAI comprovadamente distintos

1. **Sign in with ChatGPT e uso do plano em apps participantes:** documentação oficial atualizada em dezembro de 2026 reconhece Go, Plus, Pro e Business em apps comerciais participantes, sujeitos a consentimento, políticas do workspace e franquia do app. O fluxo separa identidade OIDC de permissão específica para consumo do plano. Para cliente privado hospedado em VPS e potencialmente comercial, a documentação de desenvolvimento solicita contato/participação/elegibilidade; não se pode reaproveitar automaticamente o fluxo público de app local open-source. **Ainda não existe client ID nem autorização SIWC verificada para UpexFlow Intelligence**. Leitura oficial:
   - https://help.openai.com/pt-br/articles/20001542-using-your-chatgpt-plan-in-other-apps-and-sites
   - https://developers.openai.com/siwc/quickstart
   - https://developers.openai.com/siwc/token-sharing-open-source
   - https://developers.openai.com/cookbook/articles/sign-in-with-chatgpt

2. **Créditos mensais de API vinculados a assinatura:** recurso separado do SIWC, compatível com uso da API normal do projeto e, em planos elegíveis, com texto, ferramentas, vídeo/imagem e Realtime/voz. Documentação oficial aponta, em 05/12/2026, **Business Standard: US$20 por assento pago; Business Premium: US$100 por assento pago**, com teto US$500/mês por workspace Business, e Pro variando por faixa. Requisitos incluem assinatura paga ativa há pelo menos 7 dias, titular com propriedade da assinatura/workspace e organização API, e identidade de e-mail correspondente. Créditos expiram ao final do ciclo; não são franquia ilimitada e, após saldo, consumo pode continuar por créditos comprados se presentes. **Não foi verificado se UpexFlow já recebeu/reivindicou o benefício, nem o tipo de assento contratado.** Não iniciar faturamento ou habilitar recarga automática sem aprovação:
   - https://developers.openai.com/api/docs/guides/chatgpt-api-credits

**Próxima verificação prática:** inspecionar somente leituras autorizadas do Billing da organização OpenAI e do Business workspace, confirmar modalidade/eligibilidade e se há botão de reivindicação. Não fazer claim, alterar limite ou ativar pagamento sem instrução específica. Para SIWC, documentar interesse, elegibilidade de app privado hospedado, consentimento e autorização antes de implementar botão "Entrar com ChatGPT".

### Matriz de estado do gateway

| Modalidade | Benefício potencial | Situação de implementação |
|---|---|---|
| ChatGPT Business nativo → MCP Intelligence/LIFE | Usa a interface e plano nativo | MCP remota ainda não conectada; OAuth não comprovado |
| Claude nativo → MCP Intelligence/LIFE | Usa a interface e plano Claude | MCP remota ainda não conectada |
| Intelligence → API OpenAI com créditos de assinatura | Pode abater custo faturável de texto/voz/imagem se benefício ativo e projeto vinculado | API key cadastrada; créditos e geração não homologados |
| Intelligence → ChatGPT Business SIWC | Pode usar franquia do plano em solicitações elegíveis e participação aprovada | Elegibilidade de app privado, client ID e consentimento **pendentes** |
| Intelligence → Anthropic/API ou Gemini/API | Cobrança e quotas específicas | APIs cadastradas; consumo real não homologado |
| Intelligence → assinaturas Claude/Gemini/Antigravity como backend | Depende de acordo/integração oficial, não de MCP | **Não comprovado / não autorizado por simples login** |

**Regra de interface:** não exibir seleção de assinatura como operacional antes de autenticação, elegibilidade, consentimento e teste real positivo. O gateway deve mostrar o custo/benefício da modalidade e status de conexão, sem fallback silencioso para API faturada. O perfil Econômico deve preferir leitura dos dados internos e a síntese nativa do navegador quando disponível, antes de contratar TTS externo, sempre sob escolha da pessoa.

### Fronteiras de segurança e privacidade

- Nenhum cookie ou token de sessão do site ChatGPT/Claude/Gemini será reutilizado fora dos fluxos autorizados.
- O uso da assinatura não implica acesso às conversas ou memórias pessoais do ChatGPT.
- O Intelligence não receberá uma chave API do ChatGPT por usar Sign in with ChatGPT; as permissões de Responses são separadas do login.
- A integração do LIFE MCP precisa respeitar identidade, workspace, escopos, auditabilidade e versionamento; nenhuma escrita automática em Recovery ou Central LIFE por simples resposta da IA.
- Esta atualização é **somente documentação** na PR draft #8: não inclui habilitação de billing, MCP, login ou inferência.
