import { drawCities } from './layers.js'
import { frameBounds } from './camera.js'

const continent = document.querySelector('#continent')
const category = document.querySelector('#category')
const search = document.querySelector('input')
const status = document.querySelector('[role=status]')
const results = document.querySelector('#results')
const normalize = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().trim()
// Temporary bounds around the five labels on the synthetic grid.
const bounds = {
  central: [.12,.08,.52,.52], demonio: [.6,.04,.98,.43],
  ceu: [.47,.41,.68,.6], begaritt: [.02,.56,.4,.96], millis: [.55,.62,.95,.98]
}
const labels = ['Central','Demônio','Céu','Begaritt','Millis']
const regions = new Map()
let places = []
export let destinations = []

function setRegions(names) {
  continent.length = 1
  regions.clear()
  for (const [id, name] of Object.entries(names)) {
    const key = normalize(name + ' ' + id)
    const region = Object.keys(bounds).find(k => key.includes(k)) ??
      (key.includes('demon') ? 'demonio' : key.includes('heaven') || key.includes('sky') ? 'ceu' : null)
    if (region) regions.set(id, bounds[region])
    continent.add(new Option(name, id))
  }
}
setRegions(Object.fromEntries(labels.map(name => [normalize(name), name])))

function render() {
  const query = normalize(search.value)
  const matches = places.filter(p =>
    (!continent.value || p.continent_id === continent.value) &&
    (!category.value || p.category === category.value) && p.key.includes(query))
  results.replaceChildren()
  status.textContent = matches.length ? matches.length + ' resultados' : 'Nenhum resultado'
  let start = 0
  function more() {
    for (const place of matches.slice(start, start + 40)) {
      const button = document.createElement('button')
      button.textContent = place.name + (place.point ? '' : ' · sem posição')
      button.onclick = () => {
        continent.value = place.continent_id
        continent.onchange()
        if (place.point) {
          const { x,y } = place.point
          frameBounds([x-.05,y-.05,x+.05,y+.05])
        }
        document.querySelector('details').open = false
        document.querySelector('svg').focus()
        showCard(place)
      }
      results.append(button)
    }
    start += 40
    if (start < matches.length) {
      const next = document.createElement('button')
      next.textContent = 'Mostrar mais'
      next.onclick = () => { next.remove(); more() }
      results.append(next)
    }
  }
  more()
}

let loaded = false
continent.onchange = () => {
  const box = regions.get(continent.value)
  if (box) frameBounds(box)
  else document.querySelector('#fit').click()
  if (loaded) render()
}
search.oninput = category.onchange = () => { if (loaded) render() }

try {
  const response = await fetch('/app/atlas/catalog')
  if (!response.ok) throw new Error(response.status)
  const index = await response.json()
  if (index.geometry_id !== 'world-v1' || index.schema_version !== 1) throw new Error('CanonicalIndex')
  const labelsPT = {city:'Cidade', port:'Porto', region:'Região', landmark:'Ponto de interesse'}
  const extra = await fetch('./cards.json').then(r => r.json()).catch(() => [])
  const entries = Object.entries(index.places).map(([id,p]) => ({...p,id}))
  destinations = entries.filter(p => !p.deprecated && p.point)
  drawCities(destinations,bindCity)
  places = entries.concat(extra).filter(p => !p.deprecated).map(p => ({
    ...p, category: labelsPT[p.category] || p.category || 'Sem categoria', key: normalize([p.name,...(p.aliases ?? [])].join(' '))
  }))
  const selected = regions.get(continent.value)
  setRegions(index.continents)
  if (selected) continent.value = [...regions].find(([,box]) => box === selected)?.[0] ?? ''
  for (const name of [...new Set(places.map(p => p.category))].sort()) category.add(new Option(name,name))
  const target=places.find(p=>p.id===new URLSearchParams(location.search).get('location_id'))
  if(target){
    if(target.point){
      const {x,y}=target.point
      frameBounds([x-.05,y-.05,x+.05,y+.05])
    }
    queueMicrotask(()=>showCard(target))
  }
  loaded = true
  render()
} catch {
  status.textContent = 'Catálogo indisponível. Recarregue para tentar novamente.'
  search.disabled = category.disabled = true
}

const dialog = document.querySelector('dialog')
const fields = dialog.querySelector('dl')
let pendingCard
dialog.onclose = () => {
  pendingCard?.abort()
  fields.replaceChildren()
}

function field(label, text) {
  const term = document.createElement('dt')
  const value = document.createElement('dd')
  term.textContent = label
  value.textContent = text || 'Sem informação'
  fields.append(term, value)
}

async function showCard(place) {
  pendingCard?.abort()
  const request = pendingCard = new AbortController()
  const campaign = new URLSearchParams(location.search).get('campaign_id')
  function display(data) {
    dialog.querySelector('h2').textContent = data.name
    fields.replaceChildren()
    field('Categoria', place.category)
    field('Continente', [...continent.options].find(o => o.value && o.value === data.continent_id)?.text)
    field('Outros nomes', data.aliases?.filter(a => normalize(a) !== normalize(data.name)).join(' · '))
    field('História', data.lore)
    field('Volumes', data.volume_refs?.map(v => String(v).replace(/^volume-/, '')).sort((a,b) => a-b).join(', '))
  }
  display(place)
  dialog.showModal()
  const url = detailURL(place)
  try {
    const response = await fetch(url, {signal: request.signal, cache:'no-store'})
    if (!response.ok) throw new Error(response.status)
    const detail = await response.json()
    if (request.signal.aborted || !dialog.open) return
    display({...place, lore: detail.lore || place.lore, volume_refs: detail.volume_refs?.length ? detail.volume_refs : place.volume_refs})
    if (campaign && (detail.campaign_id === campaign) && detail.role === 'mestre' && detail.master_notes)
      field('Anotações do Mestre', detail.master_notes)
  } catch {
    if (!request.signal.aborted && dialog.open) field('Consulta', 'Somente dados públicos disponíveis.')
  }
}

function detailURL(place){
  const url=new URL('/app/atlas/catalog/'+encodeURIComponent(place.id),location.origin)
  const campaign=new URLSearchParams(location.search).get('campaign_id')
  if(campaign)url.searchParams.set('campaign_id',campaign)
  return url
}

function bindCity(node,place){
  node.dataset.city=place.id
  node.setAttribute('tabindex','0')
  node.setAttribute('role','button')
  node.setAttribute('aria-label',place.name)
  const open=()=>{
    closePreview()
    showCard(places.find(p=>p.id===place.id)||place)
  }
  node.onclick=open
  node.onkeydown=e=>{
    if(['Enter',' '].includes(e.key)){e.preventDefault();open()}
  }
  node.onpointerenter=e=>{if(e.pointerType!=='touch')previewCity(node,place,open)}
  node.onfocus=()=>previewCity(node,place,open)
  node.onblur=node.onpointerleave=delayClose
}

const card=document.createElement('button')
card.id='city-preview'
card.hidden=true
document.body.append(card)
let timer,lookup
function closePreview(){
  clearTimeout(timer)
  lookup?.abort()
  card.hidden=true
}
function delayClose(){timer=setTimeout(closePreview,260)}
card.onpointerenter=card.onfocus=()=>clearTimeout(timer)
card.onpointerleave=card.onblur=delayClose
window.addEventListener('resize',closePreview)
window.addEventListener('wheel',closePreview,{passive:true})
document.addEventListener('keydown',e=>{if(e.key==='Escape')closePreview()})
function previewCity(node,place,open){
  closePreview()
  const region=document.createElement('small')
  region.textContent=[...continent.options].find(o=>o.value===place.continent_id)?.text||'Atlas mundial'
  const title=document.createElement('strong')
  title.textContent=place.name
  const text=document.createElement('span')
  text.textContent=place.lore||'Ver informações da localidade'
  card.replaceChildren(region,title,text,'Ver detalhes →')
  card.hidden=false
  card.onclick=open
  function position(){
    const rect=node.getBoundingClientRect()
    const x=rect.left+rect.width/2
    card.style.left=Math.max(8,Math.min(innerWidth-card.offsetWidth-8,x-card.offsetWidth/2))+'px'
    card.style.top=Math.max(8,rect.bottom+card.offsetHeight+16<innerHeight?
      rect.bottom+6:rect.top-card.offsetHeight-6)+'px'
  }
  position()
  lookup=new AbortController()
  const {signal}=lookup
  fetch(detailURL(place),{signal,cache:'no-store'}).then(r=>r.ok?r.json():null).then(data=>{
    if(!data||signal.aborted)return
    if(data.lore)text.textContent=data.lore
    if(data.image?.startsWith('/app/atlas/')){
      const image=new Image()
      image.onerror=()=>{image.remove();position()}
      image.onload=position
      image.src=data.image
      image.alt=''
      card.prepend(image)
    }
    position()
  }).catch(()=>{})
}
