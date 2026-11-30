# Original synthetic data only; exercise long TOC rows and missing legacy chart correction.
from pathlib import Path
import os
from playwright.sync_api import sync_playwright
prefix=Path('/tmp/qa/quality_smoke.py').read_text().split("book=core('qa-quality'",1)[0]
assert 'def package(book,editorial):' in prefix and 'with sync_playwright()' not in prefix
scope={};exec(compile(prefix,'synthetic_fixture','exec'),scope)
book=scope['core']('listening-a-plus','QA rating and long TOC')
book['book']['pdf_page_count']=149
nums=[8,9,139,149]
ids=['qa-toc-8','qa-toc-9','BOOK01_P139_B008','BOOK01_P149_B014']
for n,bid in zip(nums,ids):
    pg='p'+str(n)
    book['pages'].append({'id':pg,'number':n,'paper_asset_id':'image','block_ids':[bid],'unit_ids':['u1'],'text_policy':'text'})
    book['blocks'].append({'id':bid,'role':'other','page_ids':[pg],'paragraphs':[{'text':'SYNTHETIC BROKEN RATING OCR' if n>9 else 'Synthetic TOC'}],'display_policy':'text','quality':'verified','unit_id':'u1'})
book['units']=[{'id':'u1','title':'Synthetic chapter','kind':'lesson','page_ids':[p['id'] for p in book['pages']],'block_ids':ids,'track_ids':['t1']}]
book['tracks']=[{'id':'t1','title':'Original QA tone','unit_id':'u1','role':'main','asset_id':'audio','source_track_label':'1'}]
groups=[{'section':'合成テスト目次','items':[{'page':n,'title':f'Question {i+1} — 長い日本語の目次見出しを複数行に折り返すための合成テスト文章です。 Original synthetic long title for responsive layout.'} for i,n in enumerate(nums)]}]
package=scope['package'](book,{'speakers':{},'sentence_spans':[],'sentence_cues':[],'printed_pages':{},'toc_groups':[],'quality_display':{'blocks':{},'gloss_blocks':{},'toc_pages':{'8':groups,'9':groups},'text_edits':{},'image_first_pages':[]}})
with sync_playwright() as p:
    br=getattr(p,os.environ.get('BROWSER','chromium')).launch()
    ctx=br.new_context(viewport={'width':390,'height':844});q=ctx.new_page();q.set_default_timeout(20000);errors=[];q.on('pageerror',lambda e:errors.append(str(e)))
    q.goto(os.environ.get('QA_URL','http://127.0.0.1:8767/'));q.wait_for_function("navigator.serviceWorker.controller !== null")
    q.locator('#registration').evaluate('(e)=>e.open=true');q.locator('#file').set_input_files(package);q.locator('#import').click()
    q.wait_for_function("document.querySelector('#status').textContent==='処理完了'")
    q.locator('article a').click();q.wait_for_function("document.documentElement.dataset.qualityReader==='true'");q.locator('#textBtn').click()
    for n in (139,149):
        sheet=q.locator(f'section.sheet[data-page="p{n}"]')
        fig=sheet.locator('.quality-source-figure')
        assert fig.count()==1
        assert 'SYNTHETIC BROKEN RATING OCR' not in sheet.inner_text()
        fig.locator('summary').click();fig.locator('img').scroll_into_view_if_needed()
        q.wait_for_function("(n)=>document.querySelector('section.sheet[data-page=\"p'+n+'\"] .quality-source-figure img')?.naturalWidth>0",arg=n)
    print('PASS two missing chart blocks display expandable original-source figure',flush=True)
    for width in (320,390,760):
        q.set_viewport_size({'width':width,'height':844})
        q.wait_for_timeout(250)
        results=q.locator('.quality-source-toc').evaluate_all("""groups=>groups.map(g=>{const rows=[...g.querySelectorAll('button')];let prev=null;return rows.map(b=>{const r=b.getBoundingClientRect(),t=b.querySelector('.quality-toc-title').getBoundingClientRect(),f=b.querySelector('.quality-toc-page').getBoundingClientRect(),ok=r.height>0&&(!prev||r.top>=prev.bottom-1)&&t.top>=r.top-1&&t.bottom<=r.bottom+1&&t.right<=f.left+1&&f.right<=r.right+1;prev=r;return ok})})""")
        assert len(results)==2 and all(len(x)==4 and all(x) for x in results),(width,results)
    print('PASS long TOC rows have no overlap at 320, 390 and 760 CSS pixels',flush=True)
    assert not errors,errors
    br.close()
