export function el(tag,text='',props={}) {
  return Object.assign(document.createElement(tag),{textContent:text},props)
}
export function button(label,onclick) {
  return el('button',label,{type:'button',onclick})
}
export function field(parent,title,value,apply,type='text',options={}) {
  const label=el('label',title)
  const select=typeof type==='object'
  const input=el(select?'select':type==='textarea'?'textarea':'input')
  if(select)for(const [id,row] of Object.entries(type))input.add(new Option(row.name??row,id))
  else if(type!=='textarea')input.type=type
  Object.assign(input,options)
  if(type==='checkbox')input.checked=!!value
  else if(type!=='file')input.value=value??''
  input.oninput=()=>apply(type==='checkbox'?input.checked:type==='number'||type==='range'?
    (input.value===''?null:input.valueAsNumber):input.value)
  label.append(input)
  parent.append(label)
  return input
}
export const tags=text=>text.split(',').map(t=>t.trim()).filter(Boolean)
export function preview(parent,text) {
  parent.replaceChildren()
  for(const part of text.split(/(\*\*[^*]+\*\*)/g))
    parent.append(part.startsWith('**')&&part.endsWith('**')?el('strong',part.slice(2,-2)):document.createTextNode(part))
}
