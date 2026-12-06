# R5-D.0 — Ouvir resposta usando síntese nativa do navegador

**Data:** 05/12/2026 BRT  
**Estado:** mudança de código em PR draft, **não publicada** e sem homologação física em desktop/mobile.  
**Origem do requisito:** MAPA 20/21; copiloto universal para texto, ditado, voz contínua e reprodução da resposta.

## Entrega funcional

- Na conversa do balão flutuante (já presente em qualquer módulo), cada resposta do assistente recebe **Ouvir resposta** quando o navegador expõe \`speechSynthesis\` e \`SpeechSynthesisUtterance\`.
- O usuário controla a reprodução. **Não há reprodução automática** nem chamada extra a Deepgram, ElevenLabs, OpenAI Realtime ou outra API de voz.
- Idioma preferencial \`pt-BR\`, buscando voz exata e depois outra variante \`pt\` no navegador; escolha real depende das vozes instaladas.
- O mesmo botão alterna para **Parar leitura** durante reprodução. Uma segunda reprodução cancela a primeira. Limpar o chat, fechar o balão ou sair da página cancela o áudio.
- O texto da resposta é preenchido com \`textContent\`, não interpretado como HTML. A frase já veio do provedor de texto configurado; a leitura não desencadeia pagamento adicional de API.
- Na ausência da interface de voz do navegador, o botão não aparece; texto segue normalmente.
- O recurso é independente dos controles futuros de STT, ditado e voz conversacional contínua.

## Privacidade e limites

- Áudio não é gravado/enviado pelo frontend UpexFlow neste recurso, e a aplicação não chama um provedor de voz via rede.
- **Alguns navegadores ou sistemas podem usar serviços remotos próprios para determinadas vozes**. A garantia é apenas de que o código do Intelligence não chama as APIs de áudio; não afirmar que todo dispositivo sintetiza localmente.
- A disponibilidade de voz, naturalidade, reprodução em segundo plano, interrupções e compatibilidade PT-BR dependem do navegador/SO. Não prometer equivalência à Deepgram Voice Agent.
- Não foi modificado o texto enviado ao LLM, as credenciais, a auditoria, o consentimento da API de texto, a persistência ou o contexto do produto.

## QA mínima antes de merge/deploy

1. \`node --check dashboard/ai-agent.js\`, confirmar caminho do script cache-busted em \`index.html\`.
2. Browser desktop Edge/Chrome: resposta assistente → Ouvir → Parar → Ouvir; verificar texto intacto e \`aria-pressed\`.
3. Trocar de módulo com balão aberto: conversa permanece; não abrir nova chamada. Fechar e limpar conversa devem cancelar a leitura.
4. Navegador sem \`speechSynthesis\`: botão oculto e chat sem erros.
5. Mobile real: permissões/vozes disponíveis, ausência de overflow, foco/acessibilidade e ausência de reprodução automática.
6. Rede do navegador: clicar em Ouvir não pode disparar \`/api/ai-ask\` nem os endpoints Deepgram/ElevenLabs (a própria engine do SO pode usar backend externo).
7. Após qualquer rollout autorizado: conferir \`healthz\`, \`readyz\`, \`ai-status\`, campanhas T02/T03 e Authelia; ter imagem anterior para rollback.

**Gates:** é um incremento client-side da R5-D, separado da R5-C MCP/assinaturas. Não realizar merge ou deploy em produção automaticamente.