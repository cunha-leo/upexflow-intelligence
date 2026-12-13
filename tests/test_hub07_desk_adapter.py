"""Desk v1.147.0 native bridge, with zero Desk source/database modifications."""
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"dashboard"))
from diagnostics_desk import load_config,payload_for_desk,desk_dispatch

class DeskNativeTest(unittest.TestCase):
    def test_fail_closed_when_not_configured(self):
        def missing(_):raise RuntimeError("not configured")
        self.assertIsNone(load_config(missing))
        self.assertEqual(desk_dispatch(lambda: self.fail("should not read database"),missing),"unconfigured")

    def test_only_signed_official_desk_url(self):
        valid="https://desk.upexflow.com/api/v1/webhooks/in/"+"a"*32
        def secret_for(key):return valid if key.endswith("URL_FILE") else "x"*64
        self.assertEqual(load_config(secret_for)[0],valid)
        for bad in ("http://desk.upexflow.com/api/v1/webhooks/in/aabbccddeeff0011",
                    "https://evil.example.com/api/v1/webhooks/in/"+"a"*32,
                    "https://desk.upexflow.com/api/v1/webhooks/in/"+"a"*32+"?redirect=evil",
                    "https://desk.upexflow.com/admin"):
            def wrong(k,value=bad):return value if k.endswith("URL_FILE") else "x"*64
            self.assertIsNone(load_config(wrong))

    def test_data_contract_has_idempotency_and_source_not_private_token(self):
        row={
            "id":"550e8400-e29b-41d4-a716-446655440000",
            "front":"systems","origin_page":"/pt-br/diagnostico/sistemas/",
            "contact_name":"Contato de teste","contact_email":"test@example.invalid",
            "contact_phone":"+55 34 99999-0000",
            "answers":{"interest":"agenda","inv_focus":"Cada profissional tem agenda própria.",
                "email":"test@example.invalid","marketing_consent":False},
            "analysis":{"resumo":"O relato indica etapas manuais na confirmação.",
                "proximo_passo":"Reunião para validar prioridades.",
                "oportunidades":["Mapear agendas","Estudar integrações"]},
            "attribution":{"utm_source":"instagram","utm_campaign":"diagnostico","fbclid":"example"}
        }
        payload=payload_for_desk(row,"accepted")
        self.assertEqual(payload["external_id"],row["id"])
        self.assertEqual(payload["upex_frente"],"systems")
        self.assertEqual(payload["utm_source"],"instagram")
        self.assertEqual(payload["upex_status_pdf"],"enviado_ao_servidor")
        self.assertIn("upex_resposta_inv_focus",payload)
        self.assertNotIn("upex_resposta_marketing_consent",payload)
        self.assertNotIn("access_token",str(payload))
        self.assertIn("upex_oportunidades",payload)

if __name__=="__main__":unittest.main()
