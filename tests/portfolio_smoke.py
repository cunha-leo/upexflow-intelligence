"""Responsive smoke for the canonical portfolio view; no production/API secrets."""
from pathlib import Path
import subprocess
import sys
import time
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
PORT=18768
command=[sys.executable,"-u","-c",
 "import sys;sys.path.insert(0,'dashboard');"
 "from server import Server;"
 "from http.server import ThreadingHTTPServer;"
 "ThreadingHTTPServer(('127.0.0.1',18768),Server).serve_forever()"]
proc=subprocess.Popen(command,cwd=ROOT,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
try:
    for _ in range(100):
        if proc.poll() is not None:
            raise RuntimeError("Portfolio test server exited: "+str(proc.stderr.read()[:500]))
        try:
            with urlopen(f"http://127.0.0.1:{PORT}/healthz",timeout=1) as response:
                if response.status==200:break
        except Exception:
            time.sleep(.1)
    else:
        raise RuntimeError("Portfolio test server not ready")
    with sync_playwright() as p:
        browser=p.chromium.launch()
        for width,height in ((375,810),(1366,900)):
            page=browser.new_page(viewport={"width":width,"height":height})
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{PORT}/portfolio.html",wait_until="domcontentloaded")
            page.wait_for_function("document.querySelector('#product').options.length===3",timeout=12000)
            assert page.locator("#product-title").inner_text()=="Portfólio Leonardo Cunha"
            assert page.locator("#product").input_value()==""
            assert page.locator("#campaign").is_disabled()
            assert "PressOpen | Pixel" in page.locator("#portfolio-meta").inner_text()
            page.select_option("#product","travessas-que-encantam")
            page.wait_for_function("document.querySelector('#campaign').options.length>=2",timeout=12000)
            assert "Travessas" in page.locator("#product-context").inner_text()
            assert page.locator("#campaign").input_value()=="120252974321800548"
            assert "T03" in page.locator("#campaign-stamp").inner_text()
            page.select_option("#portfolio","1626300369207995")
            page.wait_for_function("document.querySelector('#product-title').textContent==='Portfólio UpexFlow'",timeout=12000)
            assert page.locator("#product").input_value()==""
            assert page.locator("#campaign").is_disabled()
            assert [x.get_attribute("value") for x in page.locator("#product option").all()]==["","mapa"]
            assert "PressOpen" not in page.locator("#portfolio-meta").inner_text()
            assert not errors,errors
            path=ROOT/"qa-r2"/f"portfolio-{width}.png"
            path.parent.mkdir(exist_ok=True,parents=True)
            page.screenshot(path=str(path),full_page=False)
            print("PORTFOLIO_SMOKE_OK",width,height)
            page.close()
        browser.close()
finally:
    proc.terminate()
    try:proc.wait(timeout=3)
    except subprocess.TimeoutExpired:proc.kill()
