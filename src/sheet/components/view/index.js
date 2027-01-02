import {frame, seal, magicCircle, divider, marker} from '../../theme/ornaments/index.js'

function el(tag, cls, ...children) {
  const node = document.createElement(tag)
  if (cls) node.className = cls
  node.append(...children.filter(c => c != null))
  return node
}
const box = (cls, ...children) => el('div', cls, ...children)
const label = text => el('span', 'rs-label', text)
const nameOf = (catalog, id) => catalog?.[id]?.name ?? id
const ordered = list => [...list].sort((a,b) =>
  (a.order ?? 0) - (b.order ?? 0) || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0))

// Apenas negrito e código inline. HTML e links permanecem texto inerte.
function prose(text, tag = 'p', cls = 'rs-prose') {
  const node = el(tag,cls)
  for (const part of (text ?? '').split(/(\*\*[^*\n]+\*\*|`[^`\n]+`)/g)) {
    if (part.length > 4 && part.startsWith('**') && part.endsWith('**'))
      node.append(el('strong','',part.slice(2,-2)))
    else if (part.length > 2 && part.startsWith('`') && part.endsWith('`'))
      node.append(el('code','',part.slice(1,-1)))
    else node.append(part)
  }
  return node
}

function button(text, fn, aria) {
  const node = el('button', '', text)
  node.type = 'button'
  node.disabled = !fn
  if (fn) node.addEventListener('click', fn)
  if (aria) node.setAttribute('aria-label', aria)
  return node
}
function slot(props, key, content) {
  const node = box('rs-slot', content)
  node.dataset.slot = key
  return props.slots?.[key]?.(node,props) ?? node
}
function portrait(props) {
  const {sheet, ruleset, portraitUrl} = props
  const rank = ruleset.ranks[sheet.rank_id]
  const focal = sheet.portrait
  const image = el('img')
  const monogram = el('span','rs-monogram',sheet.name.trim()[0] ?? '✧')
  const art = box('rs-portrait', magicCircle(), monogram)
  if (portraitUrl && /^(https?:|blob:|data:image\/(png|jpeg|webp);base64,|\/(?!\/)|\.\.?\/)/i.test(portraitUrl)) {
    image.alt = sheet.name
    image.referrerPolicy = 'no-referrer'
    const position = ((focal?.x ?? .5)*100)+'% '+((focal?.y ?? .5)*100)+'%'
    image.style.objectPosition = image.style.transformOrigin = position
    image.style.transform = 'scale('+(focal?.zoom ?? 1)+')'
    image.onerror = () => image.remove()
    image.src = portraitUrl
    art.append(image)
  }
  art.append(frame())
  const banner = sheet.origin || 'Guilda de aventureiros'
  return box('rs-banner', art, rank && seal(rank), el('span','rs-ribbon',banner))
}

function resource(props, pool) {
  const rule = props.ruleset.resources[pool.id]
  const max = props.resolved?.resource_maxima?.[pool.id]
  const adjust = props.onResourceDelta
  const bar = el('meter')
  bar.min = 0
  bar.max = max || 1
  bar.value = pool.current
  bar.setAttribute('aria-label', rule.name)
  bar.setAttribute('aria-valuetext', pool.current+' de '+(max ?? 'indisponível'))
  const row = box('rs-pool', box('rs-line', el('strong','',rule.name),
    pool.silent_casting ? el('span','rs-silent','✧ Silenciosa') : null,
    el('b','',pool.current+' / '+(max ?? '—'))),bar)
  row.dataset.resource = pool.id
  if (rule.allows_silent_casting) row.prepend(magicCircle())
  const steps = [-5,-1,1,5].map(delta => {
    const sign = delta > 0 ? '+'+delta : String(delta)
    const fn = adjust && max != null && (delta > 0 ? pool.current < max : pool.current > 0)
    return button(sign, fn && (() => adjust(pool.id,delta)), rule.name+' '+sign)
  })
  row.append(box('rs-steps',...steps))
  return row
}

export function GuildCardSidebar(props) {
  const {sheet, ruleset, onOpenLocationInAtlas:open} = props
  const identity = box('rs-identity', label('Rank '+nameOf(ruleset.ranks,sheet.rank_id)),
    el('h2','',sheet.name), sheet.alias && el('em','',sheet.alias),
    [sheet.race, sheet.age != null ? sheet.age+' anos' : null].filter(Boolean).join(' · '))
  for (const {location_id:id} of sheet.locations) {
    const text = props.locationNames?.[id] ?? id.replaceAll('_',' ')
    identity.append(button('◇ '+text, open && (() => open(id)), 'Abrir '+text+' no Atlas'))
  }
  const traits = box('rs-traits',label('Traços especiais'))
  for (const t of ordered(sheet.traits)) {
    const tip = prose(t.description_md || t.name,'span','rs-tip')
    tip.role = 'tooltip'
    tip.id = 'trait-'+crypto.randomUUID()
    const chip = button(t.name, () => chip.classList.remove('rs-closed'))
    chip.setAttribute('aria-describedby',tip.id)
    chip.onblur = () => chip.classList.remove('rs-closed')
    chip.onkeydown = e => {
      if (e.key === 'Escape') chip.classList.add('rs-closed')
    }
    chip.onpointerleave = () => chip.classList.remove('rs-closed')
    chip.setAttribute('aria-label',t.name)
    chip.append(tip)
    traits.append(chip)
  }
  return el('aside','rs-guild',slot(props,'portrait',portrait(props)),slot(props,'identity',identity),
    divider(),slot(props,'resources',box('rs-pools',...sheet.resources.map(p=>resource(props,p)))),
    slot(props,'traits',traits))
}

export function TacticalHeader(props) {
  const {sheet,ruleset,resolved} = props
  const stats = box('rs-stats', ...sheet.attributes.map(a=>box('rs-stat',
    el('b','',resolved?.attributes?.[a.id] ?? '—'),nameOf(ruleset.attributes,a.id))))
  const values = box('rs-values')
  // Agrupamento exclusivamente visual das duas medidas defensivas.
  const defenses = ['defense','dodge'].filter(id=>Object.hasOwn(ruleset.derived,id))
  for (const id of Object.keys(ruleset.derived)) {
    if (defenses.indexOf(id) > 0) continue
    const group = id === defenses[0] ? defenses : [id]
    const title = group.map(key=>ruleset.derived[key].name).join(' / ')
    const value = group.map(key=>resolved?.derived?.[key] ?? '—').join(' / ')
    values.append(box('rs-value',label(title),el('strong','',value)))
  }
  const favorites = box('rs-favorites',label('★ Favoritas'))
  for (const item of ordered([...sheet.abilities,...sheet.equipment]).filter(i=>i.favorite)) {
    favorites.append(button(item.name, props.onAction && (() => props.onAction(item))))
  }
  return el('section','rs-tactical',box('rs-heading',marker(),el('h2','','Resumo tático')),
    slot(props,'attributes',stats),slot(props,'derived',values),slot(props,'favorites',favorites))
}

function mastery(props) {
  const {sheet,ruleset:r} = props
  const tree = box('rs-tree', el('h3','','Árvore de maestria'))
  for (const [heading,catalog] of [['Estilos de espada',r.styles],['Escolas de magia',r.schools]]) {
    const branch = el('details','rs-branch',el('summary','',heading))
    branch.open = true
    for (const [id,rule] of Object.entries(catalog)) {
      const tier = sheet.masteries.find(t=>t.track_id === id)?.tier_id
      const steps = el('ol','rs-path')
      for (const [i,key] of r.tier_order.entries()) {
        const dot = el('li',i <= r.tier_order.indexOf(tier) ? 'rs-reached' : '')
        dot.title = dot.textContent = nameOf(r.tiers,key)
        if (tier === key) dot.setAttribute('aria-current','step')
        steps.append(dot)
      }
      branch.append(box('rs-track',el('strong','',rule.name),steps,
        el('span','',tier ? nameOf(r.tiers,tier) : 'Sem maestria')))
    }
    tree.append(branch)
  }
  return tree
}

function entries(props, list, categories) {
  const {ruleset:r,onAction} = props
  const filters = box('rs-filters')
  const cards = box('rs-cards')
  let category = null, favorites = false
  const rows = ordered(list).map(item => {
    const costs = Object.entries(item.costs ?? {}).map(([key,value])=>value+' '+nameOf(r.resources,key))
    if (item.quantity != null) costs.push('× '+item.quantity)
    const head = el('summary','',box('rs-entry-name',label(nameOf(categories,item.category_id)),
      el('strong','',(item.favorite ? '★ ' : '') + item.name)),
      el('span','rs-cost',costs.join(' · ')))
    const meta = [item.tier_id && 'Patente · '+nameOf(r.tiers,item.tier_id),item.equipped && 'Equipado',
      item.weight != null && 'Peso '+item.weight,...(item.tags ?? [])].filter(Boolean)
    const card = el('details','rs-card',head,
      box('rs-tags',...meta.map(text=>el('span','',text))),
      item.formula?.trim() ? box('rs-formula',label('Fórmula'),el('code','',item.formula)) : null,
      prose(item.description_md || 'Sem descrição.'),
      button('Usar ação',onAction && (()=>onAction(item)), 'Usar ação de '+item.name))
    cards.append(card)
    return {item,card}
  })
  const empty = el('p','rs-empty','Nenhuma entrada nesta seleção.')
  function update() {
    for (const {card,item} of rows) {
      card.hidden = (favorites && !item.favorite) || (category !== null && category !== item.category_id)
    }
    empty.hidden = rows.some(({card})=>!card.hidden)
    for (const [key,node] of choices) node.setAttribute('aria-pressed',String(key === category))
    star.setAttribute('aria-pressed', String(favorites))
  }
  const choices = new Map()
  for (const key of [null,...new Set(list.map(item=>item.category_id))]) {
    const select = button(key === null ? 'Todas' : nameOf(categories,key),()=>{category = key; update()})
    choices.set(key,select)
    filters.append(select)
  }
  const star = button('★ Favoritas',()=>{favorites = !favorites; update()})
  filters.append(star)
  update()
  return box('rs-entries',filters,cards,empty)
}

export function GrimoireTabs(props) {
  const {sheet,ruleset:r} = props
  const tabs = [
    ['Skills & Combate',entries(props,sheet.abilities.filter(a=>a.kind==='skill'),r.skill_categories)],
    ['Magias & Estilos',box('rs-magic',magicCircle(),entries(props,sheet.abilities.filter(a=>a.kind==='spell'),r.schools),mastery(props))],
    ['Equipamento',entries(props,sheet.equipment,r.equipment_categories)],
    ['Idiomas & Lore',box('',el('h3','','Idiomas'),box('rs-tags',...sheet.language_ids.map(id=>
      el('span','',nameOf(r.languages,id)))),el('h3','','Biografia'),prose(sheet.biography_md))]
  ]
  const menu = box('rs-tabs')
  menu.role = 'tablist'
  menu.setAttribute('aria-label','Grimório')
  const panels = box('rs-pages')
  function activate(index) {
    Array.from(menu.children).forEach((tab,i)=>{
      tab.tabIndex = i === index ? 0 : -1
      tab.setAttribute('aria-selected',String(i === index))
      panels.children[i].hidden = i !== index
    })
    menu.setAttribute('aria-orientation',matchMedia('(min-width:1081px)').matches?'vertical':'horizontal')
  }
  tabs.forEach(([title,content],i)=>{
    const tab = button(title,()=>activate(i))
    tab.id = 'tab-'+crypto.randomUUID()
    tab.role = 'tab'
    const panel = box('rs-page',content)
    panel.id = tab.id+'-panel'
    panel.role = 'tabpanel'
    panel.tabIndex = 0
    panel.setAttribute('aria-labelledby',tab.id)
    tab.setAttribute('aria-controls',panel.id)
    tab.onfocus = () => activate(i)
    tab.onkeydown = e=>{
      const index = {ArrowLeft:i-1,ArrowUp:i-1,ArrowRight:i+1,ArrowDown:i+1,Home:0,End:tabs.length-1}[e.key]
      if (typeof index !== 'number') return
      e.preventDefault()
      const next = (index+tabs.length)%tabs.length
      activate(next)
      menu.children[next].focus()
    }
    menu.append(tab)
    panels.append(panel)
  })
  const book = el('section','rs-grimoire',box('rs-heading',marker(),el('h2','','Grimório de Ranoa')),
    box('rs-book',menu,panels))
  activate(0)
  return slot(props,'grimoire',book)
}

export function SheetView(props) {
  const root = box('sheet-grid',GuildCardSidebar(props),TacticalHeader(props),GrimoireTabs(props))
  root.dataset.mode = props.mode
  return root
}
