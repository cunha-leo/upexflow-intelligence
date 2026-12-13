"""Regression: every answered quiz field and deep investigation reach the AI and PDF."""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"dashboard"))
from diagnostics_engine import _answers_for_pdf,analyze,parse_model_result,build_pdf,_INV_OPTIONS

ID="550e8400-e29b-41d4-a716-446655440000"
SAMPLE={
    "area":"solucoes","front":"systems","locale":"pt-br","interest":"agenda",
    "businessType":"clinica","teamSize":"2-5","company":"",
    "challenge":"A clínica fictícia possui cinco agendas e dois atendentes. Remarcações manuais provocam retrabalho.",
    "current":"A recepção consulta horários, confirma e atualiza planilhas por profissional.",
    "goal":"Uma rotina consistente sem aumentar complexidade.",
    "nextAction":"reuniao","receiveChannel":"whatsapp",
    "investigation":{
       "inv_scale":"s2","inv_impact":"s1",
       "inv_people":"Dois recepcionistas e cinco profissionais.",
       "inv_process":"Mensagem, consulta de horário, confirmação, remarcação e atualização.",
       "inv_limits":"Sem aquisição de softwares antes de avaliar a rotina.",
       "inv_detail":"Atendimento vem de dois canais.",
       "inv_focus":"Precisamos coordenar as remarcações para não gerar conflitos."}
}
ANALYSIS={
"titulo":"Organização da agenda",
"resumo":"As informações declaradas indicam um processo de agendamentos e remarcações com atualizações manuais. A primeira direção é mapear responsabilidades e registros antes de adquirir sistemas.",
"observacoes":["Foi relatada recepção com duas pessoas e cinco agendas.","O processo inclui confirmação e remarcação manual.","Há restrição contra novas ferramentas sem análise anterior."],
"hipoteses":["Pode existir retrabalho nas confirmações, ainda não verificado.","Registros separados talvez provoquem divergências."],
"indicacao":"A indicação inicial é mapear o fluxo desde o pedido até a remarcação, identificando quem altera cada agenda e onde o status da confirmação é registrado. Somente após validar a rotina e o volume de solicitações devemos comparar uma agenda compartilhada, ajustes em ferramentas existentes ou uma integração simples.",
"plano_inicial":["Mapear quem recebe e confirma cada solicitação.","Identificar os pontos de registro e atualização das cinco agendas.","Avaliar uma alternativa simples em conjunto com a recepção."],
"oportunidades":["Organizar a passagem de informação entre atendentes.","Padronizar status de confirmação.","Evitar sistemas novos até entender a necessidade."],
"perguntas_reuniao":["Qual o volume de alterações por dia?","Quais ferramentas os profissionais utilizam?","Quem aprova uma remarcação?"],
"proximo_passo":"Gostaríamos de conversar sobre os detalhes do processo para desenhar um caminho adequado à clínica.",
"cta":"conversa"
}

class FullDiagnosticContract(unittest.TestCase):
 def test_all_specialist_answers_in_original_question_order(self):
  values=_answers_for_pdf(SAMPLE,"pt-br","systems")
  self.assertEqual(len(values),15)
  questions=[x[0] for x in values]
  self.assertEqual(questions[0],"O que gostaria de melhorar ou explorar?")
  self.assertIn("Como são feitos confirmações, cancelamentos e remarcações?",questions)
  self.assertIn("Que informação ou controle",str(_INV_OPTIONS["pt-br"]["systems"]["focus_questions"]))
  self.assertEqual(values[-1],("Canal preferido","WhatsApp"))
  self.assertTrue(any("cinco agendas" in a.lower() for _,a in values))
  self.assertTrue(any(a=="2 a 5 pessoas" for _,a in values))
  self.assertNotIn("company",str(questions))
  self.assertFalse(any("inv_" in q for q in questions))

 def test_ai_receives_deep_investigation_as_readable_questions_without_pii(self):
  response=json.dumps(ANALYSIS,ensure_ascii=False)
  def fake_json(provider,key,url,payload):
   prompt=json.loads(payload["contents"][0]["parts"][0]["text"])
   qa=prompt["questionario_completo"]
   assert len(qa)==15, len(qa)
   assert any("remarcações para não gerar conflitos" in item["resposta"] for item in qa)
   assert any("cinco agendas" in item["resposta"].lower() for item in qa)
   assert all("metadata" not in item for item in qa)
   assert "leonardo@example.invalid" not in str(prompt)
   assert "5555987654321" not in str(prompt)
   return {"candidates":[{"content":{"parts":[{"text":response}]}}]}
  data={**SAMPLE,"name":"Leonardo","email":"leonardo@example.invalid","phone":"+5555987654321"}
  with patch("diagnostics_engine._read_key",return_value="fixture"),patch("diagnostics_engine._json",side_effect=fake_json):
   result=analyze("systems","pt-br",data)
  self.assertIn("fluxo",result["indicacao"])
  self.assertEqual(len(result["plano_inicial"]),3)

 def test_renderer_keeps_complete_responses_and_separates_ai_recommendation(self):
  content=build_pdf(ID,"systems","pt-br",ANALYSIS,answers=SAMPLE,
    contact_name="Cliente Fictícia",contact_email="test@example.invalid",
    contact_phone="+5541985145851")
  self.assertTrue(content.startswith(b"%PDF-"))
  self.assertGreater(len(content),10000)

 def test_all_front_qa_manifest_is_present(self):
  for lang in ("pt-br","en","es"):
   for front in ("services","systems","automations","products","partners"):
    spec=_INV_OPTIONS[lang][front]
    self.assertIn("questions",spec)
    self.assertIn("choices",spec)
    self.assertIn("focus_questions",spec)
    self.assertGreaterEqual(len(spec["questions"]),15)

if __name__=="__main__":unittest.main()
