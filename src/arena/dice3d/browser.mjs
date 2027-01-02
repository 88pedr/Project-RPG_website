import {chromium} from 'playwright'
import assert from 'node:assert/strict'
const browser=await chromium.launch({executablePath:process.env.CHROME,args:['--enable-unsafe-swiftshader']})
try {
  const page=await browser.newPage({viewport:{width:390,height:844}})
  const errors=[]
  page.on('pageerror', e=>errors.push(e.message))
  await page.route('**/*',route=>{
    const path=new URL(route.request().url()).pathname
    if(['/arena_engine.js','/arena_engine_bg.wasm'].includes(path))
      return route.fulfill({path:'../engine_rust/target/web'+path,contentType:path.endsWith('.js')?'text/javascript':'application/wasm'})
    if(path==='/') return route.fulfill({contentType:'text/html',body:'<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js"}}</script>'})
    if(/^\/(node_modules\/three\/build\/three\.(core|module)|dice|overlay)\.js$/.test(path))
      return route.fulfill({path:'.'+path,contentType:'text/javascript'})
    return route.abort()
  })
  await page.goto('http://localhost/')
  assert.equal(await page.evaluate(async()=>{
    const wasm=await import('/arena_engine.js')
    await wasm.default()
    const grid={kind:'square',cell_size_px:64,meters_per_cell:1}
    return JSON.parse(wasm.snap(JSON.stringify(grid),JSON.stringify({x:90,y:58}))).center.x
  }),64)
  const count=await page.evaluate(async()=>{
    const {play}=await import('/overlay.js')
    let shown=0
    for(const skin of ['ranoa','mana','obsidian']){
      const event={type:'DICE_ROLL_3D',encounter_id:'a',payload:{version:1,data:{
        physics_seed:'f'.repeat(32),skin,faces:100,count:2,results:[100,48],total:148}}}
      const done=play(document.body,event,{duration:150,hold:90,fade:80})
      const canvas=document.querySelector('canvas')
      if(canvas?.getContext('webgl2') && getComputedStyle(canvas).pointerEvents==='none') shown++
      if(await done!==148) throw Error('total')
      if(document.querySelector('canvas')) throw Error('overlay retained')
    }
    return shown
  })
  assert.equal(count,3)
  assert.deepEqual(errors,[])
  console.log('WebGL2: 3 presets, 3 disposals, no page errors')
} finally { await browser.close() }
