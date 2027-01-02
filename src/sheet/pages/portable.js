import {importSheet,exportSheet} from '../state/controller.js'
import {portraitUrl,rememberPortrait} from '../components/edit/forge.js'

// A API recebe apenas CharacterSheet. O pacote opcional circula entre navegadores.
export async function portableSheet(id){
  const sheet=JSON.parse(await (await exportSheet(id)).text())
  const image=portraitUrl(sheet.portrait)
  if(!image?.startsWith('data:image/'))throw Error('Envie e salve uma imagem PNG, JPEG ou WebP para exportar com retrato.')
  return new Blob([JSON.stringify({format:'ranoa-1',sheet,image})],{type:'application/json'})
}

export async function readFile(file){
  const data=JSON.parse(await file.text())
  if(data?.format!=='ranoa-1')return {snapshot:await importSheet(file)}
  const snapshot=await importSheet(new Blob([JSON.stringify(data.sheet)]))
  const {image}=data
  if(!snapshot.sheet.portrait||typeof image!=='string'||!/^data:image\/(png|jpeg|webp);base64,[a-zA-Z0-9+/]+=*$/.test(image))
    throw Error('Retrato inválido no pacote.')
  const check=new Image()
  check.src=image
  await check.decode()
  return {snapshot,image}
}

export function attach(snapshot,image){
  const portrait=snapshot.sheet.portrait
  const current=portraitUrl(portrait)
  if(current && current!==image)portrait.asset_id=crypto.randomUUID()
  return rememberPortrait(portrait.asset_id,image)
}
