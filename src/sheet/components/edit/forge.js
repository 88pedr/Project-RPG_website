import {el,field,button,tags} from './fields.js'
import {lists} from './drawers.js'
const assets=new Map()
const account=location.pathname.startsWith('/app/grimorio/')
export function portraitUrl(p){
  if(!p)return
  if(account)return assets.get(p.asset_id)
  try{return assets.get(p.asset_id)||localStorage.getItem('portrait:'+p.asset_id)}
  catch{return assets.get(p.asset_id)}
}
export function rememberPortrait(id,url){
  assets.set(id,url)
  if(account)return true
  try{localStorage.setItem('portrait:'+id,url);return true}
  catch{return false}
}
function portrait(box,p,mutate){
  const image=el('img','',{alt:'Prévia do retrato',referrerPolicy:'no-referrer'})
  const frame=el('div','',{className:'portrait-frame'})
  frame.append(image)
  const note=el('small','',{role:'status'})
  box.append(frame,note)
  const settings={x:.5,y:.5,zoom:1,...p}
  function preview(){
    const point=settings.x*100+'% '+settings.y*100+'%'
    Object.assign(image.style,{objectPosition:point,transformOrigin:point,transform:'scale('+settings.zoom+')'})
    if(settings.asset_id)mutate(s=>s.portrait={...settings})
  }
  async function use(url){
    try{
      const test=new Image()
      test.referrerPolicy='no-referrer'
      test.src=url
      await test.decode()
      if(!box.isConnected)return
      image.src=url
      settings.asset_id=crypto.randomUUID()
      const stored=rememberPortrait(settings.asset_id,url)
      note.textContent=account?'Salve para guardar o retrato na conta':
        stored?'Retrato local deste navegador':'Retrato temporário até recarregar'
      preview()
    }catch{note.textContent='Imagem inválida ou inacessível'}
  }
  const src=portraitUrl(p)
  if(src)image.src=src
  else {
    frame.hidden=true
    if(p)note.textContent='Imagem ausente neste navegador. Importe a ficha com retrato ou selecione a imagem.'
  }
  image.onload=()=>frame.hidden=false
  const file=field(box,'Enviar retrato',null,()=>{},'file',{accept:'image/jpeg,image/png,image/webp'})
  file.onchange=()=>{
    const f=file.files[0]
    if(!f)return
    if(account&&f.size>2*1024*1024){note.textContent='O limite é 2 MiB';return}
    if(!/^image\/(png|jpeg|webp)$/.test(f.type)){note.textContent='Use PNG, JPEG ou WebP';return}
    const reader=new FileReader()
    reader.onload=()=>use(reader.result)
    reader.readAsDataURL(f)
  }
  const url=field(box,'URL do retrato','',()=>{},'url')
  box.append(button('Pré-visualizar URL',()=>{
    if(account&&!url.value.startsWith('https://')){note.textContent='Use HTTPS';return}
    if(/^https?:\/\//i.test(url.value)&&url.reportValidity())use(url.value)
    else note.textContent='Use HTTP ou HTTPS'
  }),button('Remover retrato',()=>mutate(s=>s.portrait=null,true)))
  for(const [key,title,min,max] of [['zoom','Zoom',1,4],['x','Horizontal',0,1],['y','Vertical',0,1]]){
    field(box,title,settings[key],v=>{settings[key]=v;preview()},'range',{min,max,step:.01})
  }
  if(p){
    const point=p.x*100+'% '+p.y*100+'%'
    Object.assign(image.style,{objectPosition:point,transformOrigin:point,transform:'scale('+p.zoom+')'})
  }
}
export function editors(control,rules){
  const sheet=control.state.sheet
  function mutate(fn,rebuild=false){
    const next=structuredClone(control.state.sheet)
    fn(next)
    control.onChange(next,rebuild)
  }
  function slot(title,draw){
    return ()=>{
      const box=el('section','',{className:'forge'})
      box.append(el('h3',title))
      draw(box)
      return box
    }
  }
  return {
    portrait:slot('Retrato',box=>portrait(box,sheet.portrait,mutate)),
    identity:slot('Cartão da Guilda',box=>{
      field(box,'Nome',sheet.name,v=>mutate(s=>s.name=v),'text',{maxLength:account?80:120})
      for(const [key,title] of Object.entries({alias:'Apelido',race:'Raça',origin:'Origem'}))
        field(box,title,sheet[key],v=>mutate(s=>s[key]=v||null),'text',{maxLength:120})
      field(box,'Idade',sheet.age,v=>mutate(s=>s.age=v),'number',{min:0})
      field(box,'Rank',sheet.rank_id,v=>mutate(s=>s.rank_id=v),rules.ranks)
      field(box,'Atlas · IDs separados por vírgula',sheet.locations.map(l=>l.location_id).join(', '),
        v=>mutate(s=>s.locations=tags(v).map(location_id=>({location_id}))))
      for(const [id,l] of Object.entries(rules.languages))
        field(box,l.name,sheet.language_ids.includes(id),v=>mutate(s=>{
          s.language_ids=v?[...s.language_ids,id]:s.language_ids.filter(x=>x!==id)
        }),'checkbox')
    }),
    resources:slot('Reservas',box=>{
      sheet.resources.forEach((r,i)=>{
        const rule=rules.resources[r.id]
        field(box,rule.name+' atual',r.current,v=>mutate(s=>s.resources[i].current=v),'number',{min:0})
        field(box,'Máximo manual · '+rule.name,r.manual_override,v=>mutate(s=>s.resources[i].manual_override=v),'number',
          {min:rule.minimum,max:rule.maximum,placeholder:'Automático'})
        if(rule.allows_silent_casting)field(box,'Conjuração silenciosa · '+rule.name,r.silent_casting,
          v=>mutate(s=>s.resources[i].silent_casting=v),'checkbox')
      })
    }),
    attributes:slot('Atributos',box=>{
      box.append(el('output'))
      for(const [i,a] of sheet.attributes.entries()){
        const rule=rules.attributes[a.id]
        const line=el('div','',{className:'line'})
        for(const key of ['base','manual_override'])
          field(line,rule.name+(key==='base'?' · base':' · manual'),a[key],v=>mutate(s=>s.attributes[i][key]=v),
            'number',{min:rule.minimum,max:rule.maximum,step:1,placeholder:'Automático'})
        box.append(line)
      }
    }),
    grimoire:slot('Grimório de Ranoa',box=>{
      lists(box,sheet,rules,mutate)
      box.append(el('h3','Maestrias'))
      for(const [id,track] of Object.entries({...rules.schools,...rules.styles})){
        field(box,track.name,sheet.masteries.find(m=>m.track_id===id)?.tier_id||'',v=>mutate(s=>{
          s.masteries=s.masteries.filter(m=>m.track_id!==id)
          if(v)s.masteries.push({track_id:id,tier_id:v})
        }),{'':'Sem rank',...Object.fromEntries(rules.tier_order.map(k=>[k,rules.tiers[k]]))})
      }
      field(box,'Biografia Markdown',sheet.biography_md,v=>mutate(s=>s.biography_md=v),'textarea')
    })
  }
}
