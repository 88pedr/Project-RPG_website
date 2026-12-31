import http from 'k6/http'
import {Trend} from 'k6/metrics'
import {sleep} from 'k6'

const catalog = new Trend('catalog', true)
const pins = new Trend('pins', true)
const archive = new Trend('archive', true)
const root = 'http://atlas6api:8000/app'
export const options = {
  setupTimeout:'6m',
  scenarios:{users:{executor:'per-vu-iterations',vus:50,iterations:5,maxDuration:'3m'}},
  thresholds:{catalog:['p(95)<100'],pins:['p(95)<200'],archive:['max<5000'],http_req_failed:['rate==0']}
}
function call(method,path,data,metric){
  const r=http.request(method,root+path,data?JSON.stringify(data):null,{headers:{'Content-Type':'application/json'}})
  if(r.status<200 || r.status>=300) throw Error(method+' '+path+' '+r.status)
  if(metric)metric.add(r.timings.duration)
  return r.status===204?null:r.json()
}
export function setup(){
  const accounts=[]
  for(let i=0;i<50;i++){
    http.cookieJar().clear(root+"/atlas")
    const data={email:Date.now()+'-'+i+'@example.test',password:'local-qa-'+Math.random()}
    call('POST','/register',data)
    call('POST','/login',data)
    const id=call('POST','/atlas/campaigns').campaign_id
    const token=http.cookieJar().cookiesForURL(root+'/atlas').mushoko_sessao[0]
    accounts.push({id,token})
  }
  return accounts
}
export default function(accounts){
  const {id,token}=accounts[__VU-1]
  http.cookieJar().set(root,'mushoko_sessao',token,{path:'/app'})
  const q='?campaign_id='+id
  const body={title:'M5',point:{x:0.4,y:0.5},category:'evento',continent_id:'central'}
  call('GET','/atlas/catalog',null,catalog)
  const key=call('POST','/atlas/pins'+q,body,pins).id
  const item='/atlas/pins/'+key+q
  call('GET',item,null,pins)
  call('PUT',item,{...body,visibility:'publico'},pins)
  call('DELETE',item,null,pins)
  const backup=call('POST','/atlas/backup'+q,null,archive)
  const data=call('GET','/atlas/backup/'+backup.id+'/download',null,archive)
  call('POST','/atlas/restore'+q,data,archive)
  sleep(1)
}
