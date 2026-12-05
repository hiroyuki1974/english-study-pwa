# Synthetic original test data only; never upload real books.
import base64, hashlib, io, json, math, os, shutil, struct, tempfile, threading, wave
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright
image=base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a2i8AAAAASUVORK5CYII=")
def tone(hz):
    f=io.BytesIO()
    with wave.open(f,"wb") as w:
        w.setparams((1,2,8000,0,"NONE","not compressed"))
        w.writeframes(b"".join(struct.pack("<h",int(1200*math.sin(2*math.pi*hz*i/8000))) for i in range(64000)))
    return f.getvalue()
def fixture(path):
    raw=[("pic","image/png",image),("a1","audio/wav",tone(440)),("a2","audio/wav",tone(660))]
    assets=[];offset=0
    for aid,mime,b in raw:
        assets.append(dict(id=aid,mime=mime,size=len(b),offset=offset,sha256=hashlib.sha256(b).hexdigest()));offset+=len(b)
    pages=[];blocks=[];tracks=[]
    for i,tid in enumerate(("CD1-18","CD2-18"),1):
        tracks.append(dict(id=tid,title=tid,source_track_label=tid,role="main",asset_id="a"+str(i),unit_id="u1"))
        for j,(role,text,label) in enumerate((("english","Synthetic English "+str(i)+".","英文"),("translation","合成訳 "+str(i),"訳・語句"))):
            n=(i-1)*2+j+1;p="p"+str(n);b="b"+str(n)
            pages.append(dict(id=p,number=n,title="Synthetic "+tid+" "+label,paper_asset_id="pic",block_ids=[b],unit_ids=["u1"],text_policy="text"))
            blocks.append(dict(id=b,role=role,page_ids=[p],unit_id="u1",paragraphs=[dict(text=text)],display_policy="text",quality="confirmed"))
    d=dict(schema_version="1.0",book=dict(id="obama-speeches",title="Synthetic Obama UI test",pdf_page_count=4),preferences=dict(reading_default="read",presentation_default="text",pagination_default="vertical",follow_default=True),assets=[dict(id=a,mime_type=m,kind="audio" if m.startswith("audio/") else "paper_image") for a,m,b in raw],pages=pages,blocks=blocks,units=[dict(id="u1",title="Synthetic chapter",kind="lesson",page_ids=[p["id"] for p in pages],block_ids=[b["id"] for b in blocks],track_ids=[t["id"] for t in tracks])],tracks=tracks,sync=[],annotations=[])
    payloads=dict(PLATFORM_PROFILE=json.dumps(dict(version="1.4",defaults=dict(presentation="text",layout="vertical",follow=True))),BOOK_DATA=json.dumps(d,ensure_ascii=False),EDITORIAL_DATA=json.dumps(dict(speakers={},sentence_spans=[],sentence_cues=[],printed_pages={},toc_groups=[])))
    m=json.dumps(dict(format=1,bookId=d["book"]["id"],title=d["book"]["title"],payloads=payloads,assets=assets,sourceSha256=hashlib.sha256(b"synthetic-obama-ui").hexdigest())).encode()
    path.write_bytes(b"EPBOOK01"+struct.pack(">I",len(m))+m+b"".join(x[2] for x in raw))
with tempfile.TemporaryDirectory() as td:
    root=Path(td);site=root/"site";shutil.copytree("/tmp/previous",site)
    path=root/"synthetic.epbook";fixture(path)
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self,*a,**kw):super().__init__(*a,directory=str(site),**kw)
        def end_headers(self):self.send_header("Cache-Control","no-store");super().end_headers()
        def log_message(self,*a):pass
    server=ThreadingHTTPServer(("127.0.0.1",0),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url="http://127.0.0.1:"+str(server.server_port)+"/"
    with sync_playwright() as p:
        context=getattr(p,os.environ.get("BROWSER","chromium")).launch_persistent_context(str(root/"profile"),viewport=dict(width=390,height=844))
        q=context.pages[0];q.set_default_timeout(25000);errors=[]
        q.on("pageerror",lambda e:errors.append(str(e)))
        q.goto(url);q.wait_for_function("!!navigator.serviceWorker.controller")
        assert q.locator(".version").inner_text()=="v1.3"
        q.locator("#registration").evaluate("(e)=>e.open=true")
        q.locator("#file").set_input_files(path);q.locator("#import").click()
        q.wait_for_selector("#shelf article");q.locator("#shelf article a").click()
        q.wait_for_function("document.querySelector('#bookTitle').textContent==='Synthetic Obama UI test'")
        q.locator("#listenBtn").click();q.wait_for_selector(".listen-source-pair")
        q.locator("#bookmarkBtn").click()
        q.goto(url);q.wait_for_function("!!navigator.serviceWorker.controller")
        key="english-platform-unified-obama-speeches"
        record=q.evaluate("(k)=>localStorage.getItem(k)",key);assert record
        async_snapshot="""async()=>{const m=await import('./db.mjs');const db=await m.openDB();try{return await m.transact(db,['books','media','catalog'],'readonly',async s=>({books:await m.request(s.books.getAll()),media:await m.request(s.media.count()),catalog:await m.request(s.catalog.getAll())}))}finally{db.close()}}"""
        before=q.evaluate(async_snapshot)
        shutil.copytree("/tmp/candidate",site,dirs_exist_ok=True,copy_function=shutil.copyfile)
        q.locator("#update").click()
        try:
            q.wait_for_function("""async()=>{const r=await navigator.serviceWorker.getRegistration();const c=navigator.serviceWorker.controller;if(!c||r.installing||r.waiting||r.active?.state!=='activated')return false;const ch=new MessageChannel();return await new Promise(resolve=>{const timer=setTimeout(()=>resolve(false),600);ch.port1.onmessage=e=>{clearTimeout(timer);resolve(e.data?.cache==='english-pwa-v14-release-20261205-r2'&&e.data?.version==='1.4')};c.postMessage('release-status',[ch.port2])})}""",timeout=60000)
            q.reload(wait_until="domcontentloaded")
            print("First reload:",q.locator(".version").inner_text(),flush=True)
            # Real user update sequence: close and reopen the app, without
            # clearing site data, bypassing caches or modifying stored records.
            # Keep persistent browser alive while closing the app tab.
            keepalive=context.new_page()
            q.close()
            q=context.new_page();q.set_default_timeout(25000)
            q.on("pageerror",lambda e:errors.append(str(e)))
            q.goto(url,wait_until="domcontentloaded")
            q.wait_for_function("document.querySelector('.version')?.textContent==='v1.4'")
            q.wait_for_function("!!navigator.serviceWorker.controller")
            keepalive.close()
        except Exception:
            print("Upgrade diagnostic:",q.evaluate("""async()=>({title:document.title,version:document.querySelector('.version')?.textContent,caches:await caches.keys(),status:document.querySelector('#offlineStatus')?.textContent})"""),flush=True)
            raise
        assert q.url==url
        assert q.evaluate(async_snapshot)==before and q.evaluate("(k)=>localStorage.getItem(k)",key)==record
        print("PASS v1.3->v1.4 book / audio metadata / study record retention",flush=True)
        q.locator("#shelf article a").click()
        q.wait_for_selector(".listen-source-pair")
        assert q.locator(".reader-listen-chapter-track").count()==0
        assert q.locator(".listen-source-pair").count()==2
        for pg,tid in (("p1","CD1-18"),("p3","CD2-18")):
            b=q.locator('.listen-source-pair[data-english-page="'+pg+'"] button[data-play-track="'+tid+'"]')
            assert b.count()==1;b.click()
            q.wait_for_function("(tid)=>document.querySelector('#track').value===tid&&!document.querySelector('#player').paused&&document.querySelector('#player').currentTime>.1",arg=tid)
            assert q.locator("#listenPlaylist").input_value()==tid
            assert tid in q.locator(".listen-reading-meta").inner_text()
            q.evaluate("document.querySelector('#player').pause()")
        print("PASS exact disc-aware inline buttons, actual playback and selected-track header",flush=True)
        q.locator(".listen-continuous input").check()
        q.locator('button[data-play-track="CD1-18"]').click()
        q.wait_for_function("document.querySelector('#track').value==='CD1-18'&&!document.querySelector('#player').paused&&document.querySelector('#player').currentTime>.1")
        # Natural end, never fake ended or seek near the end.
        q.evaluate("""()=>{window.__events=[];const a=document.querySelector('#player');for(const n of ['ended','play','playing','pause','error','waiting','seeking','seeked'])a.addEventListener(n,()=>window.__events.push([n,a.currentTime,a.duration,document.querySelector('#track').value]))}""")
        try:
            q.wait_for_function("document.querySelector('#track').value==='CD2-18'&&!document.querySelector('#player').paused&&document.querySelector('#player').currentTime>.1",timeout=30000)
        except Exception:
            print("Continuous diagnostic:",q.evaluate("""()=>({events:window.__events,track:document.querySelector('#track').value,paused:document.querySelector('#player').paused,ended:document.querySelector('#player').ended,status:document.querySelector('#status').textContent,continuous:document.querySelector('#continuous').checked})"""),flush=True)
            raise
        q.evaluate("document.querySelector('#player').pause()")
        print("PASS continuous playback",flush=True)
        for device in ("go7","palma2","iphone"):
            q.locator("#deviceChoice").evaluate("(e,v)=>{e.value=v;e.dispatchEvent(new Event('change'))}",device)
            assert q.locator(".reader-listen-track-play").count()==2
        q.locator("#layoutBtn").evaluate("e=>e.click()");assert q.locator(".reader-listen-track-play").count()==2
        q.locator("#layoutBtn").evaluate("e=>e.click()")
        q.locator("#readBtn").click();q.locator("#paperBtn").click()
        q.wait_for_function("[...document.querySelectorAll('img.paper-image')].some(i=>i.complete&&i.naturalWidth>0)")
        context.set_offline(True);q.reload()
        q.wait_for_function("[...document.querySelectorAll('img.paper-image')].some(i=>i.complete&&i.naturalWidth>0)")
        assert not errors,errors
        print("PASS device profiles, horizontal, paper, offline, no uncaught errors",flush=True)
        context.close()
    server.shutdown()
