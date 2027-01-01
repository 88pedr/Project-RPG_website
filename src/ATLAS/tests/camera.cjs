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
      const file = route.request().url().split('/').pop().replace(/^\?campaign_id=demo$/, '')
      if (file === 'territories.json') return route.fulfill({json:require('../web/territories.json')})
      if (file === 'history') return route.fulfill({json:[{point:{x:.2,y:.4}},{point:{x:.4,y:.3}}]})
      if (file === 'demo') return route.fulfill({json:{campaign_id:'demo',
        party:{point:{x:.4,y:.3}}, locations:{custom:{name:'Teste',point:{x:.2,y:.4}}},
        pins:[{id:'event',title:'Evento',point:{x:.6,y:.5}}]}})
      if (file === 'cards.json') return route.fulfill({json:require('../web/cards.json')})
      if (file.startsWith('sharia?')) return route.fulfill({json:{
        role:'mestre', master_notes:'<b>Secreto</b>', lore:'Cidade de magia'
      }})
      if (file.includes('?')) return route.fulfill({json:{
        role:'jogador', campaign_id:'demo', master_notes:'Oculto'
      }})
      if (file === 'catalog') {
        const places = Object.fromEntries(Array.from({length:3311}, (_,i) => [i,
          { name:'Cidade '+i, continent_id:'millis', category:'Cidade' }]))
        places.sharia = { name:'Sharia', aliases:['Cidade Mágica'], continent_id:'central',
          category:'Capital', point:{x:.3,y:.2} }
        return route.fulfill({json:{schema_version:1,geometry_id:'world-v1',places,
          continents:{central:'Central',millis:'Millis',ceu:'Céu',demonio:'Demônio',begaritt:'Begaritt'}}})
      }
      const js = file.endsWith('.js')
      return route.fulfill({ contentType: js ? 'text/javascript' : 'text/html',
        body: fs.readFileSync('src/ATLAS/web/' + (js ? file : 'index.html')) })
    })
    await page.goto('http://atlas.test/app/atlas/?campaign_id=demo')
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
    await page.setViewportSize({width:1200,height:800})
    const boxes = new Set()
    for (const id of ['central','millis','ceu','demonio','begaritt']) {
      await page.selectOption('#continent',id)
      boxes.add(await box())
    }
    assert.equal(boxes.size,5)
    await page.selectOption('#continent','')
    await page.click('summary')
    const elapsed = await page.evaluate(() => {
      const input = document.querySelector('input')
      input.value = 'magica'
      const start = performance.now()
      input.dispatchEvent(new Event('input'))
      return performance.now()-start
    })
    assert.equal(await page.locator('#results').textContent(),'Sharia')
    await page.selectOption('#category','Cidade')
    assert.equal(await page.locator('#results button').count(),0)
    await page.selectOption('#category','Capital')
    await page.click('#results button')
    assert.equal(await page.inputValue('#continent'),'central')
    console.log('PASS catalog, filter ms',elapsed)
    await page.getByText('<b>Secreto</b>').waitFor()
    assert.equal(await page.locator('dialog b').count(),0)
    for (const group of ['Personagem','Território','Capítulo','Momento']) {
      await page.keyboard.press('Escape')
      await page.selectOption('#continent','')
      await page.click('summary')
      await page.fill('input','')
      await page.selectOption('#category',group)
      await Promise.all([page.waitForResponse(r => r.url().includes('/catalog/')),
        page.locator('#results button').first().click()])
      await frame()
      assert.equal(await page.locator('dialog dd').first().textContent(),group)
      assert.doesNotMatch(await page.locator('dialog[aria-labelledby=title]').textContent(),/Secreto|Oculto/)
    }
    console.log('PASS cards')
    await page.keyboard.press('Escape')
    await page.click('#fit')
    await map.press('+')
    await map.press('ArrowRight')
    await frame()
    const points = () => page.locator('svg circle').evaluateAll(nodes =>
      nodes.map(n => {const r=n.getBoundingClientRect(); return [r.x,r.y]}))
    const before = await points()
    assert.equal(before.length,4)
    assert.equal(await page.locator('#routes polyline').count(),1)
    const view = await box()
    await page.click('button[popovertarget=layers]')
    await page.selectOption('#base','political')
    assert.equal(await page.locator('#ground polygon:visible').count(),14)
    const after = await points()
    const drift = Math.max(...after.map(([x,y],i) => Math.hypot(x-before[i][0],y-before[i][1])))
    assert.ok(drift<=1)
    assert.equal(await box(),view)
    for (const toggle of await page.locator('#layers input[type=checkbox]').all()) {
      await toggle.uncheck()
      assert.equal(await page.locator('svg > g[style*="display: none"]').count(),1)
      await toggle.check()
    }
    await page.fill('[aria-label="Ordem de Cidades"]','20')
    await page.keyboard.press('Tab')
    assert.equal(await page.locator('svg > g').last().getAttribute('id'),'cities')
    await page.selectOption('#base','geographic')
    assert.equal(await page.locator('#ground polygon:visible').count(),0)
    console.log('PASS layers, drift px',drift)
  } finally { await browser.close() }
})()
