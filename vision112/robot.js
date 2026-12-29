const $=x=>document.getElementById(x),T=THREE,V=(...p)=>new T.Vector3(...p)
const s=new T.Scene(),camera=new T.PerspectiveCamera(37,1,.1,500),r=new T.WebGLRenderer({antialias:true})
r.setPixelRatio(Math.min(1.5,devicePixelRatio));r.shadowMap.enabled=true;r.shadowMap.type=T.PCFSoftShadowMap
$('stage').append(r.domElement)
s.background=new T.Color(0x192735)
s.add(new T.HemisphereLight(0xe5f6ff,0x8297ac,1.7))
const sun=new T.DirectionalLight(0xfff9ec,2.4);sun.position.set(30,90,65);sun.castShadow=true;Object.assign(sun.shadow.camera,{left:-75,right:75,top:75,bottom:-75,far:230});sun.shadow.normalBias=.05;sun.shadow.mapSize.set(1024,1024);s.add(sun)
const rim=new T.DirectionalLight(0x75eeff,1.9);rim.position.set(-44,15,-32);s.add(rim)
let angle=.34,above=false
function aim(){camera.position.set(above?0:111*Math.sin(angle),above?132:72,above?18.01:111*Math.cos(angle)+14);camera.lookAt(0,above?0:19,15);camera.zoom=Math.min(1,camera.aspect/1.17);camera.updateProjectionMatrix()}
new ResizeObserver(()=>{let w=$('stage').clientWidth,h=$('stage').clientHeight;if(w*h){r.setSize(w,h,false);camera.aspect=w/h;aim()}}).observe($('stage'))
r.domElement.onpointermove=e=>{if(e.buttons){angle-=e.movementX*.01;aim()}}
$('view').onclick=()=>{above=!above;aim();$('view').textContent=above?'Perspective':'Overhead'}
const ink=0x182736,white=0xd5e4e9,metal=0x758b98,cyan=0x1ecdb8
function group(x,y,z,parent=s){let g=new T.Group();g.position.set(x,y,z);parent.add(g);return g}
function mesh(geo,color,x,y,z,parent=s,tag=false){
 let m=new T.Mesh(geo,tag?new T.MeshBasicMaterial({color}):new T.MeshStandardMaterial({color,roughness:.38,metalness:color===metal?.66:.17}))
 m.position.set(x,y,z);m.castShadow=m.receiveShadow=!tag;parent.add(m);return m
}
const box=(w,h,d,...p)=>mesh(new T.BoxGeometry(w,h,d),...p),cyl=(a,h,...p)=>mesh(new T.CylinderGeometry(a,a,h,40),...p),orb=(rad,...p)=>mesh(new T.SphereGeometry(rad,32,20),...p)
const oval=(w,h,d,...p)=>{let o=orb(1,...p);o.scale.set(w,h,d);return o}
box(400,2,400,0x1b2d3b,0,-24,0);box(114,86,2,0x243949,0,19,-30)
for(let x of [-48,-37,37,48]){box(2,80,3,ink,x,17,-29);box(.32,40,.4,cyan,x,22,-27)}
box(89,4,54,ink,0,-2.15,20);box(88,.3,53,0x475c6b,0,-.15,20)
for(let i=-8;i<=8;i++)box(.033,.02,52,metal,i*5,0,20)
for(let i=0;i<10;i++)box(88,.02,.03,metal,0,0,i*5)
box(86,.25,.12,cyan,0,-1,47.05)
for(let x of [-38,38])box(5,22,39,ink,x,-13,20)
cyl(11,14,ink,0,7,-7);cyl(11.2,.6,cyan,0,12,-7)
oval(13,14,7,white,0,22,-6);box(13,11,1.5,ink,0,24,.5)
for(let i=0;i<4;i++)box(8-i,.55,1,i===0?cyan:metal,0,27-i*2,1.5)
cyl(4,6,metal,0,36,-6)
const head=group(0,44,-5)
oval(9,8,7.3,white,0,0,0,head);oval(8.2,5.8,4,0x081721,0,0,4.5,head)
for(let k of [-1,1]){
 oval(.95,1.68,.42,0x5cfff2,3*k,.2,8.2,head,true)
 cyl(3,1.7,metal,8.6*k,0,0,head).rotation.z=Math.PI/2
 cyl(2,2,cyan,8.7*k,0,0,head).rotation.z=Math.PI/2
}
const bin=group(0,0,32)
box(30,.8,11,ink,0,.45,0,bin)
for(let k of [-1,1]){box(30,1.2,.55,cyan,0,1,k*5.5,bin);box(5,1.6,3,metal,16*k,2,0,bin)}
for(let x of [-9,0,9])cyl(3.6,.1,0x29615f,x,.9,0,bin)
const names=['bottle','cube','ball'],colors=[0xff244a,0xffb000,0x416aff],props=names.map(()=>group(0,0,0))
cyl(2.7,6,0xb31e43,0,3,0,props[0]);cyl(1.4,1.5,metal,0,6.5,0,props[0]);cyl(2.7,.5,colors[0],0,7.45,0,props[0],true)
box(6,6,6,0xe2992a,0,3,0,props[1]);box(5.9,.1,5.9,colors[1],0,6.06,0,props[1],true)
orb(3.2,colors[2],0,3.2,0,props[2],true)
const guard=box(65,14,24,0xfa7867,0,7,15);guard.material.transparent=true;guard.material.opacity=.6;guard.visible=false
const arms=[-1,1].map(k=>{
 let links=[0,1].map(()=>{let g=group(0,0,0);cyl(2.3,24,metal,0,0,0,g);cyl(3.1,16,white,0,0,0,g);cyl(3.17,.85,ink,0,6,0,g);box(1,10,1,ink,0,0,2.8,g);return g})
 let joints=[0,1,2].map(()=>{let g=group(0,0,0);orb(3.65,ink,0,0,0,g);for(let [rad,h,c] of [[3,6.5,metal],[2.2,6.8,cyan],[1.55,7,ink]])cyl(rad,h,c,0,0,0,g).rotation.z=Math.PI/2;return g})
 let hand=group(0,0,0);box(9.7,2,4,ink,0,5,0,hand);cyl(1.5,3,metal,0,6.8,0,hand)
 let fingers=[-1,1].map(sign=>{let g=group(0,0,0,hand);box(1,5.9,3,white,0,1.6,0,g);box(.4,2,3.1,ink,-sign*.52,0,0,g);return g})
 return {k,links,joints,hand,fingers,home:V(k*30,11,7)}
})
function solve(a,target){
 const start=V(a.k*15,30,-4),end=target.clone().add(V(0,8,0)),u=end.clone().sub(start),d=u.length()
 if(d>47.99||d<1)return null
 u.normalize()
 const b=V(a.k,0,.02);b.addScaledVector(u,-b.dot(u)).normalize()
 return [start,start.clone().lerp(end,.5).addScaledVector(b,Math.sqrt(576-d*d*.25)),end]
}
function pose(a,target,closed=false){
 let chain=solve(a,target);if(!chain)return false
 a.joints.forEach((j,i)=>j.position.copy(chain[i]))
 a.links.forEach((g,i)=>{g.position.copy(chain[i]).lerp(chain[i+1],.5);g.quaternion.setFromUnitVectors(V(0,1,0),chain[i+1].clone().sub(chain[i]).normalize())})
 a.hand.position.copy(target);a.fingers.forEach((g,i)=>g.position.x=(i?1:-1)*(closed?3.9:4.5));return true
}
function neutral(){arms.forEach(a=>pose(a,a.home));head.rotation.set(.18,0,0)}
