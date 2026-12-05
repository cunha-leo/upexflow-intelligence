# R3-A — Campaign Lab

Objetivo: registrar configuração observada e comparar desempenho de campanhas e conjuntos, preservando as fontes e o isolamento do R2. Não substitui o Gerenciador de Anúncios e não modifica campanhas.

## Dados
- Campanha: objetivo, tipo de compra, estratégia de lance, orçamento (moeda da conta quando confirmada; unidades mínimas caso contrário), datas e estado.
- Conjunto: otimização, cobrança, lance, orçamento, idade, gênero, países/regiões, posições, dispositivos, atribuição e configuração Advantage quando retornada.
- Públicos personalizados: apenas contagens, sem membros, IDs/nomes ou coordenadas armazenados. Interesses e comportamentos do catálogo público Meta podem ser registrados como rótulos agregados. Fingerprint do targeting detecta alterações em regras redigidas, sem armazenar a regra bruta.
- Performance no nível de campanha e conjunto, nos primeiros 1/3/7/14 dias de calendário desde marcos cadastrados. Não comparar dias incompletos; o primeiro dia pode ser parcial e o fuso da conta é consultado e identificado quando disponível; caso contrário o recorte usa BRT com aviso.
- Entrega observada por idade/gênero, região, plataforma/posição ou dispositivo, mediante consulta separada. Não somar alcance de segmentos.
- Estado N/D/empty/pending explícito. Paginação parcial rejeitada, sem inventar zeros.
- Histórico de configurações observadas e resultados por dia de captura/intervalo. Coletor a cada seis horas após iniciar o serviço; armazenamento JSON atômico no volume /app/data/campaign-lab, limite de 8 MB por arquivo com erro explícito (não exclui histórico). Não retroage ao lançamento. Só duas campanhas conhecidas T02/T03 nesta primeira etapa.
- Comparação usa relatório do nível de campanha inteiro, incluindo quaisquer anúncios nela presentes; R2 continua restrito à lista de anúncios conhecidos.

## Governança
Token ads_read existente, nenhum novo segredo, nenhuma operação Meta de escrita. Não alterar PostgreSQL, Authelia, DNS ou campanhas. Sem identificação individual. A hipótese de segmentação vencedora precisa controlar objetivo, criativo, orçamento, janela, amostra e mudanças da landing; comparação observacional não prova causalidade.

## Pendências de homologação
Verificar campos e combinações retornados na conta real, fuso e moeda, volume persistente gravável, capturas, testes de API, rollback. Fase futura: cadastro dinâmico de novas campanhas, snapshots iniciais antes da publicação, histórico de alterações Meta quando autorizado, hipóteses versionadas, detalhamento de vídeo e métricas de checkout/Hotmart conciliadas. Não declarar R3 em produção antes do readback.

## R3-B — visualização cruzada

Escopo de produto explícito MAPA. Seis gráficos de campanhas (impressões, CTR, CPC, CPM, gasto, alcance) com escalas independentes. Comparação de dois relatórios por segmento com seletor de indicador, sem somar alcances e sem preencher linhas ausentes com zero. Formato de criativo usa o breakdown oficial creative_format_classification quando retornado; não infere estático/vídeo a partir do nome. Bloqueio de gráfico monetário se moeda desconhecida ou divergente. As consultas ainda precisam ser verificadas na conta real.
