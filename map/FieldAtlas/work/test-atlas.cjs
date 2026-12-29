const {chromium}=require('playwright');
const {pathToFileURL}=require('url'),path=require('path'),fs=require('fs'),assert=require('assert');
const root=process.argv[2]||'outputs/Tavda-Atlas', full=process.argv.includes('--all');
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader','--no-first-run','--disable-background-networking']});
  const issues=[],requests=[];
  try{
    const page=await browser.newPage({viewport:{width:1540,height:930},acceptDownloads:true});
    page.setDefaultTimeout(35000);
    page.on('pageerror',e=>{console.error(e.message);issues.push(e.message);});
    page.on('console',m=>{if(m.type()==='error') {console.error(m.text().slice(0,180));issues.push(m.text());}});
    page.on('request',r=>{if(/^https?:/.test(r.url()))requests.push(r.url());});
    await page.context().setOffline(true);
    const shot=async name=>{await page.waitForTimeout(520);await page.screenshot({path:'outputs/Atlas-'+name+'.png'});};
    const click=async a=>page.locator('[data-do="'+a+'"]:visible').first().click();
    const ready=()=>page.waitForFunction(()=>document.getElementById('loading').hidden&&typeof selected!=='undefined'&&(mode!=='model'||activeModel),null,{timeout:24000});
    await page.goto(pathToFileURL(path.resolve(root,'index.html')).href);
    await ready();await shot('District');
    console.log('Initial',await page.evaluate(()=>[mode,selected,markers.filter(m=>!m.b.hidden).map(m=>m.id),renderer.info.render.triangles]));
    await click('mode:graph');await shot('Mind-map');
    console.log('Graph',await page.evaluate(()=>markers.filter(m=>!m.b.hidden).map(m=>m.id)));
    await click('mode:model');await ready();await shot('Kirova');
    console.log('Model',await page.evaluate(()=>activeModel.children.length));
    await click('mode:lab');await shot('Light');
    await click('day:2');await shot('December');
    console.log('Light',await page.evaluate(()=>[$('elevation').textContent,$('azimuth').textContent,$('shadow').textContent]));
    if(!full)return;
    for(const id of await page.evaluate(()=>labs)){
      await click('lab:'+id);await click('report');assert.ok((await page.locator('#overlay').textContent()).length>1200);await click('close');
    }
    await page.locator('#scrub').press('Home');
    assert.strictEqual(await page.locator('#shadow').textContent(),'No sun');
    await click('mode:graph');await page.locator('[data-id=fire59]').click();await page.locator('[data-id=house57]').click();await click('model:house57');
    await ready();await shot('Yard');
    for(const id of await page.evaluate(()=>models)){
      await click('model:'+id);await ready();
      const stats=await page.evaluate(()=>[selected,activeModel.children.length,activeModel.children.reduce((s,n)=>s+n.geometry.index.count/3,0),activeModel.userData.triangles]);
      console.log(stats);assert.strictEqual(id,stats[0]);assert.strictEqual(stats[2],stats[3]);
      if(id==='tree'||id==='motorcycle')await shot(id);
      if(id==='tree'){await click('leaves');assert.ok(await page.evaluate(()=>activeModel.children.some(m=>!m.visible)));await click('leaves');}
    }
    await click('wire');await click('wire');await click('spin');await click('spin');
    await click('mode:map');await click('squares');await shot('Squares');
    console.log('Square pins',await page.locator('.square:visible').count());
    assert.strictEqual(await page.locator('.square').count(),25);
    await page.locator('[data-id=Q32]').click();
    assert.strictEqual(await page.evaluate(()=>selected),'Q32');
    assert.strictEqual(await page.evaluate(()=>DISTRICT.buildings.filter(b=>b.cell==='Q32').length),31);
    await page.locator('[data-id=Q02]').click();
    await page.locator('#lookup').click();await page.locator('#query').fill('59 Kirova');await page.locator('#query').press('Enter');
    await ready();assert.strictEqual(await page.evaluate(()=>selected),'fire59');
    await click('compare');await page.locator('#compare').press('End');await click('close');
    await click('expand');await page.keyboard.press('ArrowRight');await click('close');
    await click('write');await page.locator('#noteText').fill('QA note');
    await page.reload();await ready();await click('write');assert.strictEqual(await page.locator('#noteText').inputValue(),'QA note');
    for(let i=0;i<8;i++){
      await page.locator('#route').click();await click('visit:'+i);await ready();
      await click('quiz:'+i);const k=await page.evaluate(i=>routeStops[i][4],i);
      await click('answer:'+((k+1)%3));assert.strictEqual(await page.evaluate(()=>stamps.length),i);
      await click('answer:'+k);await click('close');
    }
    await page.locator('#route').click();const download=page.waitForEvent('download');
    await page.locator('#overlay [data-do=export]').click();
    const review=JSON.parse(fs.readFileSync(await (await download).path()));
    assert.strictEqual(review.reviews[0].text,'QA note');assert.strictEqual(review.routeStamps.length,8);
    await click('close');
    await page.setViewportSize({width:1280,height:720});await page.locator('#brand').click();await shot('Compact');
    await click('mode:graph');await shot('Compact-Graph');
    const check=await page.evaluate(async()=>{
      const images=new Set(Object.values(cards).flatMap(c=>c.images.map(m=>m.path)));
      for(const src of images){const im=new Image();im.src=src;await im.decode();}
      return {images:images.size,visits:visits.length,stamps:stamps.length,cells:CELLS.length};
    });console.log('Checks',check);
    assert.strictEqual(issues.length,0);assert.strictEqual(requests.length,0);
    console.log('PASS: all models, reports, clock, notes, checkpoints, photos, offline');
  }finally{console.log('Issues',issues.length,'network requests',requests.length);await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
