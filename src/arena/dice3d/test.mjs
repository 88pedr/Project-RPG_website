import test from 'node:test'
import assert from 'node:assert/strict'
import {plan, pose, geometry} from './dice.js'
import {Vector3} from 'three'
const roll=(faces,n)=>({faces,count:1,results:[n],total:n,physics_seed:'0123456789abcdef'.repeat(2)})
for(const f of [4,6,8,10,12,20,100]) test('d'+f,()=>{
 for(let n=1;n<=f;n++){
 const dice=plan(roll(f,n))
 let sum=0
 for(const d of dice){
 const g=geometry(d.faces)
 const angles=g.normals.map(v=>v.clone().applyQuaternion(pose(d,1).rotation).dot(new Vector3(0,1,0)))
 assert.ok(Math.max(...angles)>0.999999)
 const top=angles.indexOf(Math.max(...angles))
 sum+=d.factor?top*d.factor:top+1
 assert.deepEqual(pose(d,.31),pose(d,.31))
 g.mesh.dispose()
 }
 assert.equal(sum||100,n)
 }
})
test('seed e contrato',()=>{
 const r=roll(6,3)
 assert.deepEqual(plan(r),plan(r))
 assert.notDeepEqual(plan(r),plan({...r,physics_seed:'f'.repeat(32)}))
 assert.throws(()=>plan({...r,total:0}))
})
