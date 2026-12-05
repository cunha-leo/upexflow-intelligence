"""Browser QA with synthetic fixtures only; never connects to production."""
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit, parse_qs
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
T03="mapa_criterio_t03_202612"
T02="mapa_criterio_v2_202612"
STAMP="2026-12-05T03:15:00+00:00"

def fixture(route, fail_scope=False, fail_meta=False):
    path=urlsplit(route.request.url)
    q=parse_qs(path.query)
    key=q.get("campaign",[T03])[0]
    if path.path=="/api/overview":
        route.fulfill(json={"generated_at":STAMP,"landing":{"check_state":"pending"},"analytics":{},"hotmart":{},"errors":[],"meta":{"available":False}})
    elif path.path=="/api/meta-live":
        if fail_meta:
            route.fulfill(status=503,json={"error":"synthetic failure"})
            return
        is3=key==T03
        ids=["120252999997120503","120253000388110503"] if is3 else ["120252960922250503","120252961125870503","120252961225530503","120252961190100503"]
        amounts=[6210,2270] if is3 else [120,130,140,150]
        rows=[{"ad_id":aid,"name":"T03 · Sofia / Skyo" if is3 else "T02 · V2-C / G / H / I","code":"V2","group":"Alcance" if is3 else "Vendas T02","status":"unknown","impressions":imp,"link_clicks":10,"reach":imp-10,"spend":3.0,"ctr":1000/imp,"cpc":.3} for aid,imp in zip(ids,amounts)]
        total=sum(amounts)
        route.fulfill(json={"available":True,"source_mode":"meta_api","granularity":"ads","campaign":key,"campaign_id":"120252999997100503" if is3 else "120252956562240503","source_modified_at":STAMP,"range_text":"04/12/2026 a 05/12/2026","rows":rows,"summary":{"impressions":total,"link_clicks":10*len(ids),"spend":3*len(ids)},"campaign_reach":total-20,"daily_impressions":[{"date":"2026-12-04","impressions":total-100},{"date":"2026-12-05","impressions":100}]})
    elif path.path=="/api/ai-status":
        route.fulfill(json={"state":"ok","vault_ready":True,"providers":[{"id":"gemini","label":"Google Gemini","configured":True}]})
    elif path.path=="/api/ai-models":
        route.fulfill(json={"state":"ok","provider":"gemini","models":["gemini-3.1-flash-lite"],"catalog_count":1,"recommended":"gemini-3.1-flash-lite"})
    elif path.path=="/api/ai-ask":
        route.fulfill(json={"state":"ok","provider":"gemini","model":"gemini-3.1-flash-lite","answer":"Resposta sintética de QA.","usage":{}})
    elif path.path=="/api/product-context":
        route.fulfill(json={"state":"ok","product_key":"mapa","selected_campaign":key,"generated_at":"2026-12-05T18:00:00Z","campaign_history":[],"journal":{"entries":[]}})
    elif path.path=="/api/experiment-journal":
        route.fulfill(json={"state":"ok","product_key":"mapa","total":0,"rows":[]})
    elif path.path=="/api/creative-library":
        route.fulfill(json={"state":"ok","product_key":"mapa","campaign":key,"metric_period":"04/12/2026 a 05/12/2026","rows":[{"ad_id":"120252999997120503","name":"Sofia teste","format":None,"thumbnail_available":False,"metrics":{"impressions":100,"ctr":2,"link_clicks":2,"cpc":1}}]})
    elif path.path=="/api/creative-preview":
        route.fulfill(json={"state":"unavailable"})
    elif path.path=="/api/campaign-lab":
        days=int(q.get("days",["1"])[0])
        campaigns=[]
        for key,group,start,imp in [(T02,"Vendas T02","2026-12-03",540),(T03,"Alcance","2026-12-04",8480)]:
            config={"id":"123","name":group,"objective":"OUTCOME_SALES" if key==T02 else "OUTCOME_AWARENESS","buying_type":"AUCTION","account":{"currency":"BRL","timezone_name":"America/Sao_Paulo"},"adsets":[{"id":"12","name":"Conjunto teste","daily_budget":"4000","targeting":{"age_min":18,"age_max":45,"publisher_platforms":["facebook","instagram"]}}]}
            metrics={"impressions":imp,"reach":imp-20,"clicks":10,"ctr":1.2,"spend":40,"currency":"BRL","cpc":4,"cpm":10}
            campaigns.append({"key":key,"label":group,"observed_at":STAMP,"configuration":config,"period":{"since":start,"until":start,"days":days,"timezone":"America/Sao_Paulo","timezone_verified":True},"performance":{"state":"ok","rows":[metrics]},"adset_performance":{"state":"ok","rows":[{**metrics,"adset_id":"12"}]},"history":{"state":"saved","revisions":[],"reports":[],"report_count":0}})
        route.fulfill(json={"state":"ok","product_key":"mapa","campaigns":campaigns,"warning":"Configuração observada; dados sintéticos."})
    elif path.path=="/api/campaign-lab-breakdown":
        route.fulfill(json={"state":"ok","product_key":"mapa","campaign":key,"dimension":q.get("dimension",["age_gender"])[0],"period":{"since":"2026-12-04","until":"2026-12-04","timezone":"America/Sao_Paulo","timezone_verified":True},"rows":[{"segment":{"age":"25-34","gender":"female"},"impressions":30,"reach":29,"clicks":1,"spend":1,"currency":"BRL","ctr":3.33,"cpc":1,"cpm":33.33}]})
    elif path.path=="/api/campaign-scope":
        if fail_scope:
            route.fulfill(status=503,json={"error":"synthetic failure"})
            return
        visits=102 if key==T03 else 22
        summary=dict(visits=visits,engaged_10=8,engaged_30=4,scroll_25=7,scroll_50=5,scroll_75=3,scroll_90=2,scroll_100=1,checkout_click=2,app_interest_click=1,quick_exit_observed=0)
        route.fulfill(json={"scope":"exact_campaign","campaign":key,"since":q["since"][0],"window_days":int(q["days"][0]),"complete_aggregates":True,"generated_at":STAMP,"summary":summary,"by_source":[],"by_version":[],"event_breakdown":[],"recent_visits":[],"visit_events":[],"hotmart_analytics_events":[]})
    else:
        route.fulfill(status=404,json={"error":"Unexpected fixture URL"})

def main():
    out=ROOT/"qa-r2"
    out.mkdir(exist_ok=True)
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(ROOT/"dashboard")))
    Thread(target=server.serve_forever,daemon=True).start()
    url="http://127.0.0.1:"+str(server.server_port)
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch()
            for name,width,height in [("desktop",1440,900),("tablet",820,1180),("mobile",390,844)]:
                page=browser.new_page(viewport={"width":width,"height":height},locale="pt-BR")
                errors=[]
                page.on("pageerror",lambda error:errors.append(str(error)))
                page.route("**/api/**",lambda route:fixture(route))
                page.goto(url)
                expect(page.locator("#ad-impressions")).to_have_text("8.480",timeout=12000)
                print(name, "scope:", page.locator("#scope-state").inner_text(), "page errors:", errors, flush=True)
                page.screenshot(path=str(out/(name+"-first.png")),full_page=True)
                expect(page.locator("#lp-visits")).to_have_text("102",timeout=12000)
                expect(page.locator("#ad-reach")).to_have_text("8.460")
                expect(page.locator("#daily-chart svg")).to_be_visible()
                expect(page.locator("#acquisition-funnel .acq-row")).to_have_count(4)
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),name+" overflow"
                assert page.locator(".side-nav a:visible").count()==9,name+" navigation missing"
                assert not errors,errors
                expect(page.locator("#campaign-lab")).to_be_hidden()
                page.locator("#module-shelf a[href=\"#campaign-lab\"]").click()
                expect(page.locator("#campaign-lab")).to_be_visible()
                expect(page.locator("#overview")).to_be_hidden()
                page.locator("#lab-refresh").click()
                expect(page.locator("#lab-configs .lab-card")).to_have_count(2)
                expect(page.locator("#lab-configs")).to_contain_text("AUCTION")
                expect(page.locator("#lab-configs")).to_contain_text("18 – 45")
                expect(page.locator("#lab-comparison")).to_contain_text("8.480")
                expect(page.locator("#lab-visuals .lab-chart")).to_have_count(6)
                page.locator("#lab-breakdown").click()
                expect(page.locator("#lab-segments")).to_contain_text("25-34")
                page.locator("#lab-cross").click()
                expect(page.locator("#lab-cross-chart .lab-chart")).to_have_count(1)
                expect(page.locator("#lab-cross-chart")).to_contain_text("25-34")
                page.locator("#lab-metric").select_option("ctr")
                expect(page.locator("#lab-cross-chart h3")).to_contain_text("CTR")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"),name+" Lab overflow"
                assert not errors,errors
                page.screenshot(path=str(out/(name+".png")),full_page=True)
                page.locator("[data-context-chart=\"lab-cross-chart\"]").click()
                expect(page.locator("#copilot-panel")).to_be_visible()
                expect(page.locator("#copilot-context")).to_contain_text("Campaign Lab")
                expect(page.locator("#copilot-context")).to_contain_text("Cruzamento por segmento")
                page.screenshot(path=str(out/(name+"-copilot.png")))
                page.locator("#copilot-close").click()
                page.locator("[data-context-chart=\"lab-metric:ctr\"]").click()
                expect(page.locator("#copilot-context")).to_contain_text("CTR do link")
                page.locator("#copilot-question").fill("Analise o gráfico")
                page.locator("#copilot-copy").click()
                expect(page.locator("#copilot-feedback")).not_to_have_text("")
                page.locator("#copilot-mode").select_option("product")
                page.locator("#copilot-load-product").click()
                expect(page.locator("#copilot-context")).to_contain_text("Contexto carregado")
                page.locator("#ai-load-models").click()
                expect(page.locator("#ai-model")).to_have_value("gemini-3.1-flash-lite")
                page.locator("#ai-consent").check()
                page.locator("#ai-send").click()
                expect(page.locator("#ai-conversation")).to_contain_text("Resposta sintética de QA.")
                expect(page.locator("#ai-consent")).not_to_be_checked()
                page.locator("#copilot-close").click()
                page.locator(".side-nav a[href=\"#agent\"]").click()
                page.locator("#ai-settings-provider").select_option("elevenlabs")
                expect(page.locator("#ai-settings-modality")).to_contain_text("Voz e áudio")
                page.locator("#ai-settings-provider").select_option("deepgram")
                expect(page.locator("#ai-settings-modality")).to_contain_text("Voz e áudio")
                assert page.locator("#ai-provider option[value=\"deepgram\"]").count()==0
                page.locator(".side-nav a[href=\"#overview\"]").click()
                page.locator("#copilot-launch").click()
                page.locator("#copilot-close").click()
                page.locator(".side-nav a[href=\"#overview\"]").click()
                expect(page.locator("#overview")).to_be_visible()
                expect(page.locator("#campaign-lab")).to_be_hidden()
                page.locator(".side-nav a[href=\"#creatives\"]").click()
                expect(page.locator(".creative-card")).to_have_count(1)
                expect(page.locator(".creative-card")).to_contain_text("Sofia teste")
                page.locator("[data-preview-ad]").click()
                expect(page.locator("#creative-preview-state")).to_contain_text("indisponível")
                page.locator("#creative-preview-close").click()
                page.locator(".side-nav a[href=\"#journal\"]").click()
                expect(page.locator("#journal-list")).to_contain_text("Nenhum registro")
                page.locator("#journal-form-box summary").click()
                expect(page.locator("#journal-title")).to_be_visible()
                page.locator(".side-nav a[href=\"#overview\"]").click()
                page.locator("#campaign-scope").select_option(T02)
                expect(page.locator("#ad-impressions")).to_have_text("540")
                expect(page.locator("#lp-visits")).to_have_text("22")
                assert not errors,errors
                page.close()
            for fail_scope,fail_meta in [(True,False),(False,True)]:
                page=browser.new_page()
                page.route("**/api/**",lambda route:fixture(route,fail_scope=fail_scope,fail_meta=fail_meta))
                page.goto(url)
                if fail_scope:
                    expect(page.locator("#ad-impressions")).to_have_text("8.480",timeout=12000)
                    expect(page.locator("#lp-visits")).to_have_text("—")
                    expect(page.locator("#scope-state")).to_contain_text("indisponível")
                else:
                    expect(page.locator("#lp-visits")).to_have_text("102",timeout=12000)
                    expect(page.locator("#ad-impressions")).to_have_text("N/D")
                page.close()
            browser.close()
        print("R2 visual smoke passed: desktop/tablet/mobile, campaign isolation and partial-source failure")
    finally:
        server.shutdown()
        server.server_close()

if __name__=="__main__":
    main()
