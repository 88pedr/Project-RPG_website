const {chromium} = require('playwright')
const assert = require('node:assert/strict')
const {randomUUID} = require('node:crypto')
const {resolve} = require('node:path')
const origin = 'http://localhost:5173'

;(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROME})
  try {
    const page = await browser.newPage({baseURL:origin})
    page.setDefaultTimeout(8000)
    if (process.env.LOCAL_NAV) {
      for (const file of ['index.html','painel.js','painel.css','transicao.js']) {
        const url = file === 'index.html' ? '**/src/APP/?mesa=1' : '**/src/APP/'+file
        await page.route(url, r => r.fulfill({path:resolve('src/APP',file)}))
      }
    }
    await page.goto('/src/APP/')
    await page.waitForSelector('#senha')
    const user = {email:randomUUID()+'@example.test',password:randomUUID()}
    for (const action of ['register','login'])
      assert.ok((await page.request.post('/app/'+action,{data:user})).ok())
    await page.goto('/src/APP/?mesa=1')
    await page.click('[data-modulo="ficha"]')
    await page.waitForSelector('#form-ficha')
    await page.route('**/app/ficha', async r => {
      await new Promise(done => setTimeout(done,650))
      await r.continue()
    })
    await page.addInitScript(() => {
      window.flash = false
      function check() {
        if (document.querySelector('#painel-jogador')) return
        if (document.querySelector('#senha')?.checkVisibility({visibilityProperty:true})) window.flash = true
        requestAnimationFrame(check)
      }
      requestAnimationFrame(check)
    })
    await page.click('[data-texto="ficha.voltar"]')
    await page.waitForSelector('#painel-jogador')
    const flash = await page.evaluate(()=>window.flash)
    await page.click('[data-modulo="mapa"]')
    console.log('login visível:', flash,'destino:',page.url())
    assert.equal(flash,false)
    await page.waitForURL('**/app/atlas/')
    await page.waitForSelector('svg#world, svg')
    assert.equal(page.context().pages().length,1)
    await page.goBack()
    await page.waitForSelector('#painel-jogador')
    assert.equal((await page.request.get('/app/ficha')).status(),200)
    await page.request.post('/app/logout')
    await page.goto('/src/APP/?mesa=1')
    await page.waitForSelector('#senha')
    console.log('PASS navegação')
  } finally { await browser.close() }
})()
