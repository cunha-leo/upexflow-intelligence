# HANDOFF URGENTE — UPEXFLOW INTELLIGENCE 12

**Data operacional:** madrugada de 14/12/2026 (BRT). **Escopo:** Travessas T03, MAPA T06 BR/LATAM, analytics próprio, Meta Ads, Hotmart, multicarrinho e dashboard. **Estado:** revisão técnica executada; campanhas mantidas sem alteração manual de orçamento/entrega.

## PRIMEIRO PASSO DO PRÓXIMO AGENTE

**É OBRIGATÓRIO ler antes de qualquer trabalho:**

1. [LEIA-PRIMEIRO-ANALYTICS-E-CAMPANHAS.md](LEIA-PRIMEIRO-ANALYTICS-E-CAMPANHAS.md) (raiz) — regra operacional e critérios de aceite para qualquer campanha/produto novo.
2. [AGENTS.md](AGENTS.md) (raiz) — instrução para agente/orquestrador.
3. [docs/ANALYTICS-INDEPENDENCIA-FONTES-20261213.md](docs/ANALYTICS-INDEPENDENCIA-FONTES-20261213.md) — contrato de independência API↔Pixel e incidente PressOpen.

**Não recomeçar do zero, não modificar campanha Meta sem ordem, não criar infraestrutura paralela ao EasyPanel.**

## 1. Motivo da intervenção

- T03 Travessas recebeu cliques/LPVs da Meta, mas o Intelligence próprio apresentava zero visitas, rolagem e CTA.
- O código Travessas só iniciava a API própria após consentimento do Pixel; falha corrigida na r9, aprimorada na r10 (src/sck/xcod) e r11 (browser antigo).
- Em auditoria MAPA T06, ambas landings mostraram a mesma falha de compatibilidade: `if (!crypto.randomUUID) return` interrompia toda a coleta em browsers mais antigos.
- Um teste real MAPA encontrou **HTTP 503** apesar de eventos serem gerados pelo JavaScript. O serviço `projects_upexflow_upexflow-land` não tinha `MAPA_ANALYTICS_UPSTREAM`, `MAPA_ANALYTICS_INGEST_KEY_FILE` nem o segredo de ingestão montado. Foi restaurado com segredo existente do Swarm. Isso era causa real de ausência de gravação.
- O dashboard já expunha totais Meta, mas não as linhas de cada anúncio. T03 ganhou breakdown no Intelligence r11 e T06 ganhou F/G/H no r12.

## 2. Regra essencial: duas trilhas independentes, não Pixel AND API

**Meta Pixel opcional**: aciona somente após autorização específica aplicável, com valores e moeda corretos. **API própria**: instrumenta visitas, scroll, seções, permanência, CTA; sua inicialização não depende da autorização, presença, carregamento ou funcionamento do Pixel. Deve respeitar base legal, transparência, minimização, recusa expressa e GPC. Nunca contornar uma recusa.

Arquitetura lógica: visitante → landing → (A) API própria sem cookies publicitários → proxy autenticado → coletor → PostgreSQL → Intelligence; e, separadamente, (B) Pixel Meta, somente se autorizado. O Pixel NÃO está no caminho crítico da API própria. Falta de consentimento no popup do Pixel não pode desligar o primeiro caminho por erro de programação.

**Critério mínimo real:** abrir com UTMs e Pixel não autorizado; observar `page_view`, `scroll_25`, `section_view`, `checkout_click`; validar POST HTTP 204 no domínio público e persistência no mercado correto. Nunca aceitar apenas testes interceptados com HTTP falso.

## 3. Releases verificadas em produção

| Serviço EasyPanel | Imagem/estado |
|---|---|
| Intelligence `ai-hub_upexflow-intelligence` | `easypanel/ai-hub/upexflow-intelligence:hub08-mapa-t06-ad-breakdown-20261213-r12`, 1/1 e healthz 200 |
| Landing MAPA BR e ES `projects_upexflow_upexflow-land` | `easypanel/projects_upexflow/upexflow-land:mapa-t06-firstparty-20261213-r1`, 1/1 |
| Coletor compartilhado `projects_upexflow_mapa-analytics` | `easypanel/projects_upexflow/mapa-analytics:pressopen-origin-20261213-r6`, 1/1 |
| Landing Travessas `projects_upexflow_pressopen-site` | `easypanel/projects_upexflow/pressopen-site:pressopen-firstparty-compat-20261213-r11`, 1/1 |
| PostgreSQL `projects_upexflow_products-db` | serviço 1/1; bases distintas `mapa_analytics` e `pressopen_analytics` |

**Condição do release:** versões e mounts efetivos devem ser rechecados antes de qualquer nova mudança. MAPA ES usa arquivos bind-mounted individualmente no EasyPanel, por exemplo `/etc/easypanel/projects/projects_upexflow/upexflow-land/files/5.txt` para analytics ES; mapas BR scripts no contêiner. A imagem isolada não representa todo o HTML/JS ES.

## 4. Correções aplicadas nas T06

- **Compatibilidade:** `crypto.randomUUID()` preferencial e fallback em `crypto.getRandomValues()` gerando UUID v4 efêmero; sem Math.random, cookies de publicidade ou fingerprinting; GPC bloqueia eventos da API própria.
- **Pixel facultativo:** script separado; valores de `ViewContent` e `InitiateCheckout` ajustados de R$37 para **R$27** no Brasil e US$7.90 para **US$4.90** na LATAM. Checkout, productId e ofertas não foram alterados.
- **Proxy restaurado:** `MAPA_ANALYTICS_UPSTREAM=http://projects_upexflow_mapa-analytics:3000`; `MAPA_ANALYTICS_INGEST_KEY_FILE=/run/secrets/analytics-ingest-key`; segredo existente `mapa_analytics_ingest_key` montado em `projects_upexflow_upexflow-land`. Não salvar o valor da chave no repositório.
- **Prova do erro 503→204:** antes da correção, o navegador emitia eventos, mas o servidor respondia 503. Após restauração, 12 requisições HTTP 204 para BR e 12 para LATAM; o PostgreSQL `mapa_analytics` confirmou 13 eventos por mercado, total 26, com page_view, scroll, seções, checkout e saída. Os 26 eventos artificiais foram removidos; contagem QA retornou 0.
- **Testes sem Pixel:** verificadas as seis URLs de anúncio e todos os CTAs; nenhum consentimento do Pixel dado; ambos mercados produziram page_view, scroll_25/50, section_view e checkout_click com Pixel não inicializado. BR quatro links de checkout, ES dois. Todos preservaram oferta, `utm_campaign`, `utm_content` e `xcod` por anúncio.
- **GPC:** simulação com `navigator.globalPrivacyControl=true` resultou em zero envios e Pixel não inicializado.

## 5. T06: catálogo, oferta e identificação

| Mercado | Campanha Meta | Anúncios | Landing | Oferta Hotmart |
|---|---|---|---|---|
| BR | 120253148862290503 | F 120253148862300503; G 120253148975930503; H 120253148990570503 | https://upexflow.com/mapa/ | J108707334E / `7zauurot` / R$27 |
| LATAM | 120253149001260503 | F 120253149001280503; G 120253149001290503; H 120253149001300503 | https://upexflow.com/mapa-es/ | S108880262X / `4h6doct8` / US$4.90 |

URLs anunciadas contêm as macros `utm_source={{site_source_name}}`, `utm_medium=paid_social`, `utm_campaign=mapa_t06_br_64comandos` ou `mapa_t06_latam_64prompts`, `utm_content={{ad.id}}`, `utm_id={{campaign.id}}`, `adset_id`, `ad_id`, `placement`. Os CTAs geram `xcod=ma<ad_id>` no BR e `xcod=ml<ad_id>` na LATAM, preservando `off` e `checkoutMode=10`.

## 6. Dashboard e situação no início do dia 14

- T06 BR/LATAM já reconhecidas no catálogo, com 3 anúncios cada. O Intelligence r12 mostra os anúncios F/G/H no painel, com traços (`—`) enquanto a Meta responde `reason=scheduled`; não confundir falta de entrega anterior com perda de métricas.
- A API `/api/catalog-scope` respondeu HTTP 200 para ambas T06, com `analytics.complete_aggregates=true`. Na consulta anterior ao início, os dados reais da campanha permaneciam zerados (coerente com agendamento). Isso não invalida os testes separados na campanha QA.
- O painel agora mostra métricas Meta individuais quando elas existirem; não inventa zero onde o dado ainda está indisponível. Teste de frontend Chrome com catálogo/API de teste verificou F/G/H, refresh/F5 e Sincronizar, preservando seleção.
- Início de entrega programado para **14/12 às 8h BRT** conforme registro. A atividade efetiva após esse horário ainda exige consulta posterior à Meta/Intelligence; não declarar campanha veiculando antes de observar resultados reais.

## 7. Multicarrinho e comércio — estado anterior preservado

- n8n workflow central `8Kec6spIZNg1RPBf` permaneceu em operação. Novas ofertas T06 cadastradas: produto 9097865 + `7zauurot` (BR R$27, pt-BR) e produto 9205660 + `4h6doct8` (LATAM US$4.90, es-419). Foram separadas das mensagens antigas de R$37 e US$7.90 e preservadas as etapas 2h/24h/72h.
- **Não homologado por compra real:** retorno de origem `src/sck/xcod` da Hotmart, disparo/supressão real de recuperação, atribuição de compra aos anúncios F/G/H. Não concluir que integração comercial está 100% apenas pelo cadastro da oferta.
- Travessas T03: scripts próprios r11, checkout W108916222M, C/D identificados com `utm_campaign=pressopen_travessas_t03`, `utm_content=c_escolha/d_valor`, `src/sck/xcod` no clique. Dados históricos da Meta não reconstituem scroll/CTA próprios que nunca foram coletados.

## 8. Checklist de abertura de campanha/produto (sempre executar)

1. Ler o RUNBOOK de raiz e AGENTS.md, reconciliar releases e mounts realmente ativos.
2. Conferir anúncios/UTMs pela Meta e catálogo correto, produtos, ofertas e links da Hotmart.
3. Testar landing por anúncio sem tocar no popup do Pixel; API própria registra visita/scroll/CTA, Pixel continua desligado.
4. Testar browser antigo sem randomUUID e GPC/opt-out; não gerar eventos sob recusa expressa.
5. Verificar URL do proxy, segredo Docker Swarm, conectividade interna, status HTTP 204 e DB, não apenas JavaScript.
6. Verificar no Intelligence Meta por anúncio, jornada por criativo e ausência de misturas BR/LATAM/PressOpen.
7. Conferir multicarinho por oferta, idioma, moeda, cadência, webhook e parada após compra; não disparar mensagens sem autorização.
8. Remover somente registros QA identificados; documentar evidências e pendências; guardar rollback de imagens/binds. Nunca reconstruir histórico que não foi coletado.

## 9. Próximas verificações operacionais (não concluir antecipadamente)

- Após as 8h de 14/12: confirmar novas LPVs Meta e `page_view` na API própria por F/G/H nas duas T06; comparar janelas e atribuições com cuidado.
- Confirmar, com primeira compra/abandono reais, a integração Hotmart e multicarrinho; preço e idioma corretos.
- Monitorar serviço `projects_upexflow_upexflow-land` para ausência de novos 503. **Regra:** qualquer 503 na coleta é incidente e impede declarar analytics saudável.
- Se o checkout tiver CTA de navegação (âncora para oferta) distinto do checkout, medir `offer_click` separadamente; não classificar rolagem como checkout.

## 10. Hand-off ao orquestrador — mandato permanente

> Em todo novo chat, agente, branch Work ou missão, ler AGENTS.md e LEIA-PRIMEIRO-ANALYTICS-E-CAMPANHAS.md antes de pesquisar/deployar. Planejar e testar a coleta própria independentemente do Pixel Meta; respeitar privacidade; verificar conteúdo real da landing, UTMs por anúncio, todos os CTAs, compatibilidade WebView, proxy/segredo e persistência em banco; distinguir aquisição Meta do comportamento próprio; só declarar produção homologada quando navegador→204→PostgreSQL→Intelligence estiver comprovado. Em novos produtos, registrar a oferta no multicarrinho e conferir Hotmart por transação real. Preservar versões, segredos e infraestrutura visível no EasyPanel.

**Documentação versionada neste repositório serve como memória operacional. Não substituir auditoria real da produção.**