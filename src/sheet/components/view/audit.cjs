const {chromium}=require('playwright')
const {mkdirSync,writeFileSync}=require('node:fs')
const assert=require('node:assert/strict')
const folder=__dirname+'/evidence'
mkdirSync(folder,{recursive:true})
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME})
 const results=[]
 try{
  for(const [width,height] of [[1368,768],[390,844]]){
   const page=await browser.newPage({viewport:{width,height},reducedMotion:'reduce'})
   page.setDefaultTimeout(5000)
   const errors=[]
   page.on('pageerror',e=>errors.push(e.message))
   const response=await page.goto('http://127.0.0.1:18731/pages/')
   assert.equal(response.status(),200)
   await page.waitForSelector('.rs-guild')
   await page.evaluate(require('axe-core').source)
   for(const id of ['sword_guild','ranoa_student']){
    await page.selectOption('#demo',id)
    await page.waitForSelector('#bar:not([inert])')
    await page.waitForFunction(name=>document.querySelector('.rs-identity h2')?.textContent.includes(name),id==='sword_guild'?'Dario':'Lina')
    for(const theme of ['light','dark']){
     if(await page.evaluate(()=>document.documentElement.dataset.theme)!==theme)await page.click('#theme')
     const file=id+'-'+width+'-'+theme
     await page.getByRole('tab',{name:id==='sword_guild'?'Skills & Combate':'Magias & Estilos'}).click()
     const summary=page.locator('.rs-card:visible summary').first()
     if(!await summary.evaluate(s=>s.parentElement.open))await summary.click()
     await page.mouse.move(1,1)
     await page.evaluate(()=>{document.activeElement.blur();scrollTo(0,0)})
     await page.screenshot({path:folder+'/'+file+'.png',fullPage:true})
     const result=await page.evaluate(async()=>{
      const rect=s=>document.querySelector(s).getBoundingClientRect()
      const count=s=>document.querySelectorAll(s).length
      const audit=await axe.run('.sheet-grid',{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21aa']}})
      return {theme:document.documentElement.dataset.theme,overflow:document.documentElement.scrollWidth-innerWidth,
       ratio:rect('.rs-portrait').width/rect('.rs-portrait').height,sidebar:rect('.rs-guild').width/rect('.sheet-grid').width,
       stats:count('.rs-stat'),seals:count('.ranoa-seal'),frames:count('.ranoa-frame'),banner:count('.rs-ribbon'),
       meters:count('.rs-pool meter'),steps:count('.rs-steps button'),inputs:count('.sheet-grid :is(input,textarea,select)'),
       animation:getComputedStyle(document.querySelector('.ranoa-circle')).animationName,
       violations:audit.violations.map(v=>[v.id,v.nodes[0].target]),incomplete:audit.incomplete.map(v=>v.id)}
     })
     await summary.press('Enter')
     assert(!await summary.evaluate(s=>s.parentElement.open))
     await summary.press('Enter')
     assert(await summary.evaluate(s=>s.parentElement.open))
     const chip=page.locator('.rs-traits button').first()
     await chip.focus()
     assert(await page.locator('.rs-tip').first().isVisible())
     if(id==='sword_guild' && theme==='light' && width===390)
       await page.locator('.rs-tip').first().screenshot({path:folder+'/tooltip.png'})
     await chip.press('Escape')
     assert(await page.locator('.rs-tip').first().isHidden())
     await page.locator('[role=tab]').first().press('ArrowRight')
     assert(await page.getByRole('tab',{name:'Magias & Estilos'}).evaluate(n=>n===document.activeElement && getComputedStyle(n).outlineStyle==='solid'))
     if(id==='ranoa_student' && theme==='dark' && width===1368)
       await page.locator('[role=tab][aria-selected=true]').screenshot({path:folder+'/focus.png'})
     const overflows=[]
     for(const tab of await page.getByRole('tab').all()){
      await tab.click()
      overflows.push(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth))
     }
     results.push({file,...result,overflows})
     console.log(file, result.overflow, result.ratio, result.violations,overflows)
     assert.equal(theme,result.theme)
     assert.deepEqual(errors,[])
    }
   }
   await page.close()
  }
  writeFileSync(folder+'/results.json',JSON.stringify(results,null,2))
  assert(results.every(r=>!r.overflow && !r.overflows.some(Boolean) && !r.inputs && r.animation==='none' && !r.violations.length && Math.abs(r.ratio-.75)<.001))
 }finally{await browser.close()}
})()
