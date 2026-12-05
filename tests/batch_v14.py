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

import tempfile
with tempfile.TemporaryDirectory() as td, sync_playwright() as p:
    root=Path(td)
    paths=[make_book("Batch-"+str(i)) for i in range(1,7)]
    files=[]
    for i,path in enumerate(paths):
        if i in (2,4):
            data=path.read_bytes();mid=len(data)//2
            a=root/(path.name+".part01");b=root/(path.name+".part02")
            a.write_bytes(data[:mid]);b.write_bytes(data[mid:])
            files.extend([b,a])
        else: files.append(path)
    browser=getattr(p,os.environ.get('BROWSER','chromium')).launch()
    ctx=browser.new_context(viewport={'width':600,'height':800},user_agent='Mozilla/5.0 (Linux; Android 12; BOOX Go7)')
    q=ctx.new_page();errors=[];q.on('pageerror',lambda e:errors.append(str(e)))
    q.goto(os.environ['PWA_TEST_URL']);q.wait_for_function('!!navigator.serviceWorker.controller')
    def register(files,expected,audio=True):
        q.locator('#registration').evaluate('e=>e.open=true')
        q.locator('#audio').set_checked(audio)
        q.locator('#file').set_input_files(files)
        q.locator('#import').click()
        q.wait_for_function("document.querySelector('#status').textContent.startsWith('登録結果：') && !document.querySelector('#import').disabled")
        assert expected in q.locator('#status').text_content(),q.locator('#status').text_content()
    register(files,'6/6冊成功')
    assert q.locator('article').count()==6
    assert '6 / 10冊' in q.locator('#summary').text_content()
    print('PASS eight files / six books with two out-of-order split sets',flush=True)
    key='english-platform-unified-Batch-1'
    q.evaluate("(k)=>localStorage.setItem(k,JSON.stringify({page:'p1',marker:'keep'}))",key)
    snap="""async()=>{const m=await import('./db.mjs');const d=await m.openDB();try{return await m.transact(d,['books','media','catalog'],'readonly',async s=>({books:await m.request(s.books.getAll()),media:await m.request(s.media.count()),catalog:await m.request(s.catalog.getAll())}))}finally{d.close()}}"""
    before=q.evaluate(snap)
    bad=root/'invalid.epbook';bad.write_bytes(b'invalid')
    incomplete=root/'missing.epbook.part01';incomplete.write_bytes(b'bad')
    new=make_book('Batch-7')
    register([bad,incomplete,new],'1/3冊成功')
    assert q.locator('article').count()==7
    after=q.evaluate(snap)
    assert after['media']==before['media']+2
    assert [x for x in after['books'] if x['bookId']!='Batch-7']==before['books']
    assert q.evaluate("(k)=>JSON.parse(localStorage.getItem(k)).marker",key)=='keep'
    print('PASS invalid and missing parts fail individually; valid book and previous records retained',flush=True)
    q.locator('#settings').evaluate('e=>e.open=true')
    q.locator('#limit').fill('7');q.locator('#save').click()
    q.wait_for_function("document.querySelector('#summary').textContent.startsWith('7 / 7冊')")
    new8=make_book('Batch-8')
    register([paths[0],new8],'1/2冊成功')
    assert '上限' in q.locator('#status').text_content()
    assert q.locator('article').count()==7
    register([new8,make_book('Batch-9')],'2/2冊成功',False)
    assert q.locator('article').count()==9 and '7 / 7冊' in q.locator('#summary').text_content()
    assert q.evaluate("(k)=>JSON.parse(localStorage.getItem(k)).marker",key)=='keep'
    ctx.set_offline(True);q.reload();q.wait_for_function("document.querySelectorAll('article').length===9")
    assert not errors,errors
    print('PASS audio limit, same-book reimport, audio-off batch, offline shelf and preserved progress',flush=True)
    browser.close()
