const map = document.querySelector('svg')
const output = document.querySelector('output')
const contract = { schema_version: 1, geometry_id: 'world-v1' }
export const world = Object.freeze({ ...contract, width: 1500, height: 1020,
  origin: 'top-left', coordinates: 'normalized' })
if (location.pathname.startsWith('/app/atlas/')) {
  try {
    const response = await fetch('/app/atlas')
    const geometry = await response.json()
    if (!response.ok || Object.keys(world).some(key => geometry[key] !== world[key])) {
      throw new Error('WorldGeometry incompatível')
    }
  } catch (error) {
    document.querySelector('footer').textContent = 'Geometria indisponível. Recarregue o Atlas.'
    document.querySelector('nav').hidden = true
    map.remove()
    throw error
  }
}
const viewport = { ...contract, center: { x: .5, y: .5 }, zoom: 1 }
const pointers = new Map()
let pending = false

const formatZoom = new Intl.NumberFormat('pt-BR',{maximumFractionDigits:2})
function draw() {
  pending = false
  const { center: { x, y }, zoom } = viewport
  map.setAttribute('viewBox', [
    (x - .5 / zoom) * world.width, (y - .5 / zoom) * world.height,
    world.width / zoom, world.height / zoom
  ].join(' '))
  const label = formatZoom.format(zoom) + '×'
  if (output.value !== label) output.value = label
}

function center() {
  const box = map.getBoundingClientRect()
  return { x: box.left + box.width / 2, y: box.top + box.height / 2 }
}

// Keep the same world point under the moving pointer or pinch midpoint.
function move(factor, from, to = from) {
  const origin = center()
  const scale = Math.min(map.clientWidth / world.width, map.clientHeight / world.height)
  if (!scale) return
  const zoom = Math.max(.25, Math.min(25, viewport.zoom * factor))
  for (const [axis, size] of [['x', world.width], ['y', world.height]]) {
    const delta = (from[axis] - origin[axis]) / viewport.zoom - (to[axis] - origin[axis]) / zoom
    viewport.center[axis] = Math.max(0, Math.min(1, viewport.center[axis] + delta / (scale * size)))
  }
  viewport.zoom = zoom
  if (!pending) requestAnimationFrame(draw)
  pending = true
}

function gesture() {
  const [a, b] = pointers.values()
  if (!b) return { x: a.x, y: a.y, distance: 1 }
  return { x: (a.x+b.x)/2, y: (a.y+b.y)/2, distance: Math.max(1, Math.hypot(a.x-b.x, a.y-b.y)) }
}

map.onpointerdown = e => {
  if(e.target.matches("[data-city]")){
    e.target.setPointerCapture(e.pointerId)
    return
  }
  if (e.button || pointers.size >= 2) return
  map.focus({ preventScroll: true })
  map.setPointerCapture(e.pointerId)
  pointers.set(e.pointerId, e)
}
map.onpointermove = e => {
  if (!pointers.has(e.pointerId)) return
  const before = gesture()
  pointers.set(e.pointerId, e)
  const after = gesture()
  move(after.distance / before.distance, before, after)
}
map.onpointerup = map.onpointercancel = map.onlostpointercapture = e => pointers.delete(e.pointerId)
map.addEventListener('wheel', e => {
  e.preventDefault()
  move(Math.exp(-e.deltaY * (e.deltaMode ? .08 : .002)), e)
}, { passive: false })

function fit() {
  Object.assign(viewport, { center: { x: .5, y: .5 }, zoom: 1 })
  draw()
}
document.querySelector('#fit').onclick = fit
document.querySelector('#in').onclick = () => move(1.25, center())
document.querySelector('#out').onclick = () => move(.8, center())
const directions = new Map([
  ['arrowleft', [-1,0]], ['a', [-1,0]], ['arrowright', [1,0]], ['d', [1,0]],
  ['arrowup', [0,-1]], ['w', [0,-1]], ['arrowdown', [0,1]], ['s', [0,1]]
])
map.onkeydown = e => {
  if (e.ctrlKey || e.altKey || e.metaKey) return
  const key = e.key.toLowerCase()
  const c = center()
  if (directions.has(key)) {
    const [dx, dy] = directions.get(key)
    move(1, c, { x: c.x - dx * 48, y: c.y - dy * 48 })
  } else if (key === '0' || key === 'home') fit()
  else if (['+', '=', '-'].includes(key)) move(key === '-' ? .8 : 1.25, c)
  else return
  e.preventDefault()
}
draw()

export function frameBounds([left, top, right, bottom]) {
  viewport.center = { x: (left + right)/2, y: (top + bottom)/2 }
  viewport.zoom = Math.min(25, .9 / Math.max(right-left, bottom-top))
  draw()
}
