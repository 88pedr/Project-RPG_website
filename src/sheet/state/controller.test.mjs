import test from 'node:test'
import assert from 'node:assert/strict'
import {controller} from './controller.js'
const sheet={id:'demo',name:'Original',resources:[{id:'a',current:8}]}
const saved={sheet,revision:'r1',resolved:{resource_maxima:{a:8}}}
const noop=()=>{}
test('projeções fora de ordem, máximo zero e descarte',async()=>{
  const pending=[]
  const c=controller(saved,noop,()=>new Promise(done=>pending.push(done)))
  c.onEdit()
  const old=c.onChange({...sheet,name:'A'})
  const latest=c.onChange({...sheet,name:'B'})
  pending[1]({resolved:{resource_maxima:{a:0}}})
  await latest
  pending[0](saved)
  await old
  assert.equal(c.state.resolved.resource_maxima.a,0)
  assert.equal(c.state.sheet.resources[0].current,0)
  c.onCancel()
  assert.equal(c.state.sheet.resources[0].current,8)
})
test('conflito preserva rascunho e impede gravação repetida',async()=>{
  let attempts=0
  const c=controller(saved,noop,async()=>saved,async(_,revision)=>{
    attempts++
    assert.equal(revision,'r1')
    throw Object.assign(Error('conflito'),{status:409})
  })
  c.onEdit()
  await c.onChange({...sheet,name:'Novo'})
  await Promise.all([c.onSave(),c.onSave()])
  await c.onSave()
  assert.equal(attempts,1)
  assert.equal(c.state.sheet.name,'Novo')
  assert.equal(c.state.conflict,true)
})
