const {chromium}=require('playwright');
const {pathToFileURL}=require('url'),path=require('path'),assert=require('assert');
(async()=>{
  const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader','--disable-background-networking']});
  try {
    const page=await browser.newPage({viewport:{width:1450,height:850}});
    page.setDefaultTimeout(15000);
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    await page.context().setOffline(true);
    await page.goto(pathToFileURL(path.resolve(process.argv[2]||'outputs/Tavda-Atlas','index.html')).href);
    await page.locator('#status').click();
    for (const i of [0,1,2]){
      await page.locator('[data-do="progress:'+i+'"]').click();
      const n=await page.locator('#overlay .next').count()-10;
      console.log('Tracked',i,n);assert.strictEqual(n,[7,20,14][i]);
    }
    await page.keyboard.press('Escape');
    await page.locator('[data-do=fly]').click();
    await page.keyboard.down('ArrowDown');
    await page.waitForFunction(()=>drone.position.z>-300);
    await page.keyboard.up('ArrowDown');
    await page.screenshot({path:'outputs/Atlas-Flight.png'});
    await page.keyboard.press('Escape');
    assert.ok(await page.evaluate(()=>!flight&&!flyingRig.children.length));
    await page.locator('[data-do=fly]').click();
    // Simulate directional input via the game's continuous controls. No coordinate edits.
    const r=await page.evaluate(()=>{
      let i=0;
      while(flight&&i++<5000){
        const diff=targetGate.position.clone().sub(drone.position);
        held.clear();
        if(Math.abs(diff.x) > 12)held.add(diff.x>0?'d':'a');
        if(Math.abs(diff.z) > 12)held.add(diff.z>0?'s':'w');
        advanceFlight(1/60,i*1000/60);
      }
      return [waypoint,flight,elapsed,modal.open,modal.querySelector('h2')?.textContent];
    });
    console.log(r,errors);assert.strictEqual(r[0],5);assert.strictEqual(r[1],false);assert.strictEqual(r[3],true);assert.strictEqual(errors.length,0);
    await page.locator('[data-do="fly"]:visible').last().click();
    await page.keyboard.press('Escape');
    await page.locator('[data-do="mode:graph"]').click();await page.locator('[data-id="E01"]').click();
    assert.strictEqual(await page.evaluate(()=>focus),'E01');
    await page.locator('[data-id="E05"]').click();await page.locator('[data-do="lab:E05"]').first().click();
    assert.strictEqual(await page.evaluate(()=>mode),'lab');
    console.log('PASS movement, landing, route, restart, graph and research.');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
