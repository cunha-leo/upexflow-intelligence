# Arquitetura v0.1
- intelligence-web: painel e backend modular, com separação interna web/API.
- intelligence-db: banco exclusivo Intelligence; schemas por módulo.
- PressOpen: landing pages, app MAPA e dados operacionais de produtos.
- LIFE, Authelia, DeskcomCRM e UpexNote: independentes.
- Legado upexflow-intelligence: preservado, sem alteração.
- Nenhuma campanha deve exigir novo serviço ou mudança de código para UTMs/eventos previstos no contrato.
- Sem worker separado até haver justificativa de isolamento e carga.
- Não fazer deploy sem homologação e autorização.
