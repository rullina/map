"""Desktop-only inspector checks, using the repository's Playwright dependency."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
d=Path(sys.argv[1]).resolve()
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    p=browser.new_page(viewport=dict(width=1400,height=1050))
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto((d/'Q06.html').as_uri())
    assert not errors,errors
    p.screenshot(path=d/'overview.png',full_page=True)
    def button(s):p.get_by_role('button',name=s,exact=True).click(timeout=3000)
    button('Eye level')
    p.screenshot(path=d/'downhill.png',full_page=True)
    button('Turn around')
    p.locator('#scale').click()
    assert '1:1' in p.locator('#scale').inner_text()
    p.screenshot(path=d/'reverse.png',full_page=True)
    p.locator('#scale').click()
    p.locator('#steep').click()
    assert '-9.22%' in p.locator('#rise').inner_text()
    p.screenshot(path=d/'service.png',full_page=True)
    for j in range(1,4):
        for k in 'ABC':
            button('Plan')
            button(k+str(j))
            assert k+str(j) in p.locator('#caption').inner_text()
            button('Eye level')
            assert 'Eye +1.72' in p.locator('#caption').inner_text()
    for option in p.locator('option').all_text_contents():
        p.locator('#road').select_option(label=option)
    p.locator('#built').uncheck()
    p.locator('#green').uncheck()
    assert not errors,errors
    print('Chrome offline OK. Nine sector plans and eye cameras, routes, layers, reverse and profile.')
    browser.close()
