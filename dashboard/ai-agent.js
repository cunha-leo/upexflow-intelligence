(()=>{
"use strict";
const $=id=>document.getElementById(id);
const labels={credential_missing:"Credencial não configurada",vault_unavailable:"Cofre não montado ou sem permissão segura",authorization_failed:"Autorização recusada",rate_or_quota_limited:"Limite ou cota do provedor",billing_required:"Cobrança pendente",provider_http_error:"Erro do provedor",provider_unavailable:"Provedor indisponível",model_not_in_catalog:"Modelo não está no catálogo atual",busy:"Outra análise está em andamento",rate_limited:"Aguarde alguns segundos",no_text_returned:"O modelo não retornou texto",invalid_request:"Recorte ou dados inválidos",unavailable:"Serviço indisponível"};
let status=null,history=[],pending=false,selectedProvider=null,modelsSeq=0;
const stateLabel=s=>labels[s]||"Não foi possível concluir";
function refreshSend(){$("ai-send").disabled=pending||!$("ai-consent").checked||!$("ai-model").value||selectedProvider!==$("ai-provider").value;}
function renderStatus(){
 $("ai-vault-state").textContent=status?.vault_ready?"Cofre dedicado · acesso privado":"Cofre ainda não montado ou indisponível";
 $("ai-key-save").disabled=!status?.vault_ready;
 const node=$("ai-provider-status");node.replaceChildren();
 for(const p of status?.providers||[]){const row=document.createElement("div");row.textContent=p.label+" · "+(p.configured?"Chave cadastrada":"Não configurada");node.append(row)}
}
async function getStatus(){
 try{const r=await fetch("/api/ai-status",{cache:"no-store"});if(!r.ok)throw Error();status=await r.json()}
 catch(_){status=null}renderStatus()
}
async function catalog(p,force=false){const q=new URLSearchParams({provider:p,refresh:force?"1":"0"});const r=await fetch("/api/ai-models?"+q,{cache:"no-store"});if(!r.ok)throw Error();return await r.json()}
function showModels(d){
 const box=$("ai-model-list");box.replaceChildren();
 if(d.state!=="ok")return;
 const p=document.createElement("p");p.textContent=d.models.length+(d.modality==="audio"?" modelos de áudio":" candidatos textuais")+" · "+d.catalog_count+" entradas retornadas"+(d.catalog_complete?"":" · catálogo parcial")+(d.catalog_source==="public_catalog_after_authentication"?" · catálogo público, chave autenticada":"");box.append(p);
 const details=document.createElement("details"),summary=document.createElement("summary");summary.textContent="Ver modelos disponíveis";details.append(summary);
 const list=document.createElement("ul");for(const m of d.models){const item=document.createElement("li");item.textContent=m;list.append(item)}details.append(list);box.append(details);
}
async function loadModels(){
 const seq=++modelsSeq,p=$("ai-provider").value;
 selectedProvider=null;$("ai-model").replaceChildren(new Option("Consultando…",""));$("ai-model").disabled=true;$("ai-load-models").disabled=true;refreshSend();
 try{const d=await catalog(p);if(seq!==modelsSeq||p!==$("ai-provider").value)return;
  if(d.state!=="ok"){$("ai-copilot-status").textContent=stateLabel(d.state);return}
  $("ai-model").replaceChildren(new Option("Selecione o modelo",""),...d.models.map(m=>new Option(m,m)));
  if(d.recommended)$("ai-model").value=d.recommended;
  $("ai-model").disabled=!d.models.length;selectedProvider=p;
  $("ai-copilot-status").textContent=d.models.length+" candidatos textuais · consulta manual";
 }catch(_){if(seq===modelsSeq)$("ai-copilot-status").textContent="Catálogo indisponível"}
 finally{if(seq===modelsSeq){$("ai-load-models").disabled=false;refreshSend()}}
}
$("ai-provider").addEventListener("change",loadModels);$("ai-load-models").addEventListener("click",loadModels);$("ai-model").addEventListener("change",refreshSend);$("ai-consent").addEventListener("change",refreshSend);
function settingsModality(){const audio=["elevenlabs","deepgram"].includes($("ai-settings-provider").value);$("ai-settings-modality").textContent=audio?"Voz e áudio · validação de chave e catálogo; geração e transcrição ainda não habilitadas.":"Modelos de texto · análise contextual.";$("ai-model-list").replaceChildren();$("ai-settings-feedback").textContent="";}
$("ai-settings-provider").addEventListener("change",settingsModality);
$("ai-key-form").addEventListener("submit",async e=>{
 e.preventDefault();const b=$("ai-key-save"),p=$("ai-settings-provider").value;if(b.disabled)return;
 b.disabled=true;$("ai-settings-feedback").textContent="Validando acesso de leitura…";
 let key=$("ai-key").value;$("ai-key").value="";
 try{
  const r=await fetch("/api/ai-credential",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({provider:p,key})});key="";
  const d=await r.json();if(!r.ok||d.state!=="saved"){$("ai-settings-feedback").textContent=stateLabel(d.state);return}
  $("ai-settings-feedback").textContent="Chave validada e armazenada; nenhum valor será exibido.";showModels(d.catalog);await getStatus();if($("ai-provider").value===p)await loadModels()
 }catch(_){$("ai-settings-feedback").textContent="Não foi possível confirmar o cadastro"}
 finally{key="";b.disabled=!status?.vault_ready}
});
$("ai-catalog-test").addEventListener("click",async()=>{
 $("ai-catalog-test").disabled=true;$("ai-settings-feedback").textContent="Consultando catálogo…";
 try{const d=await catalog($("ai-settings-provider").value,true);$("ai-settings-feedback").textContent=d.state==="ok"?"Credencial e catálogo consultados; nenhuma geração realizada.":stateLabel(d.state);showModels(d)}
 catch(_){$("ai-settings-feedback").textContent="Catálogo indisponível"}finally{$("ai-catalog-test").disabled=false}
});
// R5-D (progressive enhancement): speech is opt-in, browser-owned and makes no paid voice API call.
const browserSpeechSupported=typeof window.speechSynthesis!=="undefined"&&typeof window.SpeechSynthesisUtterance==="function";
let activeUtterance=null,activeReadButton=null;
function stopReading(){
 if(!browserSpeechSupported)return;
 const button=activeReadButton;
 activeUtterance=null;activeReadButton=null;
 window.speechSynthesis.cancel();
 if(button?.isConnected){button.textContent="Ouvir resposta";button.setAttribute("aria-pressed","false")}
}
function readAloud(text,button){
 if(!browserSpeechSupported)return;
 if(activeReadButton===button){stopReading();return}
 stopReading();
 const utterance=new window.SpeechSynthesisUtterance(text);
 utterance.lang="pt-BR";utterance.rate=1;
 const voices=window.speechSynthesis.getVoices();
 utterance.voice=voices.find(v=>v.lang?.toLowerCase()==="pt-br")||voices.find(v=>v.lang?.toLowerCase().startsWith("pt"))||null;
 activeUtterance=utterance;activeReadButton=button;
 button.textContent="Parar leitura";button.setAttribute("aria-pressed","true");
 utterance.onend=()=>{if(activeUtterance===utterance)stopReading()};
 utterance.onerror=()=>{if(activeUtterance===utterance){stopReading();$("ai-copilot-status").textContent="Não foi possível reproduzir esta voz no navegador"}};
 try{window.speechSynthesis.speak(utterance)}
 catch(_){stopReading();$("ai-copilot-status").textContent="Síntese de voz indisponível no navegador"}
}
function message(role,text,meta=""){
 const node=document.createElement("article");node.className="ai-message "+role;
 const label=document.createElement("small");label.textContent=role==="user"?"Você":meta||"Agente";
 const p=document.createElement("p");p.textContent=text;node.append(label,p);
 if(role==="assistant"&&browserSpeechSupported){
  const button=document.createElement("button");button.type="button";button.className="outline-button ai-read-aloud";
  button.textContent="Ouvir resposta";button.setAttribute("aria-label","Ouvir resposta usando a voz do navegador");
  button.setAttribute("aria-pressed","false");
  button.addEventListener("click",()=>readAloud(text,button));node.append(button);
 }
 $("ai-conversation").append(node);node.scrollIntoView({block:"nearest"});
}
$("ai-clear").addEventListener("click",()=>{if(!pending){stopReading();history=[];$("ai-conversation").replaceChildren();$("ai-copilot-status").textContent="Conversa local limpa"}});
$("ai-send").addEventListener("click",async()=>{
 if(pending||!$("ai-consent").checked||!$("ai-model").value)return;
 const question=$("copilot-question").value.trim();if(!question){$("ai-copilot-status").textContent="Escreva uma pergunta";return}
 const context=window.intelligenceCopilotContext?.();if(!context)return;
 const provider=$("ai-provider").value,model=$("ai-model").value;
 if(selectedProvider!==provider)return;
 const previous=history.slice(-4).map(x=>({role:x.role,text:x.text.slice(0,2000)}));
 pending=true;$("ai-consent").checked=false;$("ai-clear").disabled=true;refreshSend();$("ai-copilot-status").textContent="Consultando "+model+"…";
 try{
  const r=await fetch("/api/ai-ask",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({provider,model,question,context,history:previous,consent:true})});
  const d=await r.json();if(!r.ok||d.state!=="ok"){$("ai-copilot-status").textContent=stateLabel(d.state);return}
  message("user",question);message("assistant",d.answer,d.provider+" · "+d.model);
  history.push({role:"user",text:question},{role:"assistant",text:d.answer});history=history.slice(-4);
  $("copilot-question").value="";$("ai-copilot-status").textContent="Análise concluída"+(Object.keys(d.usage||{}).length?" · uso: "+Object.entries(d.usage).map(([k,v])=>k+" "+v).join(" · "):"");
 }catch(_){$("ai-copilot-status").textContent="Consulta não confirmada; verifique o provedor antes de repetir"}
 finally{pending=false;$("ai-clear").disabled=false;refreshSend()}
});
$("copilot-close").addEventListener("click",stopReading);
window.addEventListener("pagehide",stopReading);
window.addEventListener("hashchange",()=>{if(location.hash==="#agent")getStatus()});if(location.hash==="#agent")getStatus();
refreshSend();
})();
