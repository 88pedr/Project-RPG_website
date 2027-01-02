import {portableSheet,readFile,attach} from './portable.js'
import {controller,saveSheet,loadSheet,exportSheet} from '../state/controller.js'
import {editors,portraitUrl,rememberPortrait} from '../components/edit/forge.js'
import {SheetView,TacticalHeader} from '../components/view/index.js'
const $=id=>document.getElementById(id)
const account=location.pathname.startsWith('/app/grimorio/')
let updateNav
if(account){
  $('demo').hidden=true
  $('demo').replaceChildren(new Option('Minha ficha','me'))
  const {navigation}=await import('/src/APP/navegacao.js')
  updateNav=navigation($('bar'),'Grimório de Ranoa')
  $('atlas').remove()
}else{
  $('demo').hidden=false
  $('demo').replaceChildren(new Option('Guilda','sword_guild'),new Option('Ranoa','ranoa_student'))
}
let control,ruleset,places,loading=false,previous,preview=false
function onOpenLocationInAtlas(id){
  if(account){
    const query=new URLSearchParams({location_id:id})
    const campaign=new URLSearchParams(location.search).get('campaign_id')
    if(campaign)query.set('campaign_id',campaign)
    window.open('/app/atlas/?'+query,'_blank')
    return
  }
  $('atlas').querySelector('img').src='/demo/world.webp'
  const place=places[id]
  if(!place)return
  $('place').textContent=place.name
  $('pin').hidden=!place.point
  $('coordinates').textContent=place.point?.join(' · ')||'Sem coordenadas'
  if(place.point){
    $('pin').style.left=place.point[0]*100+'%'
    $('pin').style.top=place.point[1]*100+'%'
  }
  $('atlas').showModal()
}
function syncSelection(){
  const id=control.state.sheet.id
  if(![...$('demo').options].some(o=>o.value===id))$('demo').add(new Option(control.state.sheet.name,id))
  $('demo').value=id
  if(!account)history.replaceState(null,'','?id='+encodeURIComponent(id))
}
$('preview').onclick=()=>{preview=!preview;render(true)}
function theme(value){
  document.documentElement.dataset.theme=value
  try{localStorage.setItem('sheet-theme',value)}catch{}
}
try{theme(localStorage.getItem('sheet-theme')||'light')}catch{}
$('theme').onclick=()=>theme(document.documentElement.dataset.theme==='dark'?'light':'dark')
function props(){
  const state=control.state
  return {...state,mode:preview?"view":state.mode,ruleset,portraitUrl:portraitUrl(state.sheet.portrait),
    slots:!preview&&state.mode==='edit'?editors(control,ruleset):{},
    locationNames:Object.fromEntries(Object.entries(places).map(([id,p])=>[id,p.name])),
    onOpenLocationInAtlas:window.onOpenLocationInAtlas??onOpenLocationInAtlas,
    onAction(entry){
      const costs=Object.entries(entry.costs??{}).map(([id,n])=>ruleset.resources[id].name+' '+n)
      $('message').textContent=[entry.name,entry.formula,...costs,entry.description_md].filter(Boolean).join(' · ')
      $('message').scrollIntoView({block:'nearest'})
    },
    onResourceDelta(id,delta){
      const next=structuredClone(state.sheet)
      const pool=next.resources.find(r=>r.id===id)
      if(!state.resolved)return
      pool.current=Math.max(0,Math.min(state.resolved.resource_maxima[id],pool.current+delta))
      control.onEdit()
      preview=true
      control.onChange(next)
    }}
}
function render(full){
  const s=control.state,editing=s.mode==='edit',root=$('sheet')
  if(!editing)preview=false
  $('preview').hidden=!editing
  $('preview').textContent=preview?'Voltar à Forja':'Prévia da Mesa'
  $('preview').disabled=s.busy||(!preview&&!s.resolved)
  root.inert=s.busy||loading
  $('bar').inert=loading
  for(const id of ['save','cancel','undo'])$(id).hidden=!editing
  for(const id of ['edit','read','write','portable'])$(id).hidden=editing
  for(const id of ['cancel','undo','reload','demo'])$(id).disabled=s.busy
  $('save').disabled=s.busy||!s.resolved||s.conflict
  $('status').textContent=s.busy?'Salvando…':s.dirty?'Alterações não salvas':editing?'Forja':'Mesa'
  updateNav?.(editing,preview)
  $('message').textContent=(s.error||'')+(s.conflict?' Recarregue a ficha antes de salvar.':'')
  if(full||preview){
    const controls=()=>[...root.querySelectorAll('input,textarea,button,select')]
    const index=controls().indexOf(document.activeElement)
    root.replaceChildren(SheetView(props()))
    if(index>=0)controls()[index]?.focus({preventScroll:true})
  }else if(editing){
    const summary=TacticalHeader(props())
    for(const key of ['derived','favorites']){
      const selector='[data-slot="'+key+'"]'
      const part=summary.querySelector(selector)
      if(part)root.querySelector(selector)?.replaceWith(part)
    }
  }
  if(editing){
    const output=root.querySelector('.forge output')
    const resolved=s.resolved
    if(output)output.textContent=resolved?['attributes','resource_maxima'].flatMap(k=>
      Object.entries(resolved[k]).map(([id,n])=>(k==='attributes'?ruleset.attributes:ruleset.resources)[id].name+' '+n)).join(' · '):'Calculando…'
  }
}
function discard(){return !control?.state.dirty||confirm('Descartar alterações não salvas?')}
async function open(id,file){
  if(loading||control?.state.busy)return
  loading=true
  $('bar').inert=$('sheet').inert=true
  try{
    if(!discard())return
    places??=await fetch(account?'/app/grimorio/places':'/demo/places').then(r=>r.json())
    ruleset??=await fetch(account?'/app/grimorio/rules':'/data/rulesets/mushoku_default.json').then(r=>r.json())
    const {snapshot:imported,image}=file?await readFile(file):{}
    if(account)id='me'
    if(imported)id=imported.sheet.id
    let saved
    try{saved=await loadSheet(id)}
    catch(e){if(!imported||e.status!==404)throw e}
    if(imported&&saved&&!confirm('Substituir '+saved.sheet.name+' ao salvar?'))return
    if(account&&saved?.sheet.portrait){
      const response=await fetch('/app/grimorio/portrait')
      if(!response.ok)throw Error('Não foi possível carregar o retrato')
      rememberPortrait(saved.sheet.portrait.asset_id,await response.json())
    }
    if(image&&!attach(imported,image))alert("Imagem disponível apenas nesta sessão. Guarde o pacote original.")
    preview=false
    previous=imported&&!saved?control:null
    control=controller(saved||{...imported,unsaved:true},render,undefined,account?
      (sheet,revision)=>saveSheet(sheet,revision,portraitUrl(sheet.portrait)):undefined)
    if(imported){
      control.onEdit()
      control.onChange(imported.sheet)
      if(!saved){
        control.state.dirty=true
      }
    }
    if(!imported || saved)syncSelection()
    render(true)
  }catch(e){$('message').textContent=e.message}
  finally{
    loading=false
    $('bar').inert=$('sheet').inert=false
    $('demo').value=control?.state.sheet.id||id
    if(!control)for(const key of ['edit','write','portable'])$(key).disabled=true
    else $('edit').disabled=$('write').disabled=$('portable').disabled=false
  }
}
function cancel(){
  if(!discard())return
  if(previous){control=previous;previous=null;render(true)}
  else control.onCancel()
  syncSelection()
  $('edit').focus()
}
$('cancel').onclick=cancel
$('demo').onchange=e=>open(e.target.value)
$('reload').onclick=()=>open(control?.state.sheet.id||$('demo').value)
$('edit').onclick=()=>{control.onEdit();$('sheet').querySelector('.forge input')?.focus()}
$('undo').onclick=()=>control.undo()
$('save').onclick=async()=>{await control.onSave();if(control.state.mode==="view"){previous=null;syncSelection();$("edit").focus()}}
$('read').onclick=()=>$('file').click()
$('file').onchange=e=>{const file=e.target.files[0];if(file)open(null,file);e.target.value=''}
$('write').onclick=()=>download(false)
$('portable').onclick=()=>download(true)
async function download(portable){
  try{
    const id=control.state.sheet.id
    const a=document.createElement('a')
    a.href=URL.createObjectURL(await (portable?portableSheet(id):exportSheet(id)))
    a.download=id+(portable?'.ranoa.json':'.json')
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),1000)
  }catch(e){$('message').textContent=e.message}
}
window.addEventListener('keydown',e=>{
  if(!loading&&control?.state.mode==='edit'&&(e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='z'&&!document.querySelector('dialog[open]')){
    e.preventDefault()
    control.undo()
  }
})
window.addEventListener('beforeunload',e=>{if(control?.state.dirty){e.preventDefault();e.returnValue=true}})
open(new URLSearchParams(location.search).get('id')||$('demo').value)
