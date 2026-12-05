# UpexFlow Intelligence

Plataforma interna de inteligência de marketing, aquisição, checkout e conversão da UpexFlow.

## Estado do projeto

- Repositório privado: https://github.com/cunha-leo/upexflow-intelligence
- Branch main: importação de baseline local, sem implantação.
- Branch develop: migração Linux/VPS em homologação.
- Primeiro módulo: MAPA Marketing Intelligence.

## R2 — candidato a homologação

A versão R2 aplica a prévia Mineral/Oxide aprovada ao HTML/CSS/JS real. Mantém as fontes e o isolamento de campanhas, acrescenta CPC, CPM, alcance deduplicado e frequência (quando validados pela Meta), além da série diária e funil. Leia [docs/R2.md](docs/R2.md) antes de publicar.

## Funcionalidades preservadas
- Métricas Meta por campanha e anúncio.
- Eventos first-party da landing MAPA.
- Isolamento estrito de T02 e T03.
- Eventos Hotmart atribuídos somente quando há xcod exclusivo do anúncio.
- Jornadas, profundidade, engajamento e sinais de checkout.
- Atualização automática a cada 60 segundos com a página visível.

## Arquitetura
- Python 3.13 + HTTP server e interface estática.
- Container Linux independente.
- PostgreSQL read-only para eventos first-party.
- Meta Marketing API read-only.
- EasyPanel como gerenciador do projeto e serviço.
- Traefik + Authelia para HTTPS e autenticação de dois fatores.
- Volume persistente exclusivo para snapshots técnicos.

## Governança
- main = produção homologada.
- develop = homologação e desenvolvimento.
- Não versionar segredos, tokens, exports XLSX, dados de compradores ou snapshots brutos.
- Não alterar campanhas, checkout, landing, coletor ou bancos comerciais a partir do Intelligence.
- Falhas de fonte devem ser exibidas como indisponibilidade, nunca como zero.
- Toda implantação exige commit, imagem versionada, health check, readback e rollback.

## Desenvolvimento local
Requer Python 3.13 e dependências de requirements.txt.

1. Criar ambiente virtual: python -m venv .venv
2. Ativar: .venv\Scripts\Activate.ps1
3. Instalar: pip install -r requirements.txt
4. Definir MAPA_DASHBOARD_PORT=18765 e MAPA_DASHBOARD_HOST=127.0.0.1
5. Iniciar: python dashboard\server.py

A aplicação local precisa de arquivo de token Meta e credenciais PostgreSQL configuradas fora do Git para carregar as fontes reais.

## Documentação
- docs/ARCHITECTURE.md
- docs/DEPLOY.md
- docs/BASELINE-IMPORT.md
- dashboard/README.md
- AGENTS.md
