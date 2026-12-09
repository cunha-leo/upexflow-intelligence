# Trade — recuperação da medição própria e clique no checkout (09/12/2026)

## Diagnóstico confirmado
- Em produção, o navegador somente iniciava `window.tradeAnalytics.start()` quando `allowSite` estava habilitado pelo popup. A medição própria não depende da Meta, mas, por essa condição, permanecia desligada na maioria das primeiras visitas.
- Os dois anúncios reais e preservados na Meta estão pausados: `C02 Organização para 2027` ID `120252908021240548` e `C03 Clareza de resultados` ID `120252908022580548`. Seus URLs reais usam `utm_campaign=ads202&utm_content=c02` e `...c03`, sem `ad_id` numérico. A ingestão aceita eventos com criativo vazio, mas o dashboard filtra pelos IDs verificados e não conseguia atribuir esses eventos à ADS202.
- As seções principais não tinham identificadores rastreáveis (somente `#oferta`). O botão `#buy` redirecionava corretamente à Hotmart e emitia `checkout_click` **apenas quando o rastreador estava ativo**.
- Antes da correção, a consulta read-only ao banco Trade (7 dias) encontrou 24 eventos, cinco identificadores de visita e um `checkout_click` não atribuído à ADS202; não confundir com total real de compradores.

## Alteração restrita à landing
- A medição própria inicia na primeira visita, independentemente da opção de Pixel Meta; escolhas explícitas anteriores `none` ou legado `no` continuam impedindo medição. `trade_analytics_off=1` continua desativando. A interface divulga o comportamento e permite escolher `Só necessário` para se opor à medição; o Pixel Meta continua dependendo de `Permitir ambas`.
- Mapeamento estrito e verificado das tags `c02` e `c03` para IDs de anúncio, somente quando `utm_campaign=ads202` e `utm_source=facebook`; não inventa IDs em campanhas não verificadas. Encaminhamento ao checkout passa a preservar `xcod=tn<ad_id>` sob medição ativa.
- Seções monitoradas: `hero`, `organizacao`, `pratica`, `oferta`, `faq`. Percentuais 5,10,25,30,40,50,75,90,100%; `checkout_click` no botão `#buy`.
- Política de privacidade da landing atualizada para refletir que a medição própria opera sem cookies persistentes nem ID persistente no navegador; dados de eventos retidos por até 14 dias. Meta permanece autorização separada.
- Não alterar preço R$ 19,90, checkout Hotmart, order bump, campanha ADS202, layout, anúncios ou coletor.

## Evidência técnica de produção
- Landing atualizada **no mesmo serviço** `projects_upexflow_external-trade-landing`, imagem `easypanel/projects_upexflow/external-trade-landing:tracking-r3-20261209`. Camada sobre `central-proxy-r2-20261208` modificou somente `index.html`, `trade-analytics.js`, `privacidade.html`.
- Testes QA locais desktop 1440x900 e mobile 390x844: `page_view` sem clique no banner; cinco seções; rolagem 100%; evento `checkout_click`; navegação Hotmart com `xcod` C02 correto; Pixel não iniciado; opção prévia `none` respeitada.
- Teste ponta-a-ponta em produção pela rota `/__analytics` (HTTP 204) e `#buy` (destino interceptado em browser para não gerar compra): consultas read-only no PostgreSQL confirmaram **3 visitas de diagnóstico, 3 page_view, 3 checkout_click**, todos com eventos de seções e rolagem; `utm_campaign=qa_tracking_20261209` mantém QA fora da ADS202.
- Serviço atualizado `start-first`, `rollback` para falhas, com `1/1` saudável, sem serviço novo, e coletor e Intelligence também `1/1`. Backup antes da alteração: `/root/deploy/backups/reconcile-20261209/landing-before-tracking-fix.json`. Fonte da imagem: `/root/deploy/trade-tracking-fix-20261209`.

## Governança, LGPD e persistência
A ANPD admite legítimo interesse para medição de audiência em contextos restritos, sujeito a teste de balanceamento; **não é autorização geral para perfilamento publicitário**. O mecanismo atual usa UUID efêmero por visita e parâmetros de campanha; embora não armazene cookie analítico, eventos podem constituir dados pessoais pseudonimizados. O responsável deve formalizar avaliação de finalidade, necessidade, proporcionalidade, transparência e oposição, e rever a base legal se usar eventos para perfilamento. Consulte o Guia ANPD de Cookies e o Guia ANPD de Legítimo Interesse. Não incluir Pixel Meta na base de legítimo interesse.
- A configuração persistida no EasyPanel da landing deve ser conciliada com a imagem atual antes de usar `Implantar`; nenhum redeploy do painel executado. `docker service inspect` fornece imagem e segredos ativos. Preservar o histórico e rollback.
- Eventos antigos não enviados ao coletor **não podem ser reconstruídos** por esse ajuste. Na ADS202, novas visitas devem ser atribuídas pela `utm_content` verificada; em futuros criativos com tags diferentes, usar ID real via parâmetro rastreável e atualizar a associação validada.

## Complemento: chegada HTTP sem ad_id (ADS202 C02/C03)

Diagnóstico adicional em 09/12/2026: o `default.conf.template` do proxy de Trade registrava chegadas pagas somente quando a URL raiz possuía `ad_id` numérico. Os links reais dos anúncios C02/C03, verificados diretamente na Meta, usam `utm_content=c02/c03` com `utm_campaign=ads202`; portanto, mesmo a chegada HTTP paga seria omitida do log `trade_arrivals.log` e do agregador `analytics_arrival_hourly`.

Correção: `default.conf.template` passa a resolver `ads202:c02` e `ads202:c03` exclusivamente para os IDs verificados e usar `$trade_resolved_ad_id` na condição e no log de chegadas. Parâmetros `ad_id` numéricos explícitos continuam válidos. A lógica de envio `/__analytics`, de checkout e o Pixel não foram modificados.

**Implantação:** imagem `easypanel/projects_upexflow/external-trade-landing:tracking-v4-arrivals-20261209` aplicada no mesmo serviço `projects_upexflow_external-trade-landing` com atualização start-first/rollback automático. Contêiner saudável, `nginx -t` OK, Swarm `Service ... converged`. Fonte da imagem `/root/deploy/trade-arrival-fix-20261209`.

**Limite interpretativo:** a API já registrava eventos de QA próprios, mas a campanha ADS202 tinha **zero `page_view` medido em seu escopo**, conforme consulta read-only do PostgreSQL. Três `page_exit` sem criativo e um `page_exit` com ID C03 (gerados durante verificações) não equivalem a `page_view` válido. Os anúncios C02/C03 estavam pausados no momento. A correção só melhora chegadas futuras: não reconstrói eventos/rolagens passados, não prova compradores e não ativa anúncios. O dashboard não apresenta faixa de 60% nesta versão.
