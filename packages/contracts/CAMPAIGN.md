# Contrato de campanha v0.1
Campos mínimos: portfolio_id, product_id, campaign_id, source, medium, landing_url, checkout_url, utm_campaign, events_enabled, status.
Eventos padronizados: page_view, scroll_depth, cta_click, checkout_click, purchase_confirmed.
Todo evento: event_id, timestamp, portfolio_id, product_id, campaign_id, session_id, event_type, properties, consent_state.
Recepção: validar schema, idempotência por event_id, rejeitar identificação incompatível.
Compra: confirmação via webhook autenticado, nunca inferir compra por clique.
