// Geometrias estáticas. Dados do personagem entram apenas como texto ou cor validada.
function ornament(viewBox, name, paths) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  svg.setAttribute('viewBox', viewBox)
  svg.setAttribute('class', 'ranoa-' + name)
  svg.setAttribute('aria-hidden', 'true')
  svg.setAttribute('fill', 'none')
  svg.setAttribute('stroke', 'currentColor')
  svg.innerHTML = paths
  return svg
}

export function frame() {
  const svg = ornament('0 0 180 240', 'frame', `
    <path d="M16 3H164L177 16V224L164 237H16L3 224V16Z M20 8H160L172 20V220L160 232H20L8 220V20Z"/>
    <path fill="currentColor" d="M3 39V16L16 3H39L20 10 10 20Z M141 237H164L177 224V201L170 220 160 230Z"/>`)
  svg.setAttribute('preserveAspectRatio', 'none')
  return svg
}

export function seal(rank) {
  const svg = ornament('0 0 80 92', 'seal', `
    <path fill="currentColor" stroke="#e2c483" d="M19 45H61V88L40 76 19 88Z"/>
    <circle cx="40" cy="38" r="36" fill="#231f1b" stroke="#e2c483" stroke-width="2"/>
    <circle cx="40" cy="38" r="30" stroke-width="4"/>
    <text x="40" y="48" text-anchor="middle" fill="#fbf8f1" stroke="none" font-size="31"/>
    <text x="40" y="66" text-anchor="middle" fill="#e2c483" stroke="none" font-size="13"/>`)
  if (/^#[a-f0-9]{6}$/i.test(rank.color)) svg.style.color = rank.color
  const [name, symbol] = svg.querySelectorAll('text')
  name.textContent = rank.name
  symbol.textContent = rank.insignia
  return svg
}

export function magicCircle() {
  return ornament('0 0 200 200', 'circle', `
    <circle cx="100" cy="100" r="97"/><circle cx="100" cy="100" r="91" stroke-dasharray="1 5" stroke-width="6"/>
    <circle cx="100" cy="100" r="84"/><circle cx="100" cy="100" r="55"/>
    <path d="M100 16L173 142H27Z M100 184L27 58H173Z M16 100L142 27V173Z M184 100L58 173V27Z"/>`)
}

export const divider = () => ornament('0 0 200 12','divider',
  '<path d="M0 6H88L94 2 100 10 106 2 112 6H200 M94 10L100 2 106 10"/>')
export const marker = () => ornament('0 0 20 27','marker',
  '<path fill="currentColor" d="M2 1H18V25L10 18 2 25Z"/><path stroke="var(--paper)" d="M10 5L13 10 10 15 7 10Z"/>')
