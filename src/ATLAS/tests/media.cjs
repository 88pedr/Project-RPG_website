const { chromium } = require('playwright')
const assert = require('node:assert/strict')
const origin = process.env.ATLAS_TEST_URL || 'http://localhost:5173'
;(async () => {
  const browser = await chromium.launch({executablePath:process.env.CHROME})
  try {
    const page = await browser.newPage({viewport:{width:1368,height:768}})
    page.setDefaultTimeout(6000)
    const data = {email:crypto.randomUUID()+'@example.test',password:crypto.randomUUID()}
    if (process.env.REAL_LOGIN) {
      assert.equal((await page.request.post(origin+'/app/register',{data})).status(),201)
    } else {
      await page.route(origin+'/app/login', r=>r.fulfill({json:{status:'success'}}))
      await page.route(origin+'/app/ficha', r=>r.fulfill({json:{nome_personagem:'Teste'}}))
    }
    await page.goto(origin+'/src/APP/')
    const toggle = page.locator('#audio-login')
    const sound = async enabled => {
      await page.waitForFunction(value=>document.querySelector('#audio-login').getAttribute('aria-pressed')===value,String(enabled))
      await page.waitForFunction(opacity=>getComputedStyle(document.querySelector("#audio-login .ondas")).opacity===opacity,enabled?"1":"0")
      assert.equal(await toggle.locator('.ondas').evaluate(n=>getComputedStyle(n).opacity),enabled?'1':'0')
    }
    async function orbit(){
      const start = await page.locator('.estrela-orbital').first().evaluate(n=>n.style.transform)
      await page.waitForFunction(t=>document.querySelector('.estrela-orbital').style.transform!==t,start)
    }
    await page.waitForSelector('#entrar:enabled')
    assert.equal(await page.locator('#animar-entrada').count(),0)
    assert.equal(await toggle.innerText(),'')
    assert.equal(await toggle.locator('svg').count(),1)
    await orbit()
    await sound(true)
    if (process.env.SHOTS) {
      await page.screenshot({path:process.env.SHOTS+'/login-bronze.png'})
      await page.screenshot({path:process.env.SHOTS+'/som-on.png',clip:{x:1180,y:0,width:100,height:100}})
    }
    await page.click('#email')
    await page.waitForFunction(()=>!document.querySelector('audio').paused)
    await toggle.click()
    await sound(false)
    if (process.env.SHOTS) await page.screenshot({path:process.env.SHOTS+'/som-off.png',clip:{x:1180,y:0,width:100,height:100}})
    await page.evaluate(()=>{
      sessionStorage.setItem('mushoko.animarEntrada','false')
      sessionStorage.setItem('mushoko.movimentoEntrada','false')
    })
    await page.emulateMedia({reducedMotion:'reduce'})
    await page.reload()
    await page.waitForSelector('#entrar:enabled')
    await sound(false)
    await orbit()
    await page.fill('#email',data.email)
    await page.fill('#senha',data.password)
    await page.click('#entrar')
    await page.waitForFunction(()=>document.querySelector('video').currentTime>0)
    assert.ok(await page.locator('video').evaluate(v=>v.muted))
    await toggle.click()
    await sound(true)
    await toggle.click()
    await sound(false)
    assert.ok(await page.locator('video').evaluate(v=>v.muted && !v.paused))
    console.log('PASS estrelas, áudio, preferências antigas e vídeo')
    const images = ['world-map.webp','world-land-mask.png']
    const loaded = images.map(name=>page.waitForResponse(r=>r.url().endsWith(name)&&r.ok()))
    await page.goto(origin+'/app/atlas/')
    await Promise.all(loaded)
    await page.waitForSelector('#cities circle')
    await page.click('header > button[popovertarget=layers]')
    await page.selectOption('#base','political')
    assert.equal(await page.locator('#ground polygon:visible').count(),14)
    console.log('PASS mapa e máscara')
  } finally { await browser.close() }
})()
