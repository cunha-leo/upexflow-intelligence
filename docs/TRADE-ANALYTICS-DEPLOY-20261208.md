# Trade Analytics — implantação 08/12/2026
## Estado verificado
- Landing pública Trade publicada no serviço EasyPanel existente projects_upexflow_external-trade-landing, imagem trade-analytics-r2-20261208.
- API interna 127.0.0.1:3000, Nginx público porta 80, health público /healthz confirma banco. Nenhum novo serviço oculto.
- PostgreSQL lógico trade_analytics, roles trade_analytics_app e trade_intelligence_reader; leitor SELECT sem INSERT; secrets fora do Git.
- 29 requisições históricas ADS202 recuperadas, agregadas por hora, sem IP ou identificadores individuais no banco. Novas requisições são contadas separadamente, independentemente do pixel. Visitas comportamentais exigem escolha própria; opção "Só medição do site" separa Meta. Legado de recusa preservado.
- QA isolado: dez eventos HTTP 204, incluindo scroll 25/30/40/50/100%, CTA e saída; todos removidos. Origem estrangeira rejeitada. Primeira tentativa sofreu rollback por PORT=80 injetado pelo painel; R2 usa TRADE_ANALYTICS_PORT, passou QA e publicação.
- Imagem candidata Intelligence trade-multiportfolio-r1-20261208 construída e testada com banco real (29 históricos, 0 novos, 0 visitas com medição no momento). Publicação do dashboard não executada devido bloqueio da ferramenta; versão anterior mantida.
- Meta do Trade: token MAPA não autorizou consulta (HTTP 400). Credencial read-only própria pendente. Não confundir indisponibilidade com zero. Hotmart: receptor preparado, HOTTOK e cadastro externo pendentes; não afirmar webhook funcional.
## Deploy e reversão
- Backup privado /root/deploy/backups/trade-landing-before-analytics-20261208.json e imagem anterior v8-pixel-tn-20261207. Backup Intelligence /root/deploy/backups/intelligence-before-trade-20261208.json.
- Código de build VPS /root/deploy/trade-analytics-r2-20261208. Imagem candidata Intelligence /root/deploy/intelligence-trade-multiportfolio-r1-20261208.
- O deploy da landing foi via atualização do serviço existente no Swarm; conciliar secrets, configuração de build e fonte do serviço com EasyPanel antes de redeploy pelo painel. Não reexecutar provisionamento sem verificar estado.
- Revisar rotação do arquivo agregado de chegadas e homologar Hotmart, Meta Trade, UI e regressão MAPA ao publicar dashboard.
- Não modificar campanhas, checkout comercial, pixel do MAPA nem configurações de autenticação.
