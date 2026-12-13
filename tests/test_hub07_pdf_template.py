"""HUB07: stable PDF template; LLM is responsible only for diagnosis content."""
import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"dashboard"))
from diagnostics_engine import build_pdf, diagnostic_cta, _answers_for_pdf, FRONT_NAMES
ID="550e8400-e29b-41d4-a716-446655440000"
DIAG={
 "titulo":"Diagnóstico inicial","resumo":"A recepção relatou dificuldades para confirmar agendamentos de forma consistente.",
 "observacoes":["Os horários são anotados manualmente.","A recepção atua em mais de um canal."],
 "hipoteses":["Pode haver retrabalho, a confirmar em conversa."],
 "oportunidades":["Mapear o agendamento antes de selecionar sistemas.","Avaliar confirmação de horários.","Estudar sistemas existentes."],
 "perguntas_reuniao":["Quais profissionais usam a agenda?","Quantos atendimentos acontecem em um dia?"],
 "proximo_passo":"Converse conosco para definir prioridades antes de investir.",
 "cta":"conversa"
}
ANS={
 "interest":"agenda","businessType":"clinica","teamSize":"2-5",
 "challenge":"Cinco agendas e dois atendentes geram retrabalho nas confirmações.",
 "current":"O atendimento recebe mensagens e consulta agendas manualmente.",
 "goal":"Diminuir o retrabalho sem contratar soluções excessivas.",
 "investigation":{"inv_people":"Recepção e profissionais da clínica fictícia.",
  "inv_focus":"Como confirmar horários sem duplicidade?"}
}
class TemplateContract(unittest.TestCase):
 def test_english_spanish_portuguese_pdfs_from_same_static_layout(self):
  for language in ("pt-br","en","es"):
   pdf=build_pdf(ID,"systems",language,DIAG,answers=ANS,contact_name="Mariana de Almeida",contact_email="mariana@example.invalid",contact_phone="+5541985145851")
   self.assertTrue(pdf.startswith(b"%PDF-"))
   self.assertGreater(len(pdf),4500)
   self.assertLess(len(pdf),2_000_000)
 def test_questionnaire_answers_are_in_fixed_order(self):
  answers=_answers_for_pdf(ANS,"pt-br")
  labels=[x[0] for x in answers]
  self.assertEqual(labels[0],"O que gostaria de melhorar ou explorar?")
  self.assertIn("Como são feitos confirmações, cancelamentos e remarcações?",labels)
  self.assertTrue(any("Cinco agendas" in value for label,value in answers))
 def test_whatsapp_cta_is_official_and_product_is_direct(self):
  label,url=diagnostic_cta("systems","pt-br","DX-550E8400",ANS)
  self.assertIn("WhatsApp",label)
  self.assertTrue(url.startswith("https://wa.me/553484432671?text="))
  self.assertNotIn("DX-550E8400",url)
  self.assertIn("Sistemas",url)
  self.assertEqual(label,"Continuar no WhatsApp")
  self.assertEqual(diagnostic_cta("products","pt-br","DX-550E8400",{"interest":"mapa"})[1],
                   "https://upexflow.com/mapa/")
 def test_main_questionnaire_codes_are_human_readable(self):
  raw={
   "segment":"clinica","context":"em-operacao",
   "teamSize":"2-5","need":"2","painPoints":["p1","p4"],
   "details":"Recepção trabalha com múltiplos canais.",
   "channels":["c1","c2"],"expectedResult":"Organizar atendimento"
  }
  fields=_answers_for_pdf(raw,"pt-br","main")
  self.assertTrue(any(label=="Que tipo de melhoria você busca primeiro?" and
                      value=="Melhorar atendimento e relacionamento" for label,value in fields))
  self.assertTrue(any("Demora ou falhas" in value for label,value in fields))
  self.assertTrue(any("WhatsApp" in value for label,value in fields))
 def test_specialized_select_codes_are_readable(self):
  data={**ANS,"investigation":{**ANS["investigation"],"inv_scale":"s2","inv_impact":"s1"}}
  fields=_answers_for_pdf(data,"pt-br","systems")
  self.assertTrue(any(label=="Quantas pessoas utilizariam ou consultariam o sistema?" and value=="2 a 5 pessoas" for label,value in fields))
  self.assertTrue(any(label=="O que mais precisa melhorar?" and value=="Agendas e compromissos" for label,value in fields))
 def test_partners_cta_is_specific(self):
  label,url=diagnostic_cta("partners","pt-br","DX-550E8400",{})
  self.assertEqual(label,"Conversar sobre parceria")
  self.assertTrue(url.startswith("https://wa.me/553484432671?text="))
 def test_static_layout_rejects_fictional_booking_link(self):
  label,url=diagnostic_cta("services","pt-br","DX-550E8400",{})
  self.assertNotIn("agendar",url.lower())
  self.assertTrue(url.startswith("https://wa.me/"))
 def test_recipient_footer_localization_and_very_long_email(self):
  from diagnostics_engine import I18N
  long_email=("a"*90)+"@"+("example"*12)+".invalid"
  for locale in ("pt-br","en","es"):
   self.assertIn("© UpexFlow",I18N[locale]["footer"])
   self.assertTrue(I18N[locale]["recipient"])
   pdf=build_pdf(ID,"systems",locale,DIAG,answers=ANS,
      contact_name="Cliente de Teste",contact_email=long_email)
   self.assertTrue(pdf.startswith(b"%PDF-"))
 def test_fixed_front_name_registry(self):
  self.assertEqual(len(FRONT_NAMES["pt-br"]),6)
if __name__=="__main__":unittest.main()
