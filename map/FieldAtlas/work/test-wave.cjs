const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('path'),{pathToFileURL}=require('url');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--enable-unsafe-swiftshader','--disable-background-networking']});
 try{
 const page=await browser.newPage({viewport:{width:1500,height:924}}),issues=[];
 await page.context().setOffline(true);
 page.on('pageerror',e=>issues.push(e.message));page.on('console',m=>{if(m.type()==='error')issues.push(m.text().slice(0,350))});page.on('request',r=>{if(/^https?:/.test(r.url()))issues.push(r.url())});
 const open=f=>page.goto(pathToFileURL(path.resolve(process.argv[2],f)).href);
 const change=async(id,n)=>page.locator('#'+id).evaluate((e,n)=>{e.value=n;e.dispatchEvent(new Event('input'))},n);
 await open('A03.html');
 for(const id of ['north','east']){
 await page.click('#'+id);await change('distance',128);console.log(await page.innerText('#probe'));assert.ok(!(await page.innerText('#probe')).includes('NaN'));
 const inside=await page.locator('polyline').evaluate(g=>Array.from(g.points).every(p=>p.y>0&&p.y<280));assert.ok(inside);await page.click('#scale');await page.click('#scale');
 await page.locator('#distance').press('End');
 assert.ok((await page.innerText('#probe')).startsWith(id==='north'?'182.41 m':'319.09 m'));
 }
 await open('E15.html');assert.ok(await page.locator('canvas').count());
 await open('E16.html');assert.match(await page.textContent('#level'),/32.019084/);await page.click('#phase');await change('rim',5);assert.match(await page.textContent('#level'),/Ice.*20.0/);
 await page.click('#phase');assert.match(await page.textContent('#level'),/32.004084/);assert.match(await page.innerText('#result'),/1.80/);await change('rim',0);await change('rim',30);assert.match(await page.textContent('#level'),/Empty/);
 assert.equal(await page.isDisabled('#phase'),true);
 await page.click('#reset');assert.equal(await page.isEnabled('#phase'),true);
 assert.match(await page.textContent('#level'),/32.019084/);
 await open('index.html');const click=id=>page.locator('[data-do="'+id+'"]').first().click();
 const ready=()=>page.waitForFunction(()=>activeModel&&$('loading').hidden);
 const snap=async()=>page.evaluate(async()=>{await new Promise(requestAnimationFrame);renderer.render(scene,camera);return renderer.domElement.toDataURL()});
 await click('mode:model');await ready();
 for(const id of ['house57','tree']){
 await click('model:'+id);await ready();
 for(let i of [0,1,2,3]){await click('pose:'+i);assert.equal(await page.evaluate(()=>camera.fov),await page.evaluate(i=>ANNEX.poses[selected][i].fov,i))}
 await click('pose:2');const dry=await snap();
 for(const e of id==='tree'?['autumn']:['snow','mud']){
 await click('effect:'+e);const wet=await snap();assert.ok(dry!==wet,e);await page.screenshot({path:'outputs/Atlas-'+e+'.png'});
 await change('amount',35);await click('effect:original');assert.ok(dry===await snap(),e+' reset');console.log(e,'changed and restored exactly');
 }
 }
 await click('mode:lab');assert.ok(await page.locator('#sunChart').evaluate(c=>c.width>250));assert.deepEqual(issues,[]);console.log('PASS profiles, snow tracks page, pool, poses, surface previews and sun chart');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
