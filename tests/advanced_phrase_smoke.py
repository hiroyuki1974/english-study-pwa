# Synthetic source-bound grammar note fixture only; no actual textbook content.
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
prefix=Path('/tmp/qa/quality_smoke.py').read_text().split("book=core('qa-quality'",1)[0]
scope={};exec(compile(prefix,'fixture','exec'),scope)
book=scope['core']('advanced-1100','Synthetic phrase note reference')
book['book']['pdf_page_count']=490
affected='BOOK03_P051_B007'
for num in (51,53):
    pg=f'adv1100-p{num:03}';aid=f'adv1100-paper-{num:03}';bid=affected if num==51 else 'QA_NORMAL_GRAMMAR'
    book['assets'].append({'id':aid,'kind':'paper_image','mime_type':'image/png','embed_key':aid})
    book['pages'].append({'id':pg,'number':num,'paper_asset_id':aid,'block_ids':[bid],'unit_ids':['u1'],'text_policy':'text'})
    book['blocks'].append({'id':bid,'role':'explanation','source_role':'grammar','page_ids':[pg],'paragraphs':[{'text':f'Original synthetic phrase note {num}.'}],'display_policy':'text','quality':'legacy_OCR_unreviewed','unit_id':'u1'})
book['units']=[{'id':'u1','title':'Synthetic lesson','kind':'lesson','page_ids':[p['id'] for p in book['pages']],'block_ids':[b['id'] for b in book['blocks']],'track_ids':['t1']}]
book['tracks']=[{'id':'t1','title':'Original synthetic tone','unit_id':'u1','role':'main','asset_id':'audio','source_track_label':'1'}]
repair={affected:{'role':'explanation','parts':[{'text':'1.1'},{'text':'Original synthetic phrase note 51.'}]},'QA_NORMAL_GRAMMAR':{'role':'explanation','parts':[{'text':'Original synthetic phrase note 53.'}]}}
pkg=scope['package'](book,{'speakers':{},'sentence_spans':[],'sentence_cues':[],'printed_pages':{},'toc_groups':[],'quality_display':{'blocks':repair,'gloss_blocks':{},'toc_pages':{},'text_edits':{},'image_first_pages':[]}})
with sync_playwright() as p:
    br=getattr(p,os.environ.get('BROWSER','chromium')).launch()
    ctx=br.new_context(viewport={'width':390,'height':844});q=ctx.new_page();q.set_default_timeout(20000);errors=[];q.on('pageerror',lambda e:errors.append(str(e)))
    q.goto(os.environ.get('QA_URL','http://127.0.0.1:8767/'));q.wait_for_function("navigator.serviceWorker.controller !== null")
    q.locator('#registration').evaluate('(e)=>e.open=true');q.locator('#file').set_input_files(pkg);q.locator('#import').click();q.wait_for_function("document.querySelector('#status').textContent==='処理完了'")
    q.locator('article a').click();q.wait_for_selector('#bookTitle');q.locator('#textBtn').click()
    sheet=q.locator('section.sheet[data-page="adv1100-p051"]')
    ref=sheet.locator('.advanced-phrase-reference');assert ref.count()==1
    details=ref.locator('.advanced-phrase-ocr');assert details.count()==1 and not details.evaluate('e=>e.open')
    details.locator('summary').click();assert 'Original synthetic phrase note 51.' in details.inner_text();assert '1.1' in details.inner_text()
    details.locator('summary').click()
    normal=q.locator('section.sheet[data-page="adv1100-p053"]')
    assert normal.locator('.advanced-phrase-reference').count()==0 and 'Original synthetic phrase note 53.' in normal.inner_text()
    ref.locator('.quality-paper-button').click()
    img=q.locator('section.sheet[data-page="adv1100-p051"] img.paper-image');img.scroll_into_view_if_needed()
    q.wait_for_function("document.querySelector('section.sheet[data-page=\"adv1100-p051\"] img.paper-image')?.naturalWidth>0")
    ctx.set_offline(True);q.reload();q.wait_for_selector('#bookTitle')
    q.locator('#textBtn').click();q.locator('.advanced-phrase-reference .quality-paper-button').click()
    q.locator('section.sheet[data-page="adv1100-p051"] img.paper-image').scroll_into_view_if_needed()
    q.wait_for_function("document.querySelector('section.sheet[data-page=\"adv1100-p051\"] img.paper-image')?.naturalWidth>0")
    assert not errors,errors
    print('PASS affected Advanced grammar block retains exact text, opens correct original page offline; normal block unchanged',flush=True)
    br.close()
