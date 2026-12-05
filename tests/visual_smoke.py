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
                assert page.locator(".side-nav a:visible").count()==5,name+" navigation missing"
                assert not errors,errors
                page.screenshot(path=str(out/(name+".png")),full_page=True)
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
