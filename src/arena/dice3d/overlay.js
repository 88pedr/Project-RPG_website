import * as T from 'three'
import {geometry, plan, pose} from './dice.js'

export const skins = {
  ranoa: ['Pedra de Ranoa',0x786047,'#fff2ba'],
  mana: ['Cristal de Mana',0x176aa1,'#e5ffff'],
  obsidian: ['Obsidiana Demoníaca',0x301d39,'#ffb695']
}
const up=new T.Vector3(0,1,0)

function label(value,color){
  const canvas=document.createElement('canvas')
  canvas.width=canvas.height=128
  const ctx=canvas.getContext('2d')
  ctx.font='bold 80px Georgia'
  ctx.textAlign='center'
  ctx.textBaseline='middle'
  ctx.fillStyle=color
  ctx.fillText(String(value),64,64)
  const texture=new T.CanvasTexture(canvas)
  texture.colorSpace=T.SRGBColorSpace
  return new T.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false})
}

function build(d,skin){
  const {mesh,centers,normals}=geometry(d.faces)
  const [,color,ink]=skins[skin]??skins.ranoa
  const die=new T.Mesh(mesh,new T.MeshStandardMaterial({color,flatShading:true,
    metalness:skin==='obsidian'?.65:.18,roughness:skin==='mana'?.18:.55}))
  const size=d.faces===4?1:d.faces===20?.52:.66
  normals.forEach((n,i)=>{
    const value=d.factor?String(i*d.factor).padStart(d.factor===10?2:1,'0'):i+1
    const face=new T.Mesh(new T.PlaneGeometry(size,size),label(value,ink))
    face.position.copy(centers[i]).addScaledVector(n,.004)
    face.quaternion.setFromUnitVectors(n,up).invert()
    face.rotateX(-Math.PI/2)
    die.add(face)
  })
  return die
}

// Only the receiving client invokes this after the server projects the event.
export async function play(host,event,{duration=950,hold=2400,fade=320,elapsed=0}={}){
  if(event.type!=='DICE_ROLL_3D'||event.payload.version!==1||!event.encounter_id)
    throw new RangeError('Evento inválido')
  const data=event.payload.data
  const dice=plan(data)
  const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches
  if(reduced){duration=0;fade=0}
  const canvas=document.createElement('canvas')
  Object.assign(canvas.style,{position:'absolute',inset:'0',width:'100%',height:'100%',pointerEvents:'none'})
  const gl=canvas.getContext('webgl2',{alpha:true,antialias:true})
  if(!gl)return data.total
  const renderer=new T.WebGLRenderer({canvas,context:gl,alpha:true})
  const scene=new T.Scene()
  const light=new T.DirectionalLight(0xffffff,2)
  light.position.set(3,8,4)
  scene.add(light,new T.HemisphereLight(0xffffff,0x665344,1.7))
  const camera=new T.OrthographicCamera(-1,1,1,-1,.1,100)
  camera.up.set(0,0,-1)
  camera.position.y=20
  camera.lookAt(0,0,0)
  host.append(canvas)
  canvas.setAttribute('aria-hidden','true')
  try {
    const objects=dice.map(d=>build(d,Object.hasOwn(skins,data.skin)?data.skin:'ranoa'))
    scene.add(...objects)
    const w=canvas.clientWidth||innerWidth,h=canvas.clientHeight||innerHeight
    const cols=Math.min(objects.length,Math.ceil(Math.sqrt(objects.length*w/h)))
    const rows=Math.ceil(objects.length/cols)
    const unit=Math.min(w/(cols+1),h/(rows+1))/2.6
    renderer.setPixelRatio(Math.min(devicePixelRatio,2))
    renderer.setSize(w,h,false)
    camera.right=w/(2*unit)
    camera.left=-camera.right
    camera.top=h/(2*unit)
    camera.bottom=-camera.top
    camera.updateProjectionMatrix()
    const start=performance.now()-elapsed
    await new Promise((resolve,reject)=>{
      function frame(now){
        try{
          const ms=Math.max(0,now-start)
          objects.forEach((obj,i)=>{
            const p=pose(dice[i],duration?ms/duration:1)
            obj.position.set((i%cols-(cols-1)/2)*2.6+p.x,p.y,
              (Math.floor(i/cols)-(rows-1)/2)*2.6+p.z)
            obj.quaternion.copy(p.rotation)
          })
          renderer.render(scene,camera)
          const after=ms-duration-hold
          if(after>=fade||!canvas.isConnected)return resolve()
          if(after>0)canvas.style.opacity=String(1-after/fade)
          if(ms<duration||after>=0)requestAnimationFrame(frame)
          else setTimeout(()=>requestAnimationFrame(frame),-after)
        }catch(error){reject(error)}
      }
      frame(performance.now())
    })
    return data.total
  } finally {
    scene.traverse(obj=>{
      obj.geometry?.dispose()
      obj.material?.map?.dispose()
      obj.material?.dispose()
    })
    renderer.dispose()
    renderer.forceContextLoss()
    canvas.remove()
  }
}
