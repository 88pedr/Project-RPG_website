import { world } from './camera.js'

const svg = document.querySelector('svg')
const config = { schema_version: world.schema_version, geometry_id: world.geometry_id,
  base: 'geographic', cities: true, borders: true, routes: true, party: true, events: true }
const labels = { ground:'Base', borders:'Fronteiras', routes:'Rotas', cities:'Cidades',
  events:'Eventos', party:'Grupo' }
const groups = {}
const order = {}
const info = document.querySelector('#layerInfo')

function add(parent, tag, attrs = {}, title) {
  const node = document.createElementNS(svg.namespaceURI, tag)
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value)
  if (title) add(node, 'title').textContent = title
  parent.append(node)
  return node
}

function reorder() {
  const keys = Object.keys(labels).sort((a,b) => order[a] - order[b])
  svg.append(...keys.map(key => groups[key]))
}

for (const [i, key] of Object.keys(labels).entries()) {
  groups[key] = key === 'ground' ? document.querySelector('#ground') : add(svg,'g',{id:key})
  const label = document.createElement('label')
  const toggle = document.createElement('input')
  toggle.type = 'checkbox'
  toggle.checked = config[key] ?? true
  toggle.onchange = () => {
    if (key !== 'ground') config[key] = toggle.checked
    groups[key].style.display = toggle.checked ? '' : 'none'
  }
  label.append(toggle, labels[key])
  const rank = document.createElement('input')
  rank.type = 'number'
  rank.setAttribute('aria-label','Ordem de ' + labels[key])
  rank.value = order[key] = i
  rank.onchange = () => {
    if (Number.isFinite(rank.valueAsNumber)) order[key] = rank.valueAsNumber
    rank.value = order[key]
    reorder()
  }
  const row = document.createElement('div')
  row.style.display = 'flex'
  row.style.justifyContent = 'space-between'
  row.append(label,rank)
  document.querySelector('#order').append(row)
}

const political = add(groups.ground, 'g', {display:'none',mask:'url(#land)'})
document.querySelector('#base').onchange = e => {
  config.base = e.target.value
  political.setAttribute('display',config.base === 'political' ? 'inline' : 'none')
}

const xy = ({x,y}) => [x * world.width, y * world.height]
fetch('./territories.json').then(r => r.json()).then(territories => {
  for (const t of territories) {
    const points = t.polygon.map(([x,y]) => xy({x,y}).join(',')).join(' ')
    add(political,'polygon',{points,fill:t.color,opacity:.55},t.name)
    add(groups.borders,'polygon',{points,fill:'none',stroke:'#e0bd76','stroke-width':1.5},t.name)
  }
}).catch(() => { info.textContent += ' Territórios indisponíveis.' })

function marker(layer, point, title, fill, r) {
  const [cx,cy] = xy(point)
  return add(layer,'circle',{cx,cy,r,fill,stroke:'#0e1520','stroke-width':1.5},title)
}

const publicCities = add(groups.cities,'g')
const customCities = add(groups.cities,'g')
export function drawCities(places) {
  publicCities.replaceChildren()
  for (const p of places) {
    if (p.point) marker(publicCities,p.point,p.name,'#ffecac',4)
  }
}

export function drawCampaign(state) {
  for (const key of ['routes','party','events']) groups[key].replaceChildren()
  customCities.replaceChildren()
  for (const p of Object.values(state.locations ?? {}))
    marker(customCities,p.point,p.name,'#dab6ff',5)
  const path = (state.history ?? []).map(item => item.point).filter(Boolean)
  if (state.party?.point) {
    marker(groups.party,state.party.point,'Grupo','#66ffde',9)
  }
  if (path.length > 1) add(groups.routes,'polyline',{points:path.map(xy).join(' '),
    fill:'none',stroke:'#66ffde','stroke-width':3,'stroke-dasharray':'7 5'})
  for (const pin of state.pins ?? []) marker(groups.events,pin.point,pin.title,'#ff9066',8).dataset.pin = pin.id
}
