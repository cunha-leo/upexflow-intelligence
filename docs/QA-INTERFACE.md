# QA da interface — 14/12/2026

**Ambiente:** build local isolada do UpexFlow Intelligence; nenhum sistema externo alterado.

- Renderizacao desktop Edge (1440px): sem erro de JavaScript; sem overflow horizontal.
- Renderizacao mobile Edge (390px): sem erro de JavaScript; sem overflow horizontal.
- Interacao Playwright com respostas simuladas: 2 campanhas aparecem em portfolios distintos; filtro UpexFlow reduz para 1.
- Botao Preflight exibe resultado do contrato.
- Formulario envia os 4 eventos selecionados, corretamente, por JSON.
- As respostas da API usadas no teste de interface sao **mock**, nao sao dados reais da Meta/Hotmart.
- Suite 16 testes de estrutura, HTTP e contratos aprovada antes do commit.
- A API conectada ao banco real permanece bloqueada ate configurar segredos pelo EasyPanel.
- Nao ativar ingestao de dados ou qualquer dominio publico ate homologacao de login e gateway.
