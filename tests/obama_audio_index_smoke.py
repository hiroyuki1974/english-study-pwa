# Synthetic fixtures, not actual book content.
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
prefix=Path('/tmp/qa/quality_smoke.py').read_text().split("book=core('qa-quality'",1)[0]
assert 'def package(book,editorial):' in prefix and 'with sync_playwright()' not in prefix
scope={};exec(compile(prefix,'fixture','exec'),scope)
book=scope['core']('obama-speeches','Synthetic paired audio and index')
book['book']['pdf_page_count']=195
book['assets'].append({'id':'audio2','kind':'audio','mime_type':'audio/wav','embed_key':'AUD2'})
for num,role,title,unit in [
 (20,'english','Synthetic chapter CD1-01 英文','u1'),
 (21,'translation','Synthetic chapter CD1-01 訳・語句','u1'),
 (22,'english','Synthetic chapter CD2-01 英文','u1'),
 (23,'translation','Synthetic chapter CD2-01 訳・語句','u1'),
 (186,'index','索引・巻末','u2'),(195,'index','索引・巻末','u2')]:
    pg='p'+str(num);bid='b'+str(num)
    book['pages'].append({'id':pg,'number':num,'paper_asset_id':'image','block_ids':[bid],'unit_ids':[unit],'text_policy':'paper_first' if num>=186 else 'text','title':title})
    book['blocks'].append({'id':bid,'role':role,'page_ids':[pg],'paragraphs':[{'text':'Synthetic OCR index text.' if num>=186 else 'Original synthetic body.'}],'display_policy':'text','quality':'verified','unit_id':unit})
book['units']=[{'id':u,'title':'Synthetic '+u,'kind':'lesson','page_ids':[p['id'] for p in book['pages'] if u in p['unit_ids']],'block_ids':[b['id'] for b in book['blocks'] if b['unit_id']==u],'track_ids':['CD1-01','CD2-01'] if u=='u1' else []} for u in ('u1','u2')]
book['tracks']=[{'id':'CD1-01','title':'Synthetic tone 1','unit_id':'u1','role':'main','asset_id':'audio','source_track_label':'CD1-01'},{'id':'CD2-01','title':'Synthetic tone 2','unit_id':'u1','role':'main','asset_id':'audio2','source_track_label':'CD2-01'}]
pkg=scope['package'](book,{'speakers':{},'sentence_spans':[],'sentence_cues':[],'printed_pages':{},'toc_groups':[]})
with sync_playwright() as p:
    br=getattr(p,os.environ.get('BROWSER','chromium')).launch()
    ctx=br.new_context(viewport={'width':390,'height':844});q=ctx.new_page();q.set_default_timeout(20000);errors=[];q.on('pageerror',lambda e:errors.append(str(e)))
    q.goto(os.environ.get('QA_URL','http://127.0.0.1:8767/'));q.wait_for_function("navigator.serviceWorker.controller !== null")
    q.locator('#registration').evaluate('(e)=>e.open=true');q.locator('#file').set_input_files(pkg);q.locator('#import').click();q.wait_for_function("document.querySelector('#status').textContent==='処理完了'")
    q.locator('article a').click();q.wait_for_function("document.documentElement.dataset.obamaReader==='true'");q.locator('#textBtn').click()
    for n,expected in [(20,'CD1-01'),(21,'CD1-01'),(22,'CD2-01'),(23,'CD2-01')]:
        sheet=q.locator(f'section.sheet[data-page="p{n}"]')
        assert sheet.locator('.reader-inline-audio').get_attribute('data-audio-scope')=='page'
        assert sheet.locator('.reader-inline-track').get_attribute('data-play-track')==expected
    q.locator('section.sheet[data-page="p23"] .reader-inline-track').click()
    q.wait_for_function("document.querySelector('#track').value==='CD2-01'&&!document.querySelector('#player').paused")
    print('PASS explicit disc/track title matches both paired pages and selects corresponding recording',flush=True)
    for n in (186,195):
        sheet=q.locator(f'section.sheet[data-page="p{n}"]')
        assert sheet.locator('details.obama-ocr-reference').count()==1
        assert not sheet.locator('details.obama-ocr-reference').evaluate('e=>e.open')
        sheet.locator('summary').click()
        assert 'Synthetic OCR index text.' in sheet.inner_text()
        sheet.locator('summary').click()
    q.locator('section.sheet[data-page="p186"] .reader-paper-open').click()
    q.locator('section.sheet[data-page="p186"] img.paper-image').scroll_into_view_if_needed()
    q.wait_for_function("document.querySelector('section.sheet[data-page=\"p186\"] img.paper-image')?.naturalWidth>0")
    print('PASS paper-first index guidance retains expandable OCR and opens original page',flush=True)
    assert not errors,errors
    br.close()
