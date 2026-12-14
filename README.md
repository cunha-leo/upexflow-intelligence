# UpexFlow Intelligence

> **LEIA PRIMEIRO — Regra operacional obrigatória (14/12/2026):** [Analytics independente do Pixel Meta, novos produtos e campanhas](LEIA-PRIMEIRO-ANALYTICS-E-CAMPANHAS.md). Todos os agentes devem ler também [AGENTS.md](AGENTS.md) antes de qualquer alteração. Testar landing sem aceitar o Pixel, navegadores in-app, POST HTTP 204, banco e Intelligence. As referências de release R10 abaixo são históricas; **não** instruem downgrade da produção.

> **Release mais recente: R10 (10/12 BRT)** — O painel unificado agora inclui T05 Brasil e T05 LATAM no mesmo portfólio UpexFlow, preservando mercado/Hotmart separados. Intelligence mapa-t05-latam-catalog-20261210-r10; Trade landing r5 e coletor r4 inalterados. Veja [QA e rollout LATAM](docs/MAPA-T05-LATAM-DYNAMIC-CATALOG-20261210.md).


> **Inteligência de negócio para conectar aquisição, comportamento, checkout e conversão.**

**Python · JavaScript · PostgreSQL · Meta Marketing API · Hotmart · Docker · EasyPanel**

[Aplicação online — acesso autorizado](https://intelligence.upexflow.com/) · [Arquitetura](#arquitetura) · [Módulos](#módulos-e-benefícios) · [Evidências](#evidências-e-estado) · [Tecnologias](#tecnologias-e-ambientes)

Uma plataforma interna de análise do funil comercial, criada para transformar fontes fragmentadas em uma visão integrada de marketing e comportamento. O primeiro caso de aplicação é o MAPA; a evolução para múltiplos portfólios exige segregação de dados e validação própria.

## Estado de produção — 10/12/2026 (MAPA + Trade)

O Git foi reconciliado com o código que efetivamente executa MAPA T05 BR/LATAM e Trade. Não publicar a partir de branches antigas sem conferir os hashes e o estado canônico. Consulte [Reconciliation MAPA+Trade](docs/PRODUCTION-MAPA-TRADE-RECONCILIATION-20261210.md).

## Qual problema resolve?

Investimento, cliques, visitas, engajamento e vendas podem estar em sistemas diferentes. Compará-los sem respeitar campanhas, janelas e identificadores pode produzir conclusões incorretas. A Intelligence centraliza a leitura e evidencia limites de atribuição, preservando os sistemas comerciais de origem.

## Módulos e benefícios

| Módulo | Valor |
| --- | --- |
| Visão geral e aquisição | Acompanha métricas de campanhas e anúncios, incluindo CTR, CPC, CPM e investimento quando disponíveis. |
| Landing Intelligence | Mede eventos first-party, engajamento, scroll e sinais de checkout. |
| Jornadas e atribuição | Organiza eventos cronológicos e relaciona origens somente quando há evidência suficiente. |
| Campaign Lab e diário | Compara experimentos e documenta observações e hipóteses. |
| Conversion Radar | Apoia a investigação de discrepâncias e gargalos do funil. |
| Checkout / Hotmart | Consulta eventos e indicadores comerciais dentro dos limites de autorização e atribuição. |

## Arquitetura

```mermaid
flowchart TB
    M["Meta Marketing API"] --> B["Backend Python • leitura"]
    L["Landing pages • eventos first-party"] --> D[("PostgreSQL")]
    H["Hotmart • eventos autorizados"] --> D
    D --> B
    B --> S["Escopo por campanha e janela"]
    S --> V["Validação e agregação"]
    V --> U["Dashboard HTML / CSS / JS"]
    subgraph vps["VPS Linux • EasyPanel / Docker"]
      B
      S
      V
      U
    end
    X["Usuário autorizado"] --> T["HTTPS • Traefik / Authelia"]
    T --> U
    classDef primary fill:#0e7490,color:#fff,stroke:#155e75
    class B,V,U primary
```
Visão lógica do ambiente publicado documentado em dezembro de 2026. A baseline local utilizava importações XLSX e relatórios privados via SSH; a arquitetura evoluiu para serviços Linux e fontes de leitura controlada.

## Fluxo de análise

```mermaid
flowchart LR
    A["Campanha"] --> B["Visita"]
    B --> C["Engajamento"]
    C --> D["Clique checkout"]
    D --> E["Evento comercial"]
    E --> F{"Atribuição validada?"}
    F -->|Sim| G["Indicador atribuído"]
    F -->|Não| H["Sem atribuição confirmada"]
```
O funil representa sinais distintos, não uma garantia de conversão. O sistema não deve atribuir compras sem identificador validado, misturar campanhas ou interpretar dado indisponível como zero.

## Tecnologias e ambientes

| Camada | Stack |
| --- | --- |
| Interface | HTML, CSS, JavaScript, dashboard responsivo |
| Backend | Python 3.13, API HTTP, agregações e escopo de campanha |
| Fontes | Meta Marketing API, PostgreSQL, eventos Hotmart, snapshots XLSX históricos |
| Infraestrutura | VPS Linux, Docker, EasyPanel, Traefik, Authelia |
| Qualidade | Git/GitHub, branches, testes Python, verificação JS, QA desktop/mobile, rollback |

## Evidências e estado

- **01/12/2026:** baseline local com sete áreas de análise e QA funcional registrado.
- **05/12/2026:** Conversion Radar R4 implantado, 34 testes Linux aprovados e verificações de saúde registradas.
- **06/12/2026:** escopo T04 implantado; 36 testes Linux aprovados e interface autenticada verificada. A evidência não comprova ingestão real posterior.
- A extensão para múltiplos portfólios e as frentes de copiloto, MCP e voz têm estados próprios de desenvolvimento/homologação; não são anunciadas como entregas completas.

> **Sobre as branches:** os estados antigos de main/develop foram superados pela reconciliação operacional de 10/12/2026. A imagem implantada e os hashes em produção prevalecem sobre inferências a partir de um commit. Um merge Git não faz deploy automaticamente.

## Explore o repositório

- [Baseline local](dashboard/README.md) e [registro da importação](docs/BASELINE-IMPORT.md)
- [Código da aplicação](dashboard/)
- [Linha de desenvolvimento](../../tree/develop)
- [Governança de agentes](AGENTS.md)

## Segurança e governança

Consultas de leitura, segregação por identificador e período, falha explícita quando uma fonte não está disponível, minimização de dados e credenciais fora do Git. O painel não executa mudanças automáticas em campanhas, checkout ou bancos comerciais. Deploy exige validação, imagem versionada, health check e rollback.

---

**Projeto de Leonardo Cunha** · Análise de negócio, arquitetura de dados, desenvolvimento assistido por IA e validação.

[UpexFlow](https://upexflow.com/) · [LinkedIn](https://www.linkedin.com/in/cunha-leo/)

*O painel online requer autorização. Acesso ao código não equivale a acesso a dados comerciais.*
