import { world } from './camera.js'
import { drawCampaign } from './layers.js'
import { destinations } from './catalog.js'

const el = id => document.getElementById(id)
const map = document.querySelector('svg')
const id = new URLSearchParams(location.search).get('campaign_id')
const root = '/app/atlas/campaigns'
const base = root + '/' + encodeURIComponent(id)
let state, master = false, editing, placing = false

async function request(url, method='GET', body) {
  const response = await fetch(url, {method, cache:'no-store',
    headers:{'Content-Type':'application/json'}, body:JSON.stringify(body)})
  if (!response.ok) throw Error(({401:'Entre na sua conta.',403:'Acesso negado.',
    409:'Conflito de versão. Atualize a campanha.',422:'Confira os campos.'})[response.status]
    || 'Falha na campanha (' + response.status + ').')
  if (response.status !== 204) return response.json()
}

function action(operation) {
  return async e => {
    e.preventDefault()
    const button = e.submitter || e.currentTarget
    button.disabled = true
    el('message').textContent = el('pinError').textContent = ''
    try { await operation() }
    catch (error) {
      const target = el('editor').open ? 'pinError' : el('session').matches(':popover-open') ? 'message' : 'notice'
      el(target).textContent = error.message
    } finally { button.disabled = false }
  }
}

el('create').onclick = action(async () => {
  const result = await request(root,'POST')
  location.search = new URLSearchParams({campaign_id:result.campaign_id})
})
el('invite').onsubmit = action(async () => {
  await request(base+'/players','POST',{email:el('email').value})
  el('message').textContent = 'Jogador adicionado. Compartilhe o endereço desta página.'
})
el('place').onchange = () => {
  el('x').disabled = el('y').disabled = Boolean(el('place').value)
}
async function move(body) {
  await request(base+'/party/move','POST',body)
  await refresh()
}
el('move').onsubmit = action(() => move(el('place').value ? {location_id:el('place').value}
  : {point:{x:el('x').valueAsNumber,y:el('y').valueAsNumber}}))
el('unlink').onclick = action(() => move({point:state.party.point}))

function options(select, pairs) {
  const value = select.value
  select.length = 1
  for (const [key,label] of pairs) select.add(new Option(label,key))
  if ([...select.options].some(o => o.value === value)) select.value = value
}
const audiences = [['mestre','Mestre'],['jogador','Jogador'],['publico','Público']]
for (const [key,label] of audiences) el('visibility').add(new Option(label,key))
options(el('audience'),audiences)
const regions = [...el('continent').options].slice(1).map(o => [o.value,o.text])
options(el('region'),regions)
for (const [key,label] of regions) el('pinRegion').add(new Option(label,key))

function render() {
  const pins = state.pins.filter(p => (!el('kind').value || p.category === el('kind').value)
    && (!el('region').value || p.continent_id === el('region').value)
    && (!el('audience').value || p.visibility === el('audience').value))
  drawCampaign({...state,pins})
  el('pins').replaceChildren()
  for (const pin of pins) {
    const button = document.createElement('button')
    button.textContent = pin.title
    button.onclick = () => openPin(pin)
    el('pins').append(button)
  }
  if (!pins.length) el('pins').textContent = 'Nenhum pin visível.'
}
el('filters').onchange = render

async function refresh() {
  const [data,history] = await Promise.all([request(base),request(base+'/party/history')])
  if (data.campaign_id !== id) throw Error('Campanha inválida.')
  state = {...data,history,pins:(data.pins ?? []).map(pin => ({...pin,
    visibility:({master:'mestre',players:'publico'})[pin.visibility] ?? pin.visibility}))}
  master = data.role === 'mestre'
  el('active').hidden = false
  el('newPin').hidden = el('master').hidden = !master
  el('role').textContent = master ? 'Mestre' : 'Jogador'
  options(el('place'),[...destinations,...Object.values(data.locations ?? {})].map(p => [p.id,p.name]))
  el('place').value = data.party?.location_id || ''
  el('place').onchange()
  el('unlink').hidden = !data.party?.location_id
  for (const axis of ['x','y']) el(axis).value = data.party?.point[axis] ?? ''
  el('history').replaceChildren()
  for (const h of history.slice().reverse()) {
    const item = document.createElement('li')
    const destination = h.location_name || [h.point.x,h.point.y].map(n => n.toFixed(4)).join(', ')
    item.textContent = destination + ' · ' + new Date(h.timestamp).toLocaleString('pt-BR')
      + (h.mover_id ? ' · Mestre #' + h.mover_id : '')
    el('history').append(item)
  }
  options(el('kind'),[...new Set(state.pins.map(p=>p.category).filter(Boolean))].map(k=>[k,k]))
  render()
}
el('refresh').onclick = action(refresh)
if (id) refresh().catch(error => { el('message').textContent = error.message })

function preview() {
  const view = el('preview')
  view.replaceChildren()
  for (const token of el('markdown').value.split(/(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)/g)) {
    const tag = token.startsWith('**') ? 'strong' : token.startsWith('*') ? 'em' : 'code'
    const size = tag === 'strong' ? 2 : 1
    if (/^(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`)$/.test(token)) {
      const node = document.createElement(tag)
      node.textContent = token.slice(size,-size)
      view.append(node)
    } else view.append(token)
  }
}
el('markdown').oninput = preview
el('visibility').onchange = () => {
  el('owner').required = el('visibility').value === 'jogador'
  el('owner').hidden = !el('owner').required
}
function openPin(pin) {
  editing = pin
  el('pinX').value = pin.point.x
  el('pinY').value = pin.point.y
  el('pinError').textContent = ''
  el('pinTitle').value = pin.title ?? ''
  el('pinKind').value = pin.category ?? 'Evento'
  el('pinRegion').value = pin.continent_id || el('continent').value || regions[0][0]
  el('visibility').value = pin.visibility ?? 'mestre'
  el('owner').value = pin.owner_id ?? ''
  el('visibility').onchange()
  el('markdown').value = pin.markdown ?? ''
  for (const input of el('pinForm').querySelectorAll('input,textarea,select')) input.disabled = !master
  el('save').hidden = !master
  el('remove').hidden = !master || !pin.id
  preview()
  el('editor').showModal()
}
el('cancel').onclick = () => el('editor').close()
async function save(pin, method) {
  const {title,point,category,continent_id,visibility,markdown} = pin
  const url = '/app/atlas/pins' + (pin.id ? '/' + encodeURIComponent(pin.id) : '') + '?campaign_id=' + encodeURIComponent(id)
  await request(url,method,method === 'DELETE' ? undefined :
    {title,point,category,continent_id,visibility,markdown,owner_id:visibility === 'jogador' ? pin.owner_id : null})
  el('editor').close()
  await refresh()
}
el('pinForm').onsubmit = action(() => save({...editing,
  point:{x:el('pinX').valueAsNumber,y:el('pinY').valueAsNumber}, owner_id:el('owner').valueAsNumber,title:el('pinTitle').value.trim(),
  category:el('pinKind').value.trim(),continent_id:el('pinRegion').value,
  visibility:el('visibility').value,markdown:el('markdown').value},editing.id?'PUT':'POST'))
el('remove').onclick = action(() => {
  if (confirm('Excluir este pin?')) return save(editing,'DELETE')
})
el('newPin').onclick = event => {
  if (event.detail === 0 && !placing) {
    const box = map.viewBox.baseVal
    openPin({point:{x:(box.x+box.width/2)/world.width,y:(box.y+box.height/2)/world.height}})
    return
  }
  placing = !placing
  el('notice').textContent = placing ? 'Clique no mapa para posicionar o pin. Esc cancela.' : ''
}
document.addEventListener('keydown',e => {
  if (placing && e.key === 'Escape') el('newPin').click()
})

function position(e) {
  const p = new DOMPoint(e.clientX,e.clientY).matrixTransform(map.getScreenCTM().inverse())
  const x = p.x/world.width, y = p.y/world.height
  if (x>=0 && x<=1 && y>=0 && y<=1) return {x,y}
}
let gesture
map.addEventListener('pointerdown',e => {
  if (e.button || !e.isPrimary || !state) return
  const pin = e.target.dataset.pin && state.pins.find(p => p.id === e.target.dataset.pin)
  if (!placing && !pin) return
  e.stopImmediatePropagation()
  map.setPointerCapture(e.pointerId)
  gesture = {pin,target:e.target,x:e.clientX,y:e.clientY,id:e.pointerId}
},true)
map.addEventListener('pointermove',e => {
  if (gesture?.id !== e.pointerId || !master || placing || !gesture.pin) return
  const p = position(e)
  if (!p || Math.hypot(e.clientX-gesture.x,e.clientY-gesture.y)<5) return
  gesture.dragged = true
  gesture.target.setAttribute('cx',p.x*world.width)
  gesture.target.setAttribute('cy',p.y*world.height)
})
map.addEventListener('lostpointercapture',e => {
  if (gesture?.id === e.pointerId) { gesture = null; render() }
})
map.addEventListener('pointerup',async e => {
  if (gesture?.id !== e.pointerId) return
  const {pin,dragged} = gesture
  gesture = null
  const point = position(e)
  if (!point) { render(); return }
  if (placing) {
    el('newPin').click()
    openPin({point})
  } else if (!dragged) openPin(pin)
  else {
    try { await save({...pin,point},'PUT') }
    catch (error) { render(); el('notice').textContent = error.message }
  }
})
