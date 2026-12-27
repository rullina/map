// Run with Node and Playwright on the desktop. Chrome runs offline in its own profile.
const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const {resolve} = require('node:path');
const {chromium} = require('playwright');
const url = pathToFileURL(resolve(__dirname, '../../../docs/District19/Walkthrough.html')).href;

async function run() {
  const browser = await chromium.launch(process.env.CHROMIUM
    ? {executablePath: process.env.CHROMIUM} : {channel:'chrome'});
  try {
    const context = await browser.newContext({
      offline:true, acceptDownloads:true, viewport:{width:1366,height:900}
    });
    const errors = [];
    context.on('request', request => {
      if (request.url() !== url && !request.url().startsWith('blob:')) errors.push(request.url());
    });
    const p = await context.newPage();
    p.setDefaultTimeout(10000);
    p.on('pageerror', e => errors.push(String(e)));
    p.on('console', m => { if (m.type()==='error') errors.push(m.text()); });
    const click = selector => p.locator(selector).click();
    const check = label => p.getByLabel(label, {exact:true});
    const exportReview = async () => {
      const wait = p.waitForEvent('download');
      await click('#export');
      const dl = await wait;
      const chunks = [];
      for await (const part of await dl.createReadStream()) chunks.push(part);
      return JSON.parse(Buffer.concat(chunks).toString('utf8'));
    };
    const load = async (data, accept) => {
      if (accept!==undefined) p.once('dialog', d=>accept ? d.accept() : d.dismiss());
      await p.setInputFiles('#file', {
        name:'review.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(data))
      });
      if(accept===true) await p.getByText(/Review loaded/).waitFor();
      if(accept===undefined) await p.getByText(/Could not open/).waitFor();
    };
    await p.goto(url);
    assert.equal(await p.locator('#map text').count(),24);
    assert.equal(await p.locator('#list button').count(),7);
    assert.equal(await p.locator('.check select').count(),6);
    assert(await check('Collision').isDisabled());
    assert((await p.locator('.check select').evaluateAll(els=>els.map(x=>x.value))).every(x=>x==='Untested'));
    assert.match(await p.innerText('.pose'),/Tab → Routes → Kirova/);
    for (const width of [1024,1280,1600]) {
      await p.setViewportSize({width,height:900});
      assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    }
    if(process.env.PREVIEW) await p.screenshot({path:process.env.PREVIEW,fullPage:true});
    await p.fill('#build','Synthetic test build');
    await p.fill('#resolution','1600 × 900');
    await p.fill('#date','2026-12-27');
    await p.fill('#light','Test only');
    await check('Keyboard').focus();
    await p.keyboard.press('ArrowDown');
    await p.keyboard.press('Enter');
    assert.equal(await check('Keyboard').inputValue(),'Checked');
    await check('Mouse').selectOption('Problem');
    await p.fill('#notes','Test path with <markup> & Unicode ↔');
    await click('#next');
    assert.match(await p.innerText('h1'),/Q02 to Q03/);
    await click('#prev');
    assert.match(await p.inputValue('#notes'),/Unicode/);
    const add = async (type,priority,description) => {
      await click('#new');
      await p.selectOption('[name=category]',type);
      await p.selectOption('[name=priority]',priority);
      await p.fill('[name=steps]','Test steps');
      await p.fill('[name=actual]',description);
      await p.fill('[name=expected]','Test expectation');
      await click('#entry .primary');
    };
    await add('Movement','P2 · Medium','Test motion');
    await add('Visual','P1 · High','<img src=x onerror=alert(1)>');
    await click('#findings');
    assert.equal(await p.locator('#cards img').count(),0);
    assert.match(await p.locator('.finding').first().innerText(),/Visual/);
    await click('[data-edit="0"]');
    await p.fill('[name=actual]','Edited motion');
    await click('#entry .primary');
    await click('[data-stop=I01]');
    assert.match(await p.innerText('.pose'),/F6.*Home/);
    assert(await check('Collision').isEnabled());
    await check('Collision').selectOption('Blocked');
    await click('#browse');
    const parcelCount=JSON.parse(await p.textContent('#inspections')).objects.length;
    assert.equal(await p.locator('#results button').count(),364+parcelCount);
    await p.selectOption('#kind','Property');
    assert.equal(await p.locator('#results button').count(),parcelCount);
    await p.selectOption('#kind','Crossing');
    assert.equal(await p.locator('#results button').count(),328);
    await p.selectOption('#cell','Q06');
    await p.fill('#query','135152562');
    assert.equal(await p.locator('#results button').count(),6);
    await p.selectOption('#cell','');
    await p.fill('#query','X074-');
    await click('#results button');
    assert.match(await p.innerText('.pose'),/Q21.*Q07/);
    await check('Visibility').selectOption('Checked');
    await click('#summary');
    await p.fill('#priority','Synthetic owner input for test');
    await p.fill('#gaps','Synthetic follow-up');
    const saved = await exportReview();
    assert.equal(saved.book.route.length,8);
    assert.equal(saved.book.run.build,'Synthetic test build');
    assert.equal(saved.book.route[0].checks[1],'Problem');
    assert.equal(saved.book.route[6].checks[5],'Blocked');
    assert.equal(saved.stops.at(-1).source.sign,-1);
    assert.equal(saved.rankedFindings[1].actual,'Edited motion');
    assert.match(saved.summary,/Untested/);
    assert.match(saved.summary,/1 of 328/);
    assert.match(saved.summary,/Synthetic owner/);
    await p.reload();
    assert.equal(await p.inputValue('#build'),'');
    await load(saved,true);
    assert.deepEqual(await exportReview(),saved);
    await p.fill('#build','Keep my edits');
    await load(saved,false);
    assert.equal(await p.inputValue('#build'),'Keep my edits');
    for(const change of [
      d=>d.base='other',d=>d.book.route[0].checks[5]='Checked',
      d=>d.book.route[7].id='R01',d=>d.book.findings[0].id='NO',
      d=>d.book.findings[0].category='<script>'
    ]) {
      const malformed=structuredClone(saved);
      change(malformed);
      await p.fill('#light','Change '+Math.random());
      await load(malformed);
      assert.equal(await p.inputValue('#build'),'Keep my edits');
    }
    await click('#findings');
    p.once('dialog',d=>d.accept());
    await click('[data-delete="0"]');
    assert.equal(await p.locator('.finding').count(),1);
    await click('#properties');
    await p.fill('#ownerDecision','Synthetic decision <b>fixture</b>');
    await click('#properties');
    const properties=await exportReview();
    assert.equal(properties.book.route.length,8+parcelCount);
    assert.equal(properties.book.route[8].ownerDecision,'Synthetic decision <b>fixture</b>');
    assert.equal(properties.book.route[8].checks[0],'Untested');
    await load(properties,true);
    assert.deepEqual(await exportReview(),properties);
    assert.deepEqual(await p.evaluate(()=>[localStorage.length,sessionStorage.length]),[0,0]);
    assert.deepEqual(errors,[]);
    console.log('PASS · Chrome '+browser.version()+' offline · 36 presets, dynamic property route, 328 legs, desktop input, findings, summary, JSON round trip, rejected imports and isolated storage');
  } finally {
    await browser.close();
  }
}
run().catch(e=>{ console.error(e); process.exitCode=1; });
