const account=globalThis.location?.pathname.startsWith('/app/grimorio/')
const api = account?'/app/grimorio/api/':'/demo/api/'
function path(id) {
  if (!/^[a-z0-9][a-z0-9_-]{0,79}$/.test(id)) throw Error('ID inválido')
  return 'sheets/' + id
}
async function request(route, method='GET', data) {
  const response = await fetch(api + route, {method, cache:'no-store',
    headers: data ? {'Content-Type':'application/json'} : {},
    body: data instanceof Blob ? data : JSON.stringify(data)})
  if (!response.ok) {
    const detail = (await response.json().catch(()=>null))?.error
    throw Object.assign(Error(detail?.message || 'Falha HTTP ' + response.status), {status:response.status})
  }
  return route.endsWith('/export') ? response.blob() : response.json()
}
export const loadSheet = id => request(path(id))
export const saveSheet = (sheet, expected_revision,image) => request(path(sheet.id),'PUT',{sheet,expected_revision,image})
export const importSheet = file => request('import','POST',file)
export const exportSheet = id => request(path(id)+'/export')
export const resolveDraft = sheet => request('resolve','POST',sheet)

export function controller(snapshot, notify, resolve=resolveDraft, save=saveSheet) {
  let history=[], generation=0
  const state={...snapshot,mode:'view',busy:false,error:null}
  function reset() {
    generation++
    history=[]
    Object.assign(state,snapshot,{mode:'view',error:null,busy:false,dirty:false,conflict:false})
    notify(true)
  }
  function edit() {
    if(state.mode==='view') {
      state.mode='edit'
      state.sheet=structuredClone(snapshot.sheet)
      notify(true)
    }
  }
  async function project(sheet,rebuild) {
    const token=++generation
    Object.assign(state,{sheet,resolved:null,error:null,dirty:!!snapshot.unsaved||JSON.stringify(sheet)!==JSON.stringify(snapshot.sheet)})
    notify(rebuild)
    try {
      // Ask core for maxima independently of potentially excessive current values.
      const probe=structuredClone(sheet)
      probe.resources.forEach(r=>{if(Number.isInteger(r.current) && r.current>=0)r.current=0})
      const {resolved}=await resolve(probe)
      if(token!==generation)return
      let adjusted=false
      for(const r of sheet.resources) {
        const max=resolved.resource_maxima[r.id]
        if(r.current>max){r.current=max;adjusted=true}
      }
      state.resolved=resolved
      state.dirty=!!snapshot.unsaved||JSON.stringify(sheet)!==JSON.stringify(snapshot.sheet)
      notify(adjusted)
    } catch(e) {
      if(token===generation){state.error=e.message;notify(false)}
    }
  }
  function change(next,rebuild=true) {
    if(state.busy || state.mode!=='edit')return
    for(const key of ['id','ruleset_id','schema_version','ruleset_version'])
      if(next[key]!==state.sheet[key])throw Error('Versão ou identidade incompatível')
    history.push(state.sheet)
    return project(structuredClone(next),rebuild)
  }
  async function commit() {
    if(state.busy || !state.resolved || state.mode!=='edit'||state.conflict)return
    state.busy=true
    notify(false)
    try {
      snapshot=await save(state.sheet,snapshot.revision)
      reset()
    } catch(e) {
      state.busy=false
      state.error=e.message
      state.conflict=e.status===409 || !e.status || e.status>=500
      notify(false)
    }
  }
  return {state,onEdit:edit,onChange:change,onSave:commit,
    onCancel(){if(!state.busy)reset()},
    undo(){if(!state.busy && history.length)return project(history.pop(),true)}}
}
