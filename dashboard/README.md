# MAPA Intelligence V3 — Central de Conversão (01/12/2026)
Aplicativo local desenvolvido para cruzar as fontes do funil comercial sem substituir o backend comercial original.
**Acesso somente neste computador:** http://127.0.0.1:18765/ (servidor Python escuta apenas 127.0.0.1).
**Inicialização/reabertura:** `powershell -NoProfile -ExecutionPolicy Bypass -File C:\Dev\upexflow\modules\publisher\mapa\analytics\MAPA-INTELLIGENCE.ps1 -Dias 3`.
Se Windows for reiniciado, execute esse comando novamente. Não há tarefa agendada ou serviço de inicialização automática.

## Fontes
1. **Meta Ads:** arquivo `data/meta-ads-latest.xlsx` importado manualmente pelo botão do painel. Leitura de snapshot, NÃO atualização direta da API Meta. Fonte inicial importada: `MAPA-META-ANUNCIOS-2026-12-01.xlsx` (seis anúncios ativos; 5.837 impressões, 19 cliques link, R$30,87 gasto). Não comparar cliques desse snapshot a visitas de períodos diferentes.
2. **MAPA Analytics próprio:** conexão SSH privada `upexflow-vps` para `sh /root/deploy/mapa-analytics-report.sh {1,3,7,14}`. Eventos de visita, scroll, engajamento, checkout e origens (até 100 visitas detalhadas); consulta em cache 28s; visualização recarrega quando aberta a cada 60s.
3. **API/base comercial original:** somente leitura agregada por `sh /root/deploy/mapa-hotmart-aggregate.sh {dias}`. Não modifica contas, compras, acesso, assinatura ou checkout. Os resultados comerciais históricos podem incluir homologações e não são atribuídos automaticamente aos anúncios.
4. **Webhook de marketing Hotmart:** eventos do produto MAPA registrados no serviço `projects_upexflow_mapa-analytics`, consultados pela API privada. Webhook Hotmart v2.0 criado em 01/12/2026, teste oficial de 10 notificações HTTP200. Produto fictício nos testes: corretamente ignorado pela coleta de vendas reais.

## UI
Painel em sete áreas: aquisição, comparação de criativos, landing, atribuição, jornadas, checkout e roteiro de decisão.
Possui filtros de campanhas por objetivo, período 1/3/7/14 dias (para analytics próprio), busca por visita, lateral com eventos em ordem cronológica, download de CSV e importação manual de XLSX.
Os IDs de anúncio ainda não validados permanecem identificados como tal; só C10 do exemplo possuía nome confirmado no Meta. Não inventar nomes para demais IDs. Origem `ig` ou `wa` é parâmetro de URL, não prova de clique pago.
Sem serviços externos de UI, mapas de calor, captura de tela ou gravação de dados pessoais. A versão anterior `PAINEL-MAPA-ANALYTICS-V2.html` fica preservada como fallback.

## Arquivos
- `dashboard/server.py` — HTTP local, leitura Meta do XLSX, SSH privado para fontes agregadas, API JSON, importação de Excel validada.
- `dashboard/index.html`, `style.css`, `app.js` — interface.
- `dashboard/data/meta-ads-latest.xlsx` — snapshot Meta importado localmente.
- `MAPA-INTELLIGENCE.ps1` — launcher do serviço local + Edge.
- Porta local: **18765** (8787 indisponível/bloqueada neste Windows).
- Segurança: bind loopback, validação de cabeçalhos Host e Origin, nenhum token do Hotmart/Meta no navegador, sem exposição de porta pública.
- **Não publicar o servidor Python diretamente na internet** nem habilitar acesso em rede sem autenticação e novo projeto de segurança.

## QA 01/12/2026
- Python `py_compile` e Node `--check` passaram.
- HTTP 200 página, Playwright Edge headless: seis anúncios, quatro origens, quatro visitas, oito cartões no painel anterior e nova interface funcional, `JS_ERRORS=[]`.
- Modal de jornada abre e mostra eventos cronológicos; importação XLSX via navegador finalizou `Importado.`, com total Meta consistente (19 cliques).
- Leitura agregada no momento da homologação: quatro chegadas de landing (3 `ig`, 1 `wa`), 1 engajamento 10s, zero scroll de 25%, zero clique checkout, zero vendas reais no Analytics (amostra insuficiente para inferir falha da landing).
- Serviços de produção `projects_upexflow_mapa-analytics` e `projects_upexflow_upexflow-land` permaneceram em 1/1. Nenhuma alteração no Meta Ads/Hotmart checkout/API comercial nesta etapa do dashboard.

## Pendências
- Meta Ads NÃO tem integração/API automática. O painel usa XLSX importado ou detecta automaticamente uma exportação de anúncios mais recente, com colunas válidas, salva em Downloads; a leitura ocorre na próxima consulta da API local (cache de 28s, UI recarregada a cada 60s com a aba visível). Este mecanismo NÃO acessa a Meta nem obtém novos dados por conta própria. Para números atuais, o usuário ainda precisa exportar novo Excel no Gerenciador de Anúncios (ou conectar oficialmente a API Meta em projeto separado), salvando em Downloads. O painel informa a janela da exportação, nome e horário do arquivo. Não atribuir nome de 'realtime' ao status do coletor.
- Identificar e validar demais campaign/ad IDs diretamente na Meta, sem falsificar nomes.
- Verificar `xcod` e receber evento GENUÍNO do produto 9097865 para associar resultado comercial ao anúncio.
- Conciliar configuração Docker Swarm do serviço analytics com wizard EasyPanel antes de redistribuição.
- Realizar revisão LGPD e de backups, mantendo minimização de dados.

## V3.1 — recorte de campanha, baseline e proteção contra mistura (03/12/2026)

**Estado:** implementado SOMENTE no painel local, sem publicar/reimplantar serviços de landing/analytics/API/Hotmart ou alterar a Meta. URL privada inalterada: http://127.0.0.1:18765/.

- Campanha selecionada por padrão: **T02**, identificador exato `mapa_criterio_v2_202612`, sem somar tráfego de T01, anúncios desativados, acessos diretos ou visitas sem identificador. Exibe **0** enquanto não houver eventos T02.
- Marco inicial explícito: **02/12/2026 00:00 BRT**, configurável pelo campo `Início da medição (BRT)` e lembrado somente pelo navegador do painel (`localStorage` local). Atualizar para hora real de go-live se desejar eliminar prévias pré-publicação. Essa preferência local não edita banco nem anúncio.
- Seletor `Campanha`: T02 padrão; campanhas históricas listadas somente quando aparecem no relatório geral; `Histórico geral — todas as campanhas` é escolha explícita, nunca default.
- Novo endpoint do servidor **local** `GET /api/campaign-scope?days=3&campaign=...&since=...`, validado por chave exata e timestamp de timezone explícito. Implementação em `campaign_scope.py` faz consulta PostgreSQL **BEGIN READ ONLY**, dentro do container de analytics existente via SSH; não cria serviço novo na VPS. Os totais da campanha não dependem do limite anterior das últimas 100 visitas. Em casos acima de 20 mil eventos na janela, interrompe em vez de exibir parcial.
- Indicadores afetados: aquisições Meta (quando houver Excel correspondente, identificadas por nome T02), visitas, engajamento, scroll, checkout, funil, qualidade, origem, jornadas, CSV e eventos analíticos Hotmart. **Totais gerais comerciais sem atribuição são ocultados em modo campanha**. Eventos Hotmart mostrados na T02 somente com `xcod` associado aos IDs dos quatro anúncios.
- Relatório Meta permanece importado por Excel, nunca realtime. Enquanto o Excel não contiver T02, os números Meta são **— (desconhecidos)**, e NÃO zero. O snapshot histórico T01 pode ser visualizado apenas no modo geral.
- Na indisponibilidade do endpoint isolado, **fail closed**: todos os KPIs e tabelas ficam vazios/— e mostram indisponibilidade. **Jamais reutilizar dados gerais ou da campanha anteriormente selecionada**.
- Controles `days` (1/3/7/14) restringem a janela; retenção bruta do coletor segue **14 dias**, não equivale a histórico vitalício por campanha. Se for necessária análise de campanhas além de 14 dias, planejar rollup diário próprio antes de expirar o período.
- Atribuição a criativo/compra: a T02 ainda tem `utm_content={{ad.name}}` nos anúncios. O coletor salva o nome como `creative`, mas o `xcod` Hotmart será só `mafb`/`maig` se não receber ID numérico. **Antes do go-live, validar mudança específica da T02 para `utm_content={{ad.id}}`**, conservando `utm_campaign=mapa_criterio_v2_202612`. Essa alteração NÃO foi realizada neste ajuste do Intelligence.
- Arquivos novos: `dashboard/campaign_scope.py`. Editados: `dashboard/server.py`, `dashboard/index.html`, `dashboard/app.js`, `dashboard/style.css`. Backups locais imutados por este patch: `<arquivo>.bak-mapa13-scope-20261203`.
- QA: `py_compile` e `node --check` aprovados; consulta SQL T02 = 0, campanha antiga separada = 19 visitas desde 01/12 (ou 8 desde 02/12); interface Playwright T02 0 → histórico 72 → antiga 8 → T02 0; sem erros JS; simulação de falha HTTP 503 no endpoint isolado oculta todos os KPIs. Evidências em `C:\Dev\MAPA-T02-SAFE-UPLOAD\MAPA13-QA-V31-RESULT.json`, `MAPA13-QA-FAIL-CLOSED.json` e `MAPA13-INTELLIGENCE-V31-T02.png`.
