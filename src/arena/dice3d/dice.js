import * as T from 'three'

const up = new T.Vector3(0,1,0)
const shapes = {4:T.TetrahedronGeometry,6:T.BoxGeometry,8:T.OctahedronGeometry,
  12:T.DodecahedronGeometry,20:T.IcosahedronGeometry}
const tau = Math.PI*2

// Pentagonal trapezohedron. Each kite consists of two coplanar triangles.
function ten(){
  const points=[]
  const c=Math.cos(Math.PI/5), h=(1-c)/(1+c)
  const rim=i=>new T.Vector3(Math.cos(i*Math.PI/5),i%2?h:-h,Math.sin(i*Math.PI/5))
  for(let i=0;i<10;i++){
    const pole=new T.Vector3(0,i%2?-1:1,0)
    for(const j of [-1,1]){
      const a=rim(i),b=rim(i+j)
      if(a.clone().cross(b).dot(pole)<0) points.push(pole,b,a)
      else points.push(pole,a,b)
    }
  }
  const g=new T.BufferGeometry().setFromPoints(points)
  g.computeVertexNormals()
  return g
}

export function geometry(faces){
  const mesh=faces===10?ten():faces===6?new T.BoxGeometry(1.25,1.25,1.25):new shapes[faces](1)
  const normals=[], centers=[], counts=[]
  const vertices=mesh.index?mesh.toNonIndexed():mesh
  const pos=vertices.attributes.position
  for(let i=0;i<pos.count;i+=3){
    const tri=new T.Triangle(...[0,1,2].map(j=>new T.Vector3().fromBufferAttribute(pos,i+j)))
    const n=tri.getNormal(new T.Vector3())
    let index=normals.findIndex(v=>v.dot(n)>.999999)
    if(index<0){
      index=normals.push(n)-1
      centers.push(new T.Vector3())
      counts.push(0)
    }
    centers[index].add(tri.getMidpoint(new T.Vector3()))
    counts[index]++
  }
  centers.forEach((p,i)=>p.divideScalar(counts[i]))
  if(vertices!==mesh) vertices.dispose()
  return {mesh,normals,centers}
}

export function plan({faces,count,results,total,modifier=0,physics_seed}){
  if(![4,6,8,10,12,20,100].includes(faces)||!Number.isInteger(count)||count<1||count>100||
    !Array.isArray(results)||results.length!==count||!Number.isInteger(modifier)||
    results.some(n=>!Number.isInteger(n)||n<1||n>faces)||
    results.reduce((a,b)=>a+b,modifier)!==total||!/^[a-f0-9]{32}$/.test(physics_seed))
    throw new RangeError('Rolagem inválida')
  // Only choreography is pseudo-random. Results always come from the server.
  let seed=1
  for(const ch of physics_seed) seed=Math.imul(seed^ch.charCodeAt(0),16777619)
  const next=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
  const dice=[]
  function add(f,index,factor){
    const {mesh,normals}=geometry(f)
    const end=new T.Quaternion().setFromUnitVectors(normals[index],up)
    mesh.dispose()
    dice.push({faces:f,factor,index,end,axis:new T.Vector3(next(),next(),next()).normalize(),
      turns:2+next()*3,drift:next()-.5})
  }
  for(const n of results){
    if(faces===100){add(10,Math.floor(n%100/10),10);add(10,n%10,1)}
    else add(faces,n-1,0)
  }
  return dice
}

export function pose(d,t){
  const left=1-Math.max(0,Math.min(1,t))
  const rotation=new T.Quaternion().setFromAxisAngle(d.axis,tau*d.turns*left*left).multiply(d.end)
  const phase=(1-left)*3%1
  return {rotation,x:d.drift*left,z:2*left*left,y:4*phase*(1-phase)*left}
}
