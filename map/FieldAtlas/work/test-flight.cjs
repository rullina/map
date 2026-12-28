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
    const rows=await page.evaluate(()=>ANNEX.ledger);
    const counts=['Unity','inspection','review','hold'].map(state=>rows.filter(r=>r.state===state).length);
    assert.strictEqual(counts[0],1);
    assert.strictEqual(counts.reduce((a,b)=>a+b),rows.length);
    assert.strictEqual(new Set(rows.map(r=>r.id)).size,rows.length);
    for(const r of rows)assert.strictEqual(r.matched,['Unity','inspection'].includes(r.state));
    const progress=await page.innerText('#overlay');
    assert.ok(progress.includes(rows.length+' Model16 records from '+new Set(rows.map(r=>r.team)).size+' handoffs'));
    assert.ok(progress.includes('Optional inspections · '+counts[1]+'.'));
    for (const i of [0,1,2]){
      const button=page.locator('[data-do="progress:'+i+'"]');
      await button.focus();
      await page.keyboard.press(i===1?'Space':'Enter');
      assert.ok(await button.evaluate(b=>b===document.activeElement));
      assert.strictEqual(await button.getAttribute('aria-pressed'),'true');
      assert.strictEqual(await page.locator('#ledgerFilters [aria-pressed="true"]').count(),1);
      if(i===1 && counts[2]===0)assert.match(await page.innerText('#ledgerRows'),/No drafts/i);
      const n=await page.locator('#overlay .ledgerRow').count();
      console.log('Tracked',i,n);assert.strictEqual(n,[counts[0]+counts[1],counts[2],counts[3]][i]);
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
