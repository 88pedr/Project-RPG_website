const assert = require('node:assert/strict')
const {execFileSync} = require('node:child_process')
const {chromium} = require('playwright')
const {resolve} = require('node:path')
const fixtures = JSON.parse(execFileSync('python3',['-B','-c',`
from src.sheet.core import resolve_sheet
from src.sheet.schemas import Ruleset, CharacterSheet
import json,pathlib
root=pathlib.Path("data/rulesets")
r=Ruleset.model_validate_json((root/"mushoku_default.json").read_bytes())
places={p["id"] for p in json.load(open("storage/atlas/catalog/records.json"))["places"]}
out=[]
for name in ("sword_guild","ranoa_student"):
 s=CharacterSheet.model_validate_json((root/(name+".json")).read_bytes())
 out.append(dict(sheet=s.model_dump(), ruleset=r.model_dump(), resolved=resolve_sheet(s,r,places)))
print(json.dumps(out))
`]))

;(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROME})
  try {
    const p=await browser.newPage({reducedMotion:'reduce'})
    p.setDefaultTimeout(3000)
    await p.route('http://localhost/**',route=>{
      const path=new URL(route.request().url()).pathname
      if(path==='/')return route.fulfill({contentType:'text/html',body:'<!doctype html><html lang="pt-BR"><title>Mesa</title><link rel="stylesheet" href="/theme/theme.css"><link rel="stylesheet" href="/pages/forge.css"><main><h1>Ficha</h1></main></html>'})
      return route.fulfill({path:resolve('src/sheet'+path)})
    })
    await p.goto('http://localhost/')
    await p.evaluate(require('axe-core').source)
    for (const complete of [true,false]) {
      const data = structuredClone(fixtures[1])
      const {sheet,ruleset} = data
      const tier = ruleset.tier_order.at(-1)
      ruleset.tiers[tier].name = 'Patente de teste'
      ruleset.ranks[sheet.rank_id].name = 'R'
      const spell = sheet.abilities.find(a=>a.kind==='spell')
      ruleset.schools[spell.category_id].name = 'Escola de teste'
      for (const [key,value] of Object.entries({age:0, race:'Elfa', alias:'Aurora', origin:'Costa Norte'})) {
        if (complete) sheet[key]=value
        else delete sheet[key]
      }
      for (const item of [...sheet.abilities,...sheet.equipment]) {
        item.description_md = '**Texto** <img src=x onerror=alert(1)> [link](javascript:alert(1))'
        if (complete) Object.assign(item,{tier_id:tier,formula:'2d6 + <b>INT</b>',costs:{mana:0}})
        else {delete item.tier_id; delete item.formula}
      }
      await p.evaluate(async props=>{
        const {SheetView}=await import('/components/view/index.js')
        document.querySelector('main').replaceChildren(document.querySelector('h1'),SheetView(props))
      },data)
      const identity = await p.locator('.rs-guild').textContent()
      for (const text of ['0 anos','Elfa','Aurora','Costa Norte']) assert.equal(identity.includes(text),complete)
      assert(identity.includes('Rank R'))
      assert.equal(await p.locator('.rs-identity button').isDisabled(),true)
      assert.equal(await p.locator('.rs-card .rs-formula').count(),complete?sheet.abilities.length+sheet.equipment.length:0)
      assert.equal(await p.locator('.rs-card .rs-prose strong').count(),sheet.abilities.length+sheet.equipment.length)
      assert.equal(await p.locator('.rs-card img,.rs-card a,.rs-formula b').count(),0)
      assert((await p.locator('.rs-cards').allTextContents()).join('').includes('Escola de teste'))
      for (const text of await p.locator('.rs-card').allTextContents()) {
        assert.equal(text.includes('Patente de teste'),complete)
        assert.equal(text.includes('2d6 + <b>INT</b>'),complete)
        if (complete) assert(text.includes('0 Mana'))
      }
      console.log(complete?'campos completos OK':'opcionais ausentes OK')
    }
    for(const [i,data] of fixtures.entries()){
      await p.evaluate(async ({i,data})=>{
        document.documentElement.dataset.theme=i?'dark':'light'
        const {SheetView}=await import('/components/view/index.js')
        window.calls=[]
        data.sheet.biography_md='<img src=x onerror=alert(1)>'
        const before=JSON.stringify(data)
        document.querySelector('main').replaceChildren(document.querySelector('h1'),SheetView({...data,
          mode:'view',onResourceDelta:(id,d)=>calls.push([id,d]),onAction:a=>calls.push(a.id),
          onOpenLocationInAtlas:id=>calls.push(id)}))
        if(JSON.stringify(data)!==before)throw Error('mutação')
      },{i,data})
      for(const width of [1440,768,360,320]){
        await p.setViewportSize({width,height:900})
        assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth),'overflow '+width)
      }
      assert.equal(await p.locator('.ranoa-circle').first().evaluate(n=>getComputedStyle(n).animationName),'none')
      await p.locator('.rs-identity button').click()
      await p.locator('.rs-steps button').first().click()
      await p.locator('.rs-favorites button').first().click()
      assert.deepEqual(await p.evaluate(()=>calls),[data.sheet.locations[0].location_id,['hp',-5],data.sheet.abilities[0].id])
      if(!i)assert.equal(await p.locator('.rs-pool').nth(1).locator('button:disabled').count(),4)
      const active=p.locator('[role=tabpanel]:visible')
      await active.locator('.rs-filters button').last().click()
      assert.equal(await active.locator('.rs-card:visible').count(),i ? 0 : 1)
      await active.locator('.rs-filters button').last().click()
      await active.locator('.rs-card summary').first().click()
      assert(await active.locator('.rs-card[open] button').first().isVisible())
      await p.locator('.rs-traits button').first().focus()
      assert(await p.locator('.rs-tip').first().isVisible())
      await p.keyboard.press('Escape')
      assert(await p.locator('.rs-tip').first().isHidden())
      await p.locator('[role=tab]').first().press('ArrowRight')
      assert.equal(await p.locator('.rs-track').count(),Object.keys(data.ruleset.schools).length+Object.keys(data.ruleset.styles).length)
      assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
      const violations=await p.evaluate(async()=> (await axe.run('.sheet-grid',{runOnly:['wcag2a','wcag2aa','wcag21aa']})).violations.map(v=>[v.id,v.nodes[0].target]))
      assert.deepEqual(violations,[])
      await p.locator('[aria-selected=true]').press('End')
      assert.equal(await p.locator('.rs-prose img').count(),0)
      await p.evaluate(async data=>{
        const {SheetView}=await import('/components/view/index.js')
        const {editors}=await import('/components/edit/forge.js')
        const control={state:data}
        const sheet=SheetView({...data,mode:'edit',resolved:null,slots:editors(control,data.ruleset)})
        document.querySelector('.sheet-grid').replaceWith(sheet)
      },data)
      assert(await p.locator('.forge').count()>=4)
      assert.equal(await p.locator('[data-slot=derived]').count(),1)
      console.log(data.sheet.id,'OK')
    }
  } finally {await browser.close()}
})()
