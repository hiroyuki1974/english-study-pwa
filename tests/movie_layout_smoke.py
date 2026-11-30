# Synthetic layout-dependent page fixtures only. No private textbook text or image.
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
prefix=Path('/tmp/qa/quality_smoke.py').read_text().split("book=core('qa-quality'",1)[0]
scope={};exec(compile(prefix,'fixture','exec'),scope)
book=scope['core']('movie-listening','Synthetic layout test')
book['book']['pdf_page_count']=206
for num in (22,28,178,196):
    pg=f'movie-p{num:03}';aid=f'movie-paper-{num:03}';bid=f'b{num}'
    book['assets'].append({'id':aid,'kind':'paper_image','mime_type':'image/png','embed_key':aid})
    book['pages'].append({'id':pg,'number':num,'paper_asset_id':aid,'block_ids':[bid],'unit_ids':['u1'],'text_policy':'text'})
    book['blocks'].append({'id':bid,'role':'english' if num==28 else 'other','page_ids':[pg],'paragraphs':[{'text':f'Original synthetic content {num}.'}],'display_policy':'text','quality':'verified','unit_id':'u1'})
book['units']=[{'id':'u1','title':'Synthetic scene','kind':'lesson','page_ids':[p['id'] for p in book['pages']],'block_ids':[b['id'] for b in book['blocks']],'track_ids':['t1']}]
book['tracks']=[{'id':'t1','title':'Synthetic tone','unit_id':'u1','role':'main','asset_id':'audio','source_track_label':'1'}]
pkg=scope['package'](book,{'speakers':{},'sentence_spans':[],'sentence_cues':[],'printed_pages':{},'toc_groups':[]})
with sync_playwright() as p:
    br=getattr(p,os.environ.get('BROWSER','chromium')).launch()
    ctx=br.new_context(viewport={'width':390,'height':844});q=ctx.new_page();q.set_default_timeout(20000);errors=[];q.on('pageerror',lambda e:errors.append(str(e)))
    q.goto(os.environ.get('QA_URL','http://127.0.0.1:8767/'));q.wait_for_function("navigator.serviceWorker.controller !== null")
    q.locator('#registration').evaluate('(e)=>e.open=true');q.locator('#file').set_input_files(pkg);q.locator('#import').click();q.wait_for_function("document.querySelector('#status').textContent==='処理完了'")
    q.locator('article a').click();q.wait_for_selector('#bookTitle');q.locator('#textBtn').click()
    for n in (22,178,196):
        sheet=q.locator(f'section.sheet[data-page="movie-p{n:03}"]')
        img=sheet.locator('.movie-source-paper');assert img.count()==1
        img.scroll_into_view_if_needed()
        q.wait_for_function("(n)=>document.querySelector('section.sheet[data-page=\"movie-p'+String(n).padStart(3,'0')+'\"] .movie-source-paper')?.naturalWidth>0",arg=n)
        details=sheet.locator('.movie-ocr-reference');assert details.count()==1 and not details.evaluate('e=>e.open')
        details.locator('summary').click();assert f'Original synthetic content {n}.' in details.inner_text()
        details.locator('summary').click()
    normal=q.locator('section.sheet[data-page="movie-p028"]')
    assert normal.locator('.movie-source-paper').count()==0 and 'Original synthetic content 28.' in normal.inner_text()
    q.locator('#play').click();q.wait_for_function("!document.querySelector('#player').paused && document.querySelector('#player').currentTime>.1")
    ctx.set_offline(True);q.reload();q.wait_for_selector('.movie-source-paper')
    q.locator('.movie-source-paper').first.scroll_into_view_if_needed()
    q.wait_for_function("document.querySelector('.movie-source-paper')?.naturalWidth>0")
    assert not errors,errors
    print('PASS movie layout pages: original image, retained expandable OCR, unchanged normal text, audio and offline image',flush=True)
    br.close()
