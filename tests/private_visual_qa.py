"""Local-only actual-book screen capture for the English study PWA.
Never submit private books or generated images to GitHub Actions.
Requires Python 3.10+, playwright and an installed Chromium or WebKit.
Example: python private_visual_qa.py --site app.zip --books /path/to/private/books --out /path/to/private/qa
A capture is not an eye-inspection approval.
"""
import argparse, hashlib, json, re, struct, tempfile, threading, zipfile
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright

ALLOWED={".nojekyll","app.mjs","apple-touch-icon.png","backup.mjs","db.mjs","duo-reader.html","duo-reader.mjs","icon-192.png","icon-512.png","icon.svg","index.html","manifest.json","package.mjs","policy.mjs","reader.html","release-manifest.json","sw.js"}

def groups(root):
    found={}
    for p in root.rglob("*"):
        if not p.is_file():continue
        if p.name.lower().endswith(".epbook"):found.setdefault(p.resolve(),[]).append((0,p.resolve()))
        else:
            m=re.fullmatch(r"(.+\.epbook)\.part([0-9]{2,6})",p.name,re.I)
            if m:found.setdefault((p.parent/m[1]).resolve(),[]).append((int(m[2]),p.resolve()))
    for key,parts in sorted(found.items(),key=lambda x:str(x[0])):
        parts.sort();nums=[n for n,_ in parts]
        if nums!=[0] and nums!=list(range(1,len(nums)+1)):raise ValueError(f"Missing, duplicate or mixed parts: {key.name}")
        if nums!=[0] and len(nums)<2:raise ValueError(f"Missing parts: {key.name}")
        yield key.name,[p for _,p in parts]

def manifest(paths):
    # The first transport part contains the complete header for the current packages.
    with paths[0].open("rb") as f:
        if f.read(8)!=b"EPBOOK01":raise ValueError("Not an EPBOOK01 package")
        n=struct.unpack(">I",f.read(4))[0]
        if not 2<=n<=30*1024*1024:raise ValueError("Bad header length")
        raw=f.read(n)
        if len(raw)!=n:raise ValueError("Header crosses a transport part; reassemble privately")
    m=json.loads(raw);b=json.loads(m["payloads"]["BOOK_DATA"]);ed=json.loads(m["payloads"]["EDITORIAL_DATA"])
    if 12+n+sum(x["size"] for x in m["assets"])!=sum(p.stat().st_size for p in paths):raise ValueError("Incomplete package")
    return m,b,ed

def wait_images(q,locator):
    # Force each relevant lazy image to load by scrolling it into view normally.
    images=locator.locator("img[src],img[data-asset],img[data-img]")
    count=0
    for i in range(images.count()):
        image=images.nth(i)
        if not image.is_visible():continue
        image.scroll_into_view_if_needed()
        q.wait_for_function("(e)=>e.complete&&e.naturalWidth>0",arg=image.element_handle(),timeout=20000)
        count+=1
    return count

def capture(q,selector,dest,require_image=False):
    el=q.locator(selector);el.wait_for(state="visible")
    assert el.count()==1,"Capture target must identify exactly one page or example"
    el.scroll_into_view_if_needed()
    imgs=wait_images(q,el)
    layout=el.evaluate("""e=>({w:e.clientWidth,h:e.clientHeight,scrollW:e.scrollWidth,scrollH:e.scrollHeight,
      textLength:(e.innerText||'').trim().length})""")
    if not imgs and not layout["textLength"]:raise RuntimeError("Empty content")
    if require_image and not imgs:raise RuntimeError("Expected paper image")
    # In vertical reading, #content contains many sheets. Capture only the selected
    # sheet/example, tile its actual scroll viewport, and never stretch the layout.
    handle=el.evaluate_handle("""e=>{let n=e.parentElement;while(n&&n!==document.body&&n!==document.documentElement){
      const s=getComputedStyle(n);
      if(n.scrollHeight>n.clientHeight+2&&n.clientHeight>20&&/auto|scroll/.test(s.overflowY))return n;n=n.parentElement}
      return document.scrollingElement}""")
    scroller=handle.as_element()
    if scroller is None:raise RuntimeError("Missing scroll container")
    geometry=el.evaluate("""(e,s)=>{const doc=s===document.scrollingElement,r=e.getBoundingClientRect(),
      sr=doc?{top:0}:s.getBoundingClientRect(),h=doc?window.innerHeight:s.clientHeight,
      top=r.top-sr.top+s.scrollTop,bottom=r.bottom-sr.top+s.scrollTop;
      return {doc,h,top,bottom,limit:Math.max(0,s.scrollHeight-h),before:s.scrollTop}}""",scroller)
    h=geometry["h"];limit=geometry["limit"]
    start=max(0,min(limit,int(geometry["top"])-4))
    end=max(start,min(limit,int(geometry["bottom"])-h+4))
    step=max(1,h-48);positions=list(range(start,end+1,step))
    if positions[-1]!=end:positions.append(end)
    if len(positions)>200:raise RuntimeError("Excessive tile count; inspect manually")
    screenshots=[]
    for i,pos in enumerate(positions):
        scroller.evaluate("(e,v)=>e.scrollTop=v",pos)
        q.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        fn=dest if len(positions)==1 else dest.with_name(dest.stem+f"-{i+1:03}"+dest.suffix)
        if geometry["doc"]:q.screenshot(path=str(fn),animations="disabled")
        else:scroller.screenshot(path=str(fn),animations="disabled")
        screenshots.append(fn.name)
    scroller.evaluate("(e,v)=>e.scrollTop=v",geometry["before"])
    handle.dispose()
    return {"screenshots":screenshots,"visible_images":imgs,"layout":layout,"scroll_positions":positions,"visual_status":"NOT_REVIEWED"}

def select_value(q,selector,value):
    q.locator(selector).evaluate("""(e,v)=>{if(![...e.options].some(o=>o.value===v))throw Error('unreachable selector value');
      e.value=v;e.dispatchEvent(new Event('change',{bubbles:true}));}""",str(value))

def check_book(browser,origin,name,paths,out):
    m,b,ed=manifest(paths);bid=m["bookId"]
    folder=out/(re.sub(r"[^a-zA-Z0-9_-]","_",bid)[:100] or "book");folder.mkdir(exist_ok=False)
    report={"file":name,"book_id":bid,"version":"0.8","screens":[],"errors":[],"visual_review_complete":False}
    ctx=browser.new_context(viewport={"width":390,"height":844},device_scale_factor=1)
    q=ctx.new_page();q.set_default_timeout(20000);q.on("pageerror",lambda e:report["errors"].append("pageerror: "+str(e)))
    ctx.route("**/*",lambda route:route.continue_() if route.request.url.startswith(origin) or route.request.url.startswith(("blob:","data:","about:")) else route.abort())
    try:
        q.goto(origin,wait_until="domcontentloaded")
        q.wait_for_function("navigator.serviceWorker.controller !== null")
        assert "v0.8" in q.locator("h1").inner_text()
        q.locator("#registration").evaluate("(e)=>e.open=true")
        q.locator("#file").set_input_files([str(p) for p in paths])
        q.locator("#import").click()
        q.wait_for_function("document.querySelector('#status').textContent==='処理完了'",timeout=180000)
        assert q.locator("article").count()==1
        q.locator("article a").click()
        if ed.get("reader_kind")=="duo":
            E=ed["duo"]["DUO"];sections=sorted({x["section"] for x in E})
            q.wait_for_selector("#sectionPicker")
            q.locator("#quickAllBtn").click()
            for sec in sections:
                q.locator("#sectionPicker").select_option(str(sec))
                items=[x for x in E if x["section"]==sec]
                for mode in ("text","paper"):
                    if mode=="paper":q.locator("#viewBtn").click()
                    for item in items:
                        try:
                            ident=item["id"];selector=f'#ex{ident} '+(".paperview" if mode=="paper" else ".textview")
                            r=capture(q,selector,folder/f'ex-{ident:04}-{mode}.png',mode=="paper")
                            report["screens"].append({"example":ident,"section":sec,"mode":mode,**r})
                        except Exception as e:report["errors"].append(f'example {item["id"]} {mode}: {e}')
                    if mode=="paper":q.locator("#viewBtn").click()
            report["expected"]=2*len(E)
        else:
            q.wait_for_selector("#bookTitle");q.wait_for_selector("#content")
            for page in b["pages"]:
                pid=page["id"];owners=[u for u in b["units"] if pid in u.get("page_ids",[]) and u["id"]!="unassigned-audio"]
                for mode in ("text","paper"):
                    try:
                        q.locator("#"+("textBtn" if mode=="text" else "paperBtn")).click()
                        target="section.sheet[data-page="+json.dumps(pid,ensure_ascii=False)+"]"
                        # Prefer the actual physical sheet, including pages without unit ownership.
                        if q.locator(target).count()!=1:
                            if not owners:raise RuntimeError("Page not rendered and no readable unit")
                            if not q.locator("#page").evaluate("(e,v)=>[...e.options].some(o=>o.value===v)",pid):
                                select_value(q,"#unit",owners[0]["id"])
                            select_value(q,"#page",pid)
                        r=capture(q,target,folder/f'page-{int(page["number"]):05}-{mode}.png',mode=="paper" and bool(page.get("paper_asset_id")))
                        report["screens"].append({"page_id":pid,"page_number":page["number"],"mode":mode,**r})
                    except Exception as e:report["errors"].append(f'page {page.get("number")} {mode}: {e}')
            report["expected"]=2*len(b["pages"])
        # A real capture cannot silently omit an unreachable page or example.
        report["capture_complete"]=len(report["screens"])==report["expected"] and not report["errors"]
    except Exception as e:report["errors"].append(str(e));report["capture_complete"]=False
    finally:
        ctx.close()
        (folder/"capture-report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(f'{bid}: {len(report["screens"])}/{report.get("expected","?")} captures; {len(report["errors"])} errors; visual approval NOT REVIEWED',flush=True)
    return report["capture_complete"]

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--site",required=True,type=Path);ap.add_argument("--books",required=True,type=Path);ap.add_argument("--out",required=True,type=Path);ap.add_argument("--browser",choices=["chromium","webkit"],default="chromium")
    args=ap.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    books=list(groups(args.books));assert books,"No private epbook files selected"
    with tempfile.TemporaryDirectory() as d:
        site=Path(d)
        with zipfile.ZipFile(args.site) as z:
            assert len(z.namelist())==len(ALLOWED) and set(z.namelist())==ALLOWED
            z.extractall(site)
        hashes=json.loads((site/"release-manifest.json").read_text());assert set(hashes)==ALLOWED-{".nojekyll","sw.js","release-manifest.json"}
        assert all(hashlib.sha256((site/k).read_bytes()).hexdigest()==v for k,v in hashes.items())
        class Handler(SimpleHTTPRequestHandler):
            def log_message(self,*args):pass
        server=ThreadingHTTPServer(("127.0.0.1",0),partial(Handler,directory=str(site)))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            origin=f"http://127.0.0.1:{server.server_port}/"
            with sync_playwright() as p:
                br=getattr(p,args.browser).launch()
                results=[check_book(br,origin,n,paths,args.out) for n,paths in books]
                br.close()
        finally:server.shutdown()
    if not all(results):raise SystemExit("Incomplete capture: inspect private capture reports")
    print("All requested captures generated; human visual review remains required.",flush=True)

if __name__=="__main__":main()
