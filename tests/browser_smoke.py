import base64, hashlib, io, json, struct, wave, math, os, subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
# Completely synthetic, original test data. No private books or audio.
def make_book(id):
    image=base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a2i8AAAAASUVORK5CYII=")
    buffer=io.BytesIO()
    with wave.open(buffer,"wb") as f:
        f.setparams((1,2,8000,0,"NONE","not compressed"))
        f.writeframes(b"".join(struct.pack("<h", int(1500*math.sin(2*math.pi*440*i/8000))) for i in range(160000)))
    audio=buffer.getvalue()
    audio_mime='audio/wav'
    if id=='Synthetic-A':
        audio=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-f','wav','-i','pipe:0','-f','mp3','pipe:1'],input=audio,stdout=subprocess.PIPE,check=True).stdout
        audio_mime='audio/mpeg'
    data={"schema_version":"0.1-draft","book":{"id":id,"title":id,"pdf_page_count":1},"preferences":{"reading_default":"read","presentation_default":"text","pagination_default":"vertical","follow_default":True},"assets":[{"id":"image","kind":"paper_image","mime_type":"image/png","embed_key":"IMG1"},{"id":"audio","kind":"audio","mime_type":audio_mime,"embed_key":"AUD1"}],"pages":[{"id":"p1","number":1,"paper_asset_id":"image","block_ids":["b1"],"unit_ids":["u1"],"text_policy":"text"}],"units":[{"id":"u1","title":"Synthetic lesson","kind":"lesson","page_ids":["p1"],"block_ids":["b1"],"track_ids":["t1"]}],"blocks":[{"id":"b1","role":"english","page_ids":["p1"],"paragraphs":[{"text":"This is an original test sentence."}],"display_policy":"text","quality":"verified","unit_id":"u1"}],"annotations":[],"tracks":[{"id":"t1","title":"Test tone","unit_id":"u1","role":"main","asset_id":"audio","source_track_label":"1"}],"sync":[]}
    payload={"PLATFORM_PROFILE":json.dumps({"version":"1.4","defaults":{"presentation":"text","layout":"vertical"}}),"BOOK_DATA":json.dumps(data),"EDITORIAL_DATA":json.dumps({"speakers":{},"sentence_spans":[],"sentence_cues":[],"printed_pages":{},"toc_groups":[]})}
    assets=[]; offset=0
    for aid,mime,b in [("image","image/png",image),("audio",audio_mime,audio)]:
        assets.append({"id":aid,"mime":mime,"offset":offset,"size":len(b),"sha256":hashlib.sha256(b).hexdigest()});offset+=len(b)
    m=json.dumps({"format":1,"bookId":id,"title":id,"payloads":payload,"assets":assets,"sourceSha256":hashlib.sha256(id.encode()).hexdigest()}).encode()
    path=Path("/tmp")/(id+".epbook");path.write_bytes(b"EPBOOK01"+struct.pack(">I",len(m))+m+image+audio);return path
url=os.environ.get("PWA_TEST_URL","https://hiroyuki1974.github.io/english-study-pwa/")
a=make_book("Synthetic-A"); b=make_book("Synthetic-B")
with sync_playwright() as p:
    browser=getattr(p,os.environ.get('BROWSER','chromium')).launch()
    context=browser.new_context(viewport={"width":390,"height":844},accept_downloads=True)
    q=context.new_page();q.set_default_timeout(20000)
    errors=[];q.on("pageerror",lambda e:errors.append(str(e)))
    q.on("dialog",lambda d:d.accept())
    q.goto(url,wait_until="domcontentloaded")
    q.wait_for_function("navigator.serviceWorker.controller !== null")
    assert os.environ.get('PWA_TEST_VERSION','v1.1') in q.locator('h1').inner_text()
    print("PASS published HTTPS / service worker",flush=True)
    assert q.locator('meta[name="apple-mobile-web-app-title"]').get_attribute('content')=='英語教材'
    assert q.locator('link[rel="apple-touch-icon"]').get_attribute('href')=='apple-touch-icon.png'
    assert q.locator('link[rel="apple-touch-icon"]').get_attribute('sizes')=='180x180'
    manifest=q.evaluate("async()=>await (await fetch('./manifest.json')).json()")
    assert manifest['name']==manifest['short_name']=='英語教材'
    assert manifest['display']=='standalone' and manifest['start_url']=='./' and manifest['scope']=='./'
    for filename,size in [('apple-touch-icon.png',180),('icon-192.png',192),('icon-512.png',512)]:
        assert q.evaluate("""async ([src,size])=>{const img=new Image();img.src=src;await img.decode();return img.naturalWidth===size&&img.naturalHeight===size}""",[filename,size])
    print("PASS home-screen app name, standalone manifest and PNG icon sizes",flush=True)
    def register(path,expected,success=True):
        q.locator('#registration').evaluate('(el)=>el.open=true')
        q.locator("#file").set_input_files(path)
        q.locator("#import").click()
        q.wait_for_function("['処理完了'].includes(document.querySelector('#status').textContent) || document.querySelector('#status').textContent.includes('上限')")
        assert expected in q.locator("#summary").inner_text()
        assert ("上限" in q.locator("#status").inner_text()) != success
    register(a,"1 / 10冊");register(b,"2 / 10冊")
    assert q.locator("article").count()==2
    print("PASS two books / IndexedDB",flush=True)
    q.reload();q.wait_for_selector("article")
    assert not q.locator("#registration").evaluate("(el)=>el.open")
    assert not q.locator("#settings").evaluate("(el)=>el.open")
    assert q.locator("#bookCount").inner_text()=="2冊"
    assert q.locator("article").first.bounding_box()["y"] < q.locator("#registration").bounding_box()["y"]
    print("PASS compact shelf, collapsed settings and registration",flush=True)
    def reader():
        q.locator("article").filter(has_text="Synthetic-A").locator("a").click()
        q.wait_for_function("document.querySelector('#bookTitle')?.textContent === 'Synthetic-A'")
        # Saved paper mode must persist; select text mode explicitly before asserting visible text.
        q.locator("#textBtn").click()
        q.get_by_text("This is an original test sentence.").first.wait_for()
        assert "reader.html?book=" in q.url
    def shelf():
        q.locator("a").filter(has_text="本棚").click()
        q.wait_for_selector("article")
    reader();q.wait_for_function("document.querySelector('#player').getAttribute('src')?.startsWith('blob:')");q.locator("#play").click()
    q.wait_for_function("!document.querySelector('#player').paused && document.querySelector('#player').currentTime > .1")
    q.locator("#forward10").click()
    q.wait_for_function("document.querySelector('#player').currentTime > 9")
    q.locator("#bookmarkBtn").click()
    key="english-platform-unified-Synthetic-A"
    assert q.evaluate("(k)=>!!localStorage.getItem(k)",key)
    print("PASS reader / audio / seek / bookmark",flush=True)
    shelf();context.set_offline(True);q.reload();q.wait_for_selector("article");assert q.locator("article").count()==2
    reader();q.wait_for_function("document.querySelector('#player').getAttribute('src')?.startsWith('blob:')");q.locator("#play").click();q.wait_for_function("!document.querySelector('#player').paused && document.querySelector('#player').currentTime>.1")
    print("PASS offline shelf / text / audio",flush=True)
    shelf();context.set_offline(False)
    q.locator("article").filter(has_text="Synthetic-A").get_by_text("音声だけ削除").click()
    q.wait_for_function("document.querySelector('#summary').textContent.startsWith('1 / 10冊')")
    assert q.evaluate("(k)=>!!localStorage.getItem(k)",key)
    reader();q.locator("#paperBtn").click()
    q.wait_for_function("[...document.querySelectorAll('img.paper-image')].some(i=>i.complete&&i.naturalWidth>0)")
    print("PASS audio deletion / paper / bookmark retention",flush=True)
    shelf();q.locator("#settings").evaluate("(el)=>el.open=true");q.locator("#limit").fill("1");q.locator("#save").click();q.wait_for_function("document.querySelector('#summary').textContent.startsWith('1 / 1冊')")
    register(a,"1 / 1冊",False)
    print("PASS configurable audio limit",flush=True)
    with q.expect_download() as d:q.locator("#backupExport").click()
    fp=d.value.path();assert json.loads(fp.read_text())["records"]
    q.evaluate("(k)=>localStorage.removeItem(k)",key)
    q.locator("#backupFile").set_input_files(fp);q.locator("#backupImport").click()
    q.wait_for_function("document.querySelector('#status').textContent.includes('復元しました')")
    assert q.evaluate("(k)=>!!localStorage.getItem(k)",key)
    # Verify recovery of unreadable old media without removing books or progress.
    q.locator("#settings").evaluate("(el)=>el.open=true");q.locator("#limit").fill("10");q.locator("#save").click()
    q.wait_for_function("document.querySelector('#summary').textContent.startsWith('1 / 10冊')")
    saved=q.evaluate("(k)=>localStorage.getItem(k)",key)
    q.evaluate("""async()=>{const {openDB,transact,request}=await import('./db.mjs');const db=await openDB();await transact(db,['media'],'readwrite',async s=>{await request(s.media.put({bookId:'Synthetic-A',id:'audio',blob:null}))});db.close()}""")
    register(a,"2 / 10冊")
    assert q.evaluate("(k)=>localStorage.getItem(k)",key)==saved
    reader();q.wait_for_function("document.querySelector('#player').getAttribute('src')?.startsWith('blob:')");q.locator("#play").click()
    q.wait_for_function("!document.querySelector('#player').paused && document.querySelector('#player').currentTime>.1")
    print("PASS same-book reimport repairs unreadable media and retains progress",flush=True)
    shelf()
    # Chromium can create legacy Blob fixtures. WebKit's ephemeral test context
    # rejected that artificial write with UnknownError; do not confuse it with
    # verification of the new ArrayBuffer format or actual iOS legacy data.
    if os.environ.get('BROWSER','chromium')=='chromium':
        # Recreate the v0.4 legacy Blob representation for the first book.
        q.evaluate("""async()=>{const {openDB,transact,request}=await import('./db.mjs');const db=await openDB();await transact(db,['media'],'readwrite',async s=>{const items=await request(s.media.index('bookId').getAll('Synthetic-A'));for(const x of items){if(!(x.bytes instanceof ArrayBuffer))throw Error('new format missing');await request(s.media.put({bookId:x.bookId,id:x.id,blob:new Blob([x.bytes],{type:x.mime})}))}});db.close()}""")
        print("PASS legacy v0.4 saved Blob recreated",flush=True)
        reader();q.wait_for_function("document.querySelector('#player').getAttribute('src')?.startsWith('blob:')");q.locator("#play").click()
        q.wait_for_function("!document.querySelector('#player').paused && document.querySelector('#player').currentTime>.1")
        q.locator("#paperBtn").click()
        q.wait_for_function("[...document.querySelectorAll('img.paper-image')].some(i=>i.complete&&i.naturalWidth>0)")
        print("PASS Chromium legacy Blob playback and image",flush=True)
    else:
        print("NOT TESTED: WebKit legacy Blob fixture storage; real iOS legacy data still needs verification",flush=True)
    assert not errors,errors
    print("PASS progress export / restore; no page errors",flush=True)
    browser.close()
