const { chromium } = require('playwright')
const axe = require('axe-core')
const assert = require('node:assert/strict')
const { gzipSync } = require('node:zlib')
const fs = require('node:fs')
const path = require('node:path')
const accessibility = !process.argv.includes('--perf')
const performanceChecks = !process.argv.includes('--a11y')
assert.ok(accessibility || performanceChecks, 'Escolha um modo por execução')
assert.match(process.env.ATLAS_TEST_URL || '', /^http:\/\/127\.0\.0\.1:\d+$/)
const root = path.join(__dirname,'../web')
const gzip = input => gzipSync(input).length
const sizes = Object.fromEntries(fs.readdirSync(root).filter(f=>f.endsWith('.js'))
  .map(f=>[f,gzip(fs.readFileSync(path.join(root,f)))]))
const css = fs.readFileSync(path.join(root,'index.html'),'utf8').match(/<style>([\s\S]*?)<\/style>/)[1]
console.log({sizes,jsGzip:Object.values(sizes).reduce((a,b)=>a+b),cssGzip:gzip(css)})
;(async()=>{
  const browser = await chromium.launch({executablePath:process.env.CHROME})
  try {
    const page = await browser.newPage()
    await page.goto(process.env.ATLAS_TEST_URL+'/app/atlas/')
    await page.waitForSelector('#cities circle')
    if (accessibility) await page.evaluate(axe.source)
    const issues = []
    async function audit(name) {
      if (!accessibility) return
      const result = await page.evaluate(async()=>{
        const {violations,incomplete} = await axe.run({runOnly:{type:'tag',
          values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})
        return {violations:violations.map(v=>[v.id,v.nodes.map(n=>n.target.join(' '))]),
          incomplete:incomplete.map(v=>v.id)}
      })
      console.log(name,JSON.stringify(result))
      issues.push(...result.violations)
    }
    await audit('map')
    const map = page.locator('svg')
    assert.match(await map.ariaSnapshot(), /group "Mapa mundial"/)
    await map.focus()
    await page.keyboard.press('Shift+Tab')
    await page.keyboard.press('Tab')
    assert.ok(await map.evaluate(node=>node.matches(':focus-visible')))
    await page.keyboard.press('ArrowRight')
    await page.waitForFunction(()=>document.querySelector('svg').viewBox.baseVal.x>0)
    let frames, idleHz
    if (performanceChecks) {
      idleHz = await page.evaluate(async()=>{
        const start = await new Promise(requestAnimationFrame)
        let end
        for(let i=0;i<60;i++) end = await new Promise(requestAnimationFrame)
        return 60000/(end-start)
      })
      frames = await page.evaluate(async()=>{
        const svg = document.querySelector('svg')
        const times = []
        for(let i=0;i<=300;i++){
          svg.dispatchEvent(new KeyboardEvent('keydown',{key:['a','+','d','-'][i%4]}))
          times.push(await new Promise(requestAnimationFrame))
        }
        return {rafHz:300000/(times.at(-1)-times[0]),slowFrames:times.filter((t,i)=>i && t-times[i-1]>25).length}
      })
    }
    await page.locator('summary').press('Enter')
    await page.keyboard.press('Tab')
    assert.equal(await page.evaluate(()=>document.activeElement.type),'search')
    await audit('catalog')
    if (performanceChecks) {
      const p95 = await page.evaluate(()=>{
        const input = document.querySelector('input[type=search]')
        const times = []
        for(let i=0;i<100;i++){
          input.value = ['a','shária','millis','xyz',''][i%5]
          const start = performance.now()
          input.dispatchEvent(new Event('input'))
          document.querySelector('#results').getBoundingClientRect()
          times.push(performance.now()-start)
        }
        return times.sort((a,b)=>a-b)[94]
      })
      console.log({idleHz,frames,p95})
      assert.ok(p95<50)
    }
    await page.fill('input[type=search]','Shária')
    await page.keyboard.press('Tab')
    await page.keyboard.press('Tab')
    await page.keyboard.press('Enter')
    await page.waitForSelector('dialog[open]')
    await audit('card')
    await page.keyboard.press('Escape')
    for(const name of ['layers','session']){
      await page.locator('header > button[popovertarget='+name+']').press('Enter')
      await audit(name)
      await page.keyboard.press('Escape')
    }
    await page.setViewportSize({width:360,height:740})
    await audit('mobile')
    assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    assert.equal(issues.length,0)
    if (performanceChecks) assert.ok(frames.rafHz>=60)
    console.log('PASS', process.argv[2] || 'FE-10')
  } finally {await browser.close()}
})()
