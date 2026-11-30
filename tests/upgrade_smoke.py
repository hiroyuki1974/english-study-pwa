from pathlib import Path
import os,json,shutil,subprocess,tempfile,threading,hashlib,zipfile,base64
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

# Reuse original synthetic fixture definition only; do not execute published site tests.
src=Path("tests/browser_smoke.py").read_text()
prefix=src.split('url="https://hiroyuki1974.github.io/english-study-pwa/"',1)[0]
assert 'def make_book(id):' in prefix and 'with sync_playwright() as p:' not in prefix
scope={};exec(compile(prefix,"fixture_definition","exec"),scope)
a=scope["make_book"]("Synthetic-A")
b=scope["make_book"]("Synthetic-B")
with tempfile.TemporaryDirectory() as td:
    root=Path(td);live=root/"live";live.mkdir()
    old_zip=base64.b64decode("".join(p.read_text() for p in sorted(Path("release-parts").glob("part-*.b64"))),validate=True)
    assert hashlib.sha256(old_zip).hexdigest()=="0b6aa4f569e8c4bb2dc3913069bd18bca87ab7b661d01419fedf6cd83c78873c"
    import io
    with zipfile.ZipFile(io.BytesIO(old_zip)) as z:z.extractall(live)
    assert (live/"index.html").exists()
    new=Path("/tmp/qa/site")
    assert "v1.0" in (new/"index.html").read_text()
    class Handler(SimpleHTTPRequestHandler):
        def end_headers(self):
            self.send_header("Cache-Control","no-store")
            super().end_headers()
        def log_message(self,*args):pass
    server=ThreadingHTTPServer(("127.0.0.1",8768),partial(Handler,directory=str(live)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    def publish(broken=False):
        for f in new.iterdir():
            if f.is_file() and f.name!="sw.js":
                dest=live/f.name;tmp=live/(f.name+".tmp")
                shutil.copyfile(f,tmp);os.replace(tmp,dest)
        if broken:
            # Corrupt a shell file after copying; old cache must survive failed install.
            (live/"index.html").write_text("intentionally broken synthetic update",encoding="utf-8")
        shutil.copyfile(new/"sw.js",live/"sw.js.tmp");os.replace(live/"sw.js.tmp",live/"sw.js")
    try:
      with sync_playwright() as p:
        browser=getattr(p,os.environ.get("BROWSER","chromium")).launch()
        ctx=browser.new_context(viewport={"width":390,"height":844})
        q=ctx.new_page();q.set_default_timeout(30000);errors=[];q.on("pageerror",lambda e:errors.append(str(e)))
        q.goto("http://127.0.0.1:8768/")
        q.wait_for_function("navigator.serviceWorker.controller !== null")
        assert "v0.7" in q.locator("h1").inner_text()
        for path in [a,b]:
            q.locator("#registration").evaluate("(e)=>e.open=true")
            q.locator("#status").evaluate("(e)=>e.textContent=''")
            q.locator("#file").set_input_files(path);q.locator("#import").click()
            q.wait_for_function("document.querySelector('#status').textContent==='処理完了'")
        def reader():
            q.locator("article").filter(has_text="Synthetic-A").locator("a").click()
            q.wait_for_function("document.querySelector('#bookTitle')?.textContent==='Synthetic-A'")
            q.locator("#textBtn").click()
            q.get_by_text("This is an original test sentence.").first.wait_for()
            q.wait_for_function("document.querySelector('#player').getAttribute('src')?.startsWith('blob:')")
        def shelf():
            q.locator("a").filter(has_text="本棚").click();q.wait_for_selector("article")
        reader();q.locator("#bookmarkBtn").click();key="english-platform-unified-Synthetic-A"
        saved=q.evaluate("(k)=>localStorage.getItem(k)",key);assert saved
        shelf();q.locator("#settings").evaluate("(e)=>e.open=true");q.locator("#limit").fill("4");q.locator("#save").click()
        q.wait_for_function("document.querySelector('#summary').textContent.startsWith('2 / 4冊')")
        old_cache=q.evaluate("async()=> (await caches.keys()).find(k=>k.startsWith('english-pwa-v07-'))")
        assert old_cache
        # Capture the worker that is actually installing, including a rapid failure.
        def update():
            return q.evaluate("""async()=>{const r=await navigator.serviceWorker.getRegistration();
              return await new Promise((resolve,reject)=>{let watched=false;const timer=setTimeout(()=>reject(Error('worker update timeout')),45000);
              const watch=()=>{const w=r.installing;if(!w||watched)return;watched=true;const state=()=>{if(['activated','redundant'].includes(w.state)){clearTimeout(timer);resolve(w.state)}};w.addEventListener('statechange',state);state()};
              r.addEventListener('updatefound',watch);r.update().then(watch).catch(e=>{clearTimeout(timer);reject(e)})})}""")
        publish(True);assert update()=="redundant"
        ctx.set_offline(True);q.reload();q.wait_for_selector("article")
        assert "v0.7" in q.locator("h1").inner_text() and q.locator("article").count()==2
        assert q.evaluate("(k)=>localStorage.getItem(k)",key)==saved
        assert q.evaluate("async(k)=>(await caches.keys()).includes(k)",old_cache)
        reader();q.locator("#play").click();q.wait_for_function("!document.querySelector('#player').paused && document.querySelector('#player').currentTime>.1")
        shelf()
        print("PASS failed update keeps v0.7 offline books, audio, progress and cache",flush=True)
        ctx.set_offline(False);publish(False);assert update()=="activated"
        q.reload();q.wait_for_selector("article");assert "v1.0" in q.locator("h1").inner_text()
        assert q.locator("article").count()==2 and "2 / 4冊" in q.locator("#summary").inner_text()
        assert q.evaluate("(k)=>localStorage.getItem(k)",key)==saved
        ctx.set_offline(True);q.reload();q.wait_for_selector("article")
        reader();q.locator("#play").click();q.wait_for_function("!document.querySelector('#player').paused && document.querySelector('#player').currentTime>.1")
        q.locator("#paperBtn").click();q.wait_for_function("[...document.querySelectorAll('img.paper-image')].some(i=>i.complete&&i.naturalWidth>0)")
        assert not errors,errors
        print("PASS v0.7 -> v1.0 upgrade keeps two existing books, settings, study record and offline media",flush=True)
        browser.close()
    finally:
        server.shutdown()
