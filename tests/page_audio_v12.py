# Original synthetic content only.
import base64, hashlib, io, json, math, os, struct, tempfile, wave
from pathlib import Path
from playwright.sync_api import sync_playwright
image=base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a2i8AAAAASUVORK5CYII=")
def tone(hz):
    f=io.BytesIO()
    with wave.open(f,"wb") as w:
        w.setparams((1,2,8000,0,"NONE","not compressed"))
        w.writeframes(b"".join(struct.pack("<h",int(1000*math.sin(2*math.pi*hz*i/8000))) for i in range(24000)))
    return f.getvalue()
def fixture(path):
    raw=[("pic","image/png",image)]+[("a"+str(i),"audio/wav",tone(330+i*50)) for i in range(1,6)]
    assets=[];offset=0
    for aid,mime,b in raw:
        assets.append(dict(id=aid,mime=mime,size=len(b),offset=offset,sha256=hashlib.sha256(b).hexdigest()));offset+=len(b)
    pages=[];blocks=[]
    for i in range(1,5):
        pid="p"+str(i);bid="b"+str(i)
        pages.append(dict(id=pid,number=i,title="Synthetic page "+str(i),paper_asset_id="pic",block_ids=[bid],unit_ids=["u1"],text_policy="text"))
        blocks.append(dict(id=bid,role="english",page_ids=[pid],unit_id="u1",paragraphs=[dict(text="Original example sentence "+str(i)+".")],display_policy="text",quality="confirmed"))
    tracks=[dict(id="t"+str(i),title="Synthetic track "+str(i),source_track_label=str(i),role="narration" if i==4 else "main",asset_id="a"+str(i),unit_id="u1") for i in range(1,6)]
    for i in (1,2):
        tracks[i]["playback_page_id"]="p3";tracks[i]["playback_page_basis"]="original test fixture"
    tracks[3]["playback_page_id"]=None;tracks[3]["playback_page_basis"]="opening audio only"
    sync=[dict(track_id="t1",block_id="b1",start_ms=0,end_ms=1400),dict(track_id="t1",block_id="b2",start_ms=1400,end_ms=2800)]
    d=dict(schema_version="1.0",book=dict(id="synthetic-page-audio-v12",title="Synthetic page audio",pdf_page_count=4),preferences=dict(reading_default="read",presentation_default="text",pagination_default="vertical",follow_default=True),assets=[dict(id=a,mime_type=m,kind="audio" if m.startswith("audio/") else "paper_image") for a,m,b in raw],pages=pages,blocks=blocks,units=[dict(id="u1",title="Synthetic chapter",kind="lesson",page_ids=[p["id"] for p in pages],block_ids=[b["id"] for b in blocks],track_ids=[t["id"] for t in tracks])],tracks=tracks,sync=sync,annotations=[])
    payloads=dict(PLATFORM_PROFILE=json.dumps(dict(version="1.4",defaults=dict(presentation="text",layout="vertical",follow=True))),BOOK_DATA=json.dumps(d),EDITORIAL_DATA=json.dumps(dict(speakers={},sentence_spans=[],sentence_cues=[],printed_pages={},toc_groups=[])))
    m=json.dumps(dict(format=1,bookId=d["book"]["id"],title=d["book"]["title"],payloads=payloads,assets=assets,sourceSha256=hashlib.sha256(b"synthetic-page-audio-v12").hexdigest())).encode()
    path.write_bytes(b"EPBOOK01"+struct.pack(">I",len(m))+m+b"".join(x[2] for x in raw))
with tempfile.TemporaryDirectory() as td, sync_playwright() as p:
    path=Path(td)/"test.epbook";fixture(path)
    browser=getattr(p,os.environ.get("BROWSER","chromium")).launch()
    context=browser.new_context(viewport=dict(width=390,height=844))
    q=context.new_page();q.set_default_timeout(25000);errors=[]
    q.on("pageerror",lambda e:errors.append(str(e)))
    q.goto(os.environ["PWA_TEST_URL"]);q.wait_for_function("!!navigator.serviceWorker.controller")
    assert q.locator(".version").inner_text()=="v1.3"
    q.locator("#registration").evaluate("(e)=>e.open=true")
    q.locator("#file").set_input_files(path);q.locator("#import").click()
    q.wait_for_selector("#shelf article");q.locator("#shelf article a").click()
    q.wait_for_function("document.querySelector('#bookTitle')?.textContent==='Synthetic page audio'")
    expected=[["p1","t1"],["p3","t2"],["p3","t3"]]
    def check(selector):
        got=q.locator(selector+" button[data-play-track]").evaluate_all("(buttons)=>buttons.map(b=>[b.closest('[data-audio-page]').dataset.audioPage,b.dataset.playTrack])")
        assert sorted(got)==sorted(expected),(selector,got)
    q.locator("#readBtn").click()
    q.wait_for_selector(".reader-inline-audio")
    check(".reader-inline-audio")
    q.locator("#listenBtn").click();q.wait_for_selector(".reader-listen-audio")
    check(".reader-listen-audio")
    assert q.locator(".reader-listen-chapter-track").count()==0
    assert set(q.locator("#listenPlaylist option").evaluate_all("(o)=>o.map(x=>x.value)")) >= {"t1","t2","t3","t4","t5"}
    q.locator('button[data-play-track="t2"]').click()
    q.wait_for_function("document.querySelector('#track').value==='t2'&&!document.querySelector('#player').paused&&document.querySelector('#player').currentTime>.1")
    q.locator(".listen-continuous input").check()
    q.wait_for_function("document.querySelector('#track').value==='t3'&&!document.querySelector('#player').paused&&document.querySelector('#player').currentTime>.1",timeout=30000)
    q.evaluate("document.querySelector('#player').pause()")
    assert not errors,errors
    print("PASS both modes, spanning audio, same-page multiple audio, unplaced selectable, natural continuous playback",flush=True)
    browser.close()
