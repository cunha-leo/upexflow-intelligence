# Trade em Números — Hero mobile e preferências no rodapé | PRODUÇÃO 09/12/2026

## Solicitação e correção
- Landing: https://trade.pressopen.digital/.
- Usuário identificou o aviso flutuante de privacidade ocultando a primeira dobra e o CTA, com mockup real do Excel situado muito abaixo.
- Implementada composição mobile-first no hero: marca Trade preservada; chamada natalina; preço promocional R$ 19,90; **comparação R$ 49,90 → R$ 19,90 conforme briefing comercial do proprietário**, ainda sem documentação independente do preço de referência anterior; três entregáveis explícitos: Diário Excel, DEMO preenchida e Manual PDF; imagem real da planilha antecipada para a primeira tela; texto descritivo depois da imagem.
- Não se criou cronômetro artificial nem prazo final falso. Ordem de desconto comercial e material promocional devem ser revisadas pelo responsável pela oferta, especialmente a base do preço R$ 49,90.
- Preferências de privacidade movidas para dentro do footer, ocultas por padrão, com alternância acessível; deixa de existir pop-up sobre o hero. Mantidas opções: Só necessário, Só medição do site, Permitir ambas.
- Sem alteração do JavaScript de analytics, checkout, Meta Pixel, Hotmart, produtos, oferta, campanha, preço atual da Hotmart ou order bump. Opção Só necessário desativa medição e revoga consentimento para Pixel; metria própria segue a política já vigente de funcionamento padrão com opt-out.

## Implantação
- Worktree isolado: `C:\Dev\upexflow-trade-footer-20261209`, branch `fix/trade-consent-footer-20261209`. NÃO ALTERADA a worktree paralela `C:\Dev\upexflow-analytics-central` (branch feature/trade-natal-2026 com alterações locais em andamento).
- Verificou-se hash do HTML público original contra HEAD da branch base `ff8acb2`: `ca9d639025ec687fbc03c94e4b3e90f90168f07a0eb8bc25ec075b5e5a4abf42`.
- Serviço já existente no EasyPanel: `projects_upexflow_external-trade-landing`; imagem anterior `easypanel/projects_upexflow/external-trade-landing:tracking-v4-arrivals-20261209`.
- Imagem nova derivada da anterior **trocando apenas `/usr/share/nginx/html/index.html`**: `easypanel/projects_upexflow/external-trade-landing:trade-mobile-hero-footer-20261209-r1`. Foram preservados volume, secrets, Env, task replicas, rede, endpoints e regras do serviço. Swarm update start-first com rollback em caso de falha.
- Hash do HTML novo e publicado: `fd1aaa95771a2bdff8c7c2cc6b1d959af927afe9fd9d8bdff800270268e6650f` e 453371 bytes; `/healthz` HTTP 200.
- Backup anterior do Docker service: `/root/deploy/backups/trade-before-hero-20261209.json`. Rollback possível pelo update da imagem antiga, sem reset/redeploy completo.

## QA de produção — navegadores reais, sem métricas contaminadas
- Chromium rodando Chrome desktop 1440px, simulações mobile 390px e 360px.
- Mockup confirmado na primeira tela mobile: começa em y=388 (390px) ou y=441 (360px) e termina em 594/633, em viewport de 780 px. Card de promoção imediatamente antes dele.
- Nenhum overflow horizontal, pop-up sobreposto ou erro JS nos três tamanhos.
- Preferências no footer, fechadas por padrão; opção Só necessário impede emissões futuras e continua após recarga.
- Permitida medição do site: eventos de rolagem até 100% capturados; clique no botão final emite checkout_click, tentativa de navegação para `https://pay.hotmart.com/X92760168T`. **Teste interceptou os eventos e o checkout, sem gravar analytics e sem gerar pedidos reais.**
- Pixel não carregou sem consentimento. Tracker JS e todos os endpoints do serviço mantidos.
- Nenhum anúncio, orçamento ou pixel Meta alterado.

## Limites de interpretação
- O relatório original Intelligence tinha 25 cliques no link na Meta, 17 requisições HTTP atribuídas e 1 visita com medição de comportamento, com 2% de rolagem e nenhum checkout nessa visita. Isso NÃO prova que ninguém clicou no checkout; apenas 1 sessão estava mensurável.
- Eventos anteriores não são retroativos. Validar métricas com novas visitas reais após a publicação.
- Se a comparação de referência R$ 49,90 não puder ser comprovada, remover essa afirmação, preservando o valor promocional real de R$ 19,90.

## Ajuste adicional homologado e publicado — compactação do hero mobile (09/12/2026)
- Pedido: reduzir suavemente espaços do primeiro bloco para antecipar o mockup sem perder leitura, urgência de Natal, preço e CTA.
- CSS exclusivamente mobile, `trade-mobile-first-fold-compact-v2`: espaçamento vertical de navegação e título, padding inicial do hero, margens de card promocional e seus elementos; mantém imagens, mensagem, links, scripts e desktop anteriores.
- Prévia Chrome 360 px: mockup passou de **y=441** para **y=388** (-53 px); 390 px: **y=388** para **y=349** (-39 px). Na primeira tela permanece íntegro e chama para continuação da página.
- Produção alterada no serviço existente `projects_upexflow_external-trade-landing` (EasyPanel/Swarm), atualizando **apenas HTML** via imagem derivada da anterior: `easypanel/projects_upexflow/external-trade-landing:trade-mobile-hero-compact-20261209-r2`; versão de rollback: `easypanel/projects_upexflow/external-trade-landing:trade-mobile-hero-footer-20261209-r1`.
- SHA256 verificado do HTML na imagem e na URL pública: `7686e5374f6ed350100ee102c80f614d9b18e0a8952aeb64d736b56849297996`. HTTP 200 e /healthz saudável, config/Env/Secrets/Volumes/Replicas preservados, rollout start-first com rollback.
- Testes **após publicação** em https://trade.pressopen.digital/ com Chrome 360/390/1440: mockup y=388/349, sem overflow nem popup; `checkout_click` emitido e navegação Hotmart identificada, `scroll_100` observado, Pixel não iniciado sem autorização, opt-out persistido após recarga, sem erros JS. Interceptação de eventos e checkout em QA: nenhum evento de teste persistido, nenhuma compra iniciada.
- A captura antiga apresentada pelo proprietário ainda mostrava o HTML anterior. Nova versão pública confirmada por SHA em requisição HTTP; para visualização sem cache usar `https://trade.pressopen.digital/?v=compact-r2`.
- Atenção comercial preservada: preço de referência R$ 49,90 foi fornecido pelo proprietário e ainda requer comprovação da prática anterior; o lançamento atual da Hotmart permanece R$ 19,90.
