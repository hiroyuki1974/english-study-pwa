import os
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    browser=getattr(p,os.environ['BROWSER']).launch()
    for ua,w,mode,size in [
        ('Mozilla/5.0 (Linux; Android 12; BOOX Go7) Chrome/132.0.0.0 Mobile Safari/537.36',600,'large','20px'),
        ('Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148',390,'standard','15px'),
        ('Mozilla/5.0 (Linux; Android 12; BOOX Palma2) Chrome/132.0.0.0 Mobile Safari/537.36',360,'large','20px')]:
        ctx=browser.new_context(user_agent=ua,viewport={'width':w,'height':800})
        q=ctx.new_page();errors=[];q.on('pageerror',lambda e:errors.append(str(e)))
        q.goto(os.environ['PWA_TEST_URL']);q.wait_for_function('!!navigator.serviceWorker.controller')
        assert q.locator('.version').inner_text()=='v1.4'
        assert q.locator('html').get_attribute('data-shelf-size')==mode
        assert q.locator('body').evaluate('e=>getComputedStyle(e).fontSize')==size
        if mode=='large':
            assert q.locator('#import').evaluate('e=>e.getBoundingClientRect().height')>=48
            assert q.locator('.muted').first.evaluate('e=>parseFloat(getComputedStyle(e).fontSize)')>=16
        assert q.evaluate('document.documentElement.scrollWidth<=innerWidth')
        q.locator('#settings summary').click();q.locator('#shelfSize').select_option('extra')
        assert q.locator('body').evaluate('e=>getComputedStyle(e).fontSize')=='23px'
        assert q.evaluate('document.documentElement.scrollWidth<=innerWidth')
        q.reload();assert q.locator('html').get_attribute('data-shelf-size')=='extra'
        q.locator('#settings summary').click();q.locator('#shelfSize').select_option('auto')
        assert q.locator('html').get_attribute('data-shelf-size')==mode
        ctx.set_offline(True);q.reload()
        assert q.locator('.version').inner_text()=='v1.4'
        assert q.locator('html').get_attribute('data-shelf-size')==mode
        assert not errors,errors
        ctx.close()
        print('PASS',mode,w,size,'size setting, persistence, no overflow, offline',flush=True)
    browser.close()
