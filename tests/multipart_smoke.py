from pathlib import Path
import base64,hashlib,io,json,math,os,struct,tempfile,wave
from playwright.sync_api import sync_playwright

# Synthetic only: one valid small PNG and a 1 MiB original WAV, repeated as independent assets.
# About 145 MB, comparable to the largest actual package, without using any private book.
def fixture(root):
    img=base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a2i8AAAAASUVORK5CYII=")
    stream=io.BytesIO()
    with wave.open(stream,"wb") as f:
        f.setparams((1,2,8000,0,"NONE","not compressed"))
        f.writeframes(b"".join(struct.pack("<h",int(1000*math.sin(2*math.pi*440*i/8000))) for i in range(524288)))
    audio=stream.getvalue()
    pairs=[("image","image/png",img)]+[(f"audio{i:03}","audio/wav",audio) for i in range(138)]
    bid="Synthetic-Multipart"
    tracks=[{"id":f"t{i:03}","title":f"Test {i+1}","unit_id":"u1","role":"main","asset_id":f"audio{i:03}","source_track_label":str(i+1)} for i in range(138)]
    b={"schema_version":"0.1-draft","book":{"id":bid,"title":bid,"pdf_page_count":1},"preferences":{"reading_default":"read","presentation_default":"text","pagination_default":"vertical","follow_default":True},"pages":[{"id":"p1","number":1,"paper_asset_id":"image","block_ids":["b1"],"unit_ids":["u1"],"text_policy":"text"}],"units":[{"id":"u1","title":"Synthetic multipart lesson","kind":"lesson","page_ids":["p1"],"block_ids":["b1"],"track_ids":[t["id"] for t in tracks]}],"blocks":[{"id":"b1","role":"english","page_ids":["p1"],"paragraphs":[{"text":"This is a synthetic multipart test."}],"display_policy":"text","quality":"verified","unit_id":"u1"}],"annotations":[],"tracks":tracks,"sync":[],"assets":[{"id":aid,"kind":"paper_image" if mime.startswith("image/") else "audio","mime_type":mime,"embed_key":aid} for aid,mime,_ in pairs]}
    payload={"PLATFORM_PROFILE":json.dumps({"version":"1.4","defaults":{"presentation":"text","layout":"vertical"}}),"BOOK_DATA":json.dumps(b),"EDITORIAL_DATA":json.dumps({"speakers":{},"sentence_spans":[],"sentence_cues":[],"printed_pages":{},"toc_groups":[]})}
    assets=[];offset=0
    for aid,mime,data in pairs:
        assets.append({"id":aid,"mime":mime,"offset":offset,"size":len(data),"sha256":hashlib.sha256(data).hexdigest()});offset+=len(data)
    m=json.dumps({"format":1,"bookId":bid,"title":bid,"payloads":payload,"assets":assets,"sourceSha256":hashlib.sha256(bid.encode()).hexdigest()}).encode()
    data=b"EPBOOK01"+struct.pack(">I",len(m))+m+b"".join(x[2] for x in pairs)
    assert len(data)>140_000_000
    cut=75*1024*1024
    a=root/"synthetic.epbook.part01";b=root/"synthetic.epbook.part02"
    a.write_bytes(data[:cut]);b.write_bytes(data[cut:])
    return a,b
with tempfile.TemporaryDirectory() as folder:
    root=Path(folder);a,b=fixture(root)
    mix=root/"other.epbook.part02";mix.write_bytes(b"incorrect")
    bad_dir=root/"bad";bad_dir.mkdir();bad=bad_dir/b.name
    raw=b.read_bytes();bad.write_bytes(raw[:-1]+bytes([raw[-1]^1]));del raw
    with sync_playwright() as p:
        browser=getattr(p,os.environ.get("BROWSER","chromium")).launch()
        ctx=browser.new_context(viewport={"width":390,"height":844})
        q=ctx.new_page();q.set_default_timeout(30000);errors=[];q.on("pageerror",lambda e:errors.append(str(e)));q.on("dialog",lambda d:d.accept())
        q.goto(os.environ.get("QA_URL","http://127.0.0.1:8767/"))
        q.wait_for_function("navigator.serviceWorker.controller !== null")
        q.locator("#registration").evaluate("(e)=>e.open=true")
        def register(files,expected):
            q.locator("#status").evaluate("(e)=>e.textContent=''")
            q.locator("#file").set_input_files(files)
            q.locator("#import").click()
            q.wait_for_function("(s)=>document.querySelector('#status').textContent.includes(s)",arg=expected,timeout=120000)
        register([a],"全ファイルを選択");assert q.locator("article").count()==0
        register([a,mix],"混在");assert q.locator("article").count()==0
        register([a,bad],"素材の整合性エラー");assert q.locator("article").count()==0
        print("PASS incomplete / mixed / corrupt multipart rejected with no saved book",flush=True)
        register([b,a],"処理完了")
        assert q.locator("article").count()==1
        assert "138本" in q.locator("article").inner_text()
        q.locator("article a").click();q.get_by_text("This is a synthetic multipart test.").first.wait_for()
        q.wait_for_function("document.querySelector('#player').getAttribute('src')?.startsWith('blob:')")
        q.locator("#play").click();q.wait_for_function("!document.querySelector('#player').paused && document.querySelector('#player').currentTime>.1")
        q.locator("#bookmarkBtn").click()
        q.locator("a").filter(has_text="本棚").click();q.wait_for_selector("article")
        ctx.set_offline(True);q.reload();q.wait_for_selector("article");q.locator("article a").click()
        q.wait_for_function("document.querySelector('#player').getAttribute('src')?.startsWith('blob:')")
        q.locator("#play").click();q.wait_for_function("!document.querySelector('#player').paused && document.querySelector('#player').currentTime>.1")
        q.locator("a").filter(has_text="本棚").click();q.wait_for_selector("article")
        q.locator("article").get_by_text("音声だけ削除").click()
        q.wait_for_function("document.querySelector('#summary').textContent.startsWith('0 / 10冊')")
        assert q.evaluate("!!localStorage.getItem('english-platform-unified-Synthetic-Multipart')")
        q.locator("article a").click();q.locator("#paperBtn").click()
        q.wait_for_function("[...document.querySelectorAll('img.paper-image')].some(i=>i.complete&&i.naturalWidth>0)")
        assert not errors,errors
        print("PASS ~145 MB two-part import / one book / offline audio and image / audio-only deletion and record retention",flush=True)
        browser.close()
