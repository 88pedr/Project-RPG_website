// Run with the existing Playwright installation, from the project root.
const { chromium } = require('playwright')
const assert = require('node:assert/strict')
const fs = require('node:fs')
;(async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROME })
  try {
    const page = await browser.newPage({ hasTouch: true, reducedMotion: 'reduce' })
    await page.route('http://atlas.test/**', route => {
      if (route.request().url() === 'http://atlas.test/app/atlas') {
        const schema = require('../contracts/WorldGeometry.schema.json')
        return route.fulfill({ json: Object.fromEntries(Object.entries(schema.properties)
          .map(([key, field]) => [key, field.const])) })
      }
      const js = route.request().url().endsWith('camera.js')
      return route.fulfill({ contentType: js ? 'text/javascript' : 'text/html',
        body: fs.readFileSync('src/ATLAS/web/' + (js ? 'camera.js' : 'index.html')) })
    })
    await page.goto('http://atlas.test/app/atlas/web/')
    const map = page.locator('svg')
    const box = () => map.getAttribute('viewBox')
    const frame = () => page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => resolve())))
    const initial = '0 0 1500 1020'
    assert.equal(await box(), initial)
    await map.press('w')
    await frame()
    assert.notEqual(await box(), initial)
    await map.press('0')
    await page.mouse.move(500,350)
    await page.mouse.down()
    await page.mouse.move(580,360)
    await page.mouse.up()
    await frame()
    assert.notEqual(await box(), initial)
    for (const [dy,width] of [[-5000,60],[5000,6000]]) {
      await page.mouse.wheel(0,dy)
      await page.waitForFunction(w => document.querySelector('svg').viewBox.baseVal.width === w,width)
    }
    await page.setViewportSize({width:375,height:700})
    await page.click('#fit')
    assert.equal(await box(),initial)
    const session = await page.context().newCDPSession(page)
    const touch = (type,xs) => session.send('Input.dispatchTouchEvent',{type,touchPoints:xs.map(x=>({x,y:350}))})
    await touch('touchStart',[120,220])
    await touch('touchMove',[70,270])
    await touch('touchEnd',[])
    await frame()
    assert.equal((await box()).split(' ')[2],'750')
    const fps = await page.evaluate(async () => {
      const svg = document.querySelector('svg')
      const start = performance.now()
      for (let i=0; i<90; i++) {
        svg.dispatchEvent(new KeyboardEvent('keydown', {key: i%2 ? 'a' : 'd'}))
        await new Promise(requestAnimationFrame)
      }
      return 90000/(performance.now()-start)
    })
    console.log('PASS camera, RAF/s', fps.toFixed(1))
  } finally { await browser.close() }
})()
