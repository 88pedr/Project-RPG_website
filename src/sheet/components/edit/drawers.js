import {el,field,button,tags,preview} from './fields.js'

export function SkillSpellDrawer(form,item,rules) {
  item.kind??='skill'
  const category=el('div')
  function refresh(){
    const spell=item.kind==='spell'
    const catalog=spell?rules.schools:rules.skill_categories
    if(!Object.hasOwn(catalog,item.category_id))item.category_id=Object.keys(catalog)[0]
    category.replaceChildren()
    field(category,spell?'Escola':'Categoria',item.category_id,v=>item.category_id=v,catalog,{required:true})
  }
  field(form,'Tipo',item.kind,v=>{item.kind=v;refresh()},{skill:'Habilidade',spell:'Magia'})
  form.append(category)
  refresh()
}
function details(form,item,rules){
  const tiers=Object.fromEntries(rules.tier_order.map(id=>[id,rules.tiers[id]]))
  field(form,'Patente',item.tier_id??'',v=>item.tier_id=v||null,{'':'Sem patente',...tiers})
  field(form,'Fórmula',item.formula,v=>item.formula=v||null,'text',{maxLength:1000})
  item.costs??={}
  for(const [id,r] of Object.entries(rules.resources))
    field(form,'Custo · '+r.name,item.costs[id],v=>{
      if(v===null)delete item.costs[id]
      else item.costs[id]=v
    },'number',{min:0})
}
export function ItemDrawer(form,item,rules) {
  item.category_id??=Object.keys(rules.equipment_categories)[0]
  item.quantity??=1
  field(form,'Categoria',item.category_id,v=>item.category_id=v,rules.equipment_categories,{required:true})
  field(form,'Quantidade',item.quantity,v=>item.quantity=v,'number',{min:1,required:true})
  field(form,'Equipado',item.equipped,v=>item.equipped=v,'checkbox')
}
const titles={abilities:'Habilidades e magias',equipment:'Equipamentos',traits:'Traços'}
function drawer(key,source,rules,submit) {
  const item=structuredClone(source??{id:crypto.randomUUID(),tags:[],favorite:false})
  const dialog=el('dialog')
  dialog.setAttribute('aria-label',titles[key])
  const form=el('form')
  form.append(el('h2',titles[key]))
  field(form,'Nome',item.name,v=>item.name=v,'text',{required:true,maxLength:120,autofocus:true})
  if(key==='abilities')SkillSpellDrawer(form,item,rules)
  if(key==='equipment')ItemDrawer(form,item,rules)
  field(form,'Favorito',item.favorite,v=>item.favorite=v,'checkbox')
  field(form,'Tags separadas por vírgula',item.tags?.join(', '),v=>item.tags=tags(v))
  if(key==='equipment')field(form,'Peso unitário',item.weight??0,v=>item.weight=v,'number',{min:0,required:true})
  if(key!=='abilities'){
    item.attribute_bonuses??={}
    for(const [id,a] of Object.entries(rules.attributes))field(form,'Bônus · '+a.name,item.attribute_bonuses[id],v=>{
      if(v===null)delete item.attribute_bonuses[id]
      else item.attribute_bonuses[id]=v
    },'number')
  }
  const output=el('article')
  const match=/^Patente: ([^\n]*)\nFórmula: ([^\n]*)\n\n/.exec(item.description_md||'')
  // Reconhecer apenas o cabeçalho gerado pela primeira versão da Forja.
  if(key!=='traits'){
    if(match && !item.tier_id && !item.formula && (!match[1]||Object.hasOwn(rules.tiers,match[1]))){
      item.tier_id=match[1]||null
      item.formula=match[2]
      item.description_md=item.description_md.slice(match[0].length)
    }
    details(form,item,rules)
  }
  item.description_md??=''
  field(form,'Descrição Markdown · **negrito**',item.description_md,v=>{
    item.description_md=v
    preview(output,v)
  },'textarea')
  preview(output,item.description_md)
  form.append(output,button('Cancelar',()=>dialog.close()),el('button','Aplicar',{type:'submit'}))
  form.onsubmit=e=>{e.preventDefault();dialog.close();submit(item)}
  dialog.append(form)
  dialog.onclose=()=>dialog.remove()
  document.body.append(dialog)
  dialog.showModal()
}
export function lists(parent,sheet,rules,mutate){
  for(const [key,title] of Object.entries(titles)){
    const list=[...sheet[key]].sort((a,b)=>(a.order??0)-(b.order??0)||(a.id<b.id?-1:1))
    const publish=rows=>mutate(s=>s[key]=rows.map((row,order)=>({...row,order})),true)
    parent.append(el('h3',title),button('Adicionar · '+title,()=>drawer(key,null,rules,item=>publish([...list,item]))))
    list.forEach((row,i)=>{
      const line=el('div','',{className:'line'})
      const replace=item=>publish(list.with(i,item))
      line.append(button(row.name,()=>drawer(key,row,rules,replace)))
      for(const [label,fn] of [
        [row.favorite?'★':'☆',()=>replace({...row,favorite:!row.favorite})],
        ['↑',()=>publish(list.with(i,list[i-1]).with(i-1,row))],
        ['↓',()=>publish(list.with(i,list[i+1]).with(i+1,row))],
        ['Excluir',()=>{if(confirm('Excluir '+row.name+'?'))publish(list.filter(x=>x!==row))}]
      ]){
        const action=button(label,fn)
        action.setAttribute('aria-label',({'★':'Desfavoritar','☆':'Favoritar','↑':'Subir','↓':'Descer'}[label]||label)+' '+row.name)
        action.disabled=(label==='↑'&&!i)||(label==='↓'&&i===list.length-1)
        line.append(action)
      }
      parent.append(line)
    })
  }
}
