const cam=new T.OrthographicCamera(-36,36,21.6,-21.6,.1,150),rt=new T.WebGLRenderTarget(360,216),ctx=$('eye').getContext('2d'),pixels=new Uint8Array(360*216*4)
cam.position.set(0,90,20);cam.up.set(0,0,-1);cam.lookAt(0,0,20)
rt.texture.colorSpace=T.SRGBColorSpace
let raw,found,trace=[],queue=[],order=[],locked=false,active=false,index=0,testing=false,revision=0
function scan(){
 r.setRenderTarget(rt);r.render(s,cam);r.readRenderTargetPixels(rt,0,0,360,216,pixels);r.setRenderTarget(null)
 let img=ctx.createImageData(360,216)
 for(let j=0;j<216;j++)img.data.set(pixels.subarray(j*1440,j*1440+1440),(215-j)*1440)
 ctx.putImageData(img,0,0)
 raw=img
 found=colors.map((c,id)=>{
 let n=0,x=0,z=0
 for(let j=44;j<120;j++)for(let i=50;i<310;i++){
 let p=4*(360*j+i)
 if(Math.abs(img.data[p]-(c>>16))+Math.abs(img.data[p+1]-(c>>8&255))+Math.abs(img.data[p+2]-(c&255))<42){n++;x+=i+.5;z+=j+.5}
 }
 if(n<420||n>990)return null
 x/=n;z/=n;ctx.strokeStyle='white';ctx.strokeRect(x-19,z-19,38,38);ctx.fillStyle='white';ctx.fillText(names[id],x-18,z-22)
 return V(x/5-36,0,z/5-1.6)
 })
 $('seen').textContent=names.filter((_,i)=>found[i]).join(' · ')||'No markers'
}
function log(msg){
 trace.push({time:new Date().toISOString(),msg,order:order.map(i=>names[i])})
 $('events').textContent=trace.slice(-6).reverse().map(t=>t.time.slice(11,19)+'  '+t.msg).join('\n')
 $('note').textContent=msg
}
function controls(){
 for(let id of 'run shuffle scan repeat ask test'.split(' '))$(id).disabled=locked||active||testing
 $('shift').disabled=!active||queue[0]?.name!=='Approach'
 $('reset').disabled=testing
 $('phase').textContent=locked?'STOPPED':testing?'TESTING':queue[0]?.name||(active?'Approval required':'Ready')
}
function reset(){
 revision++;locked=active=guard.visible=false;queue=[];order=[];index=0;neutral();bin.position.y=0
 let slots=[-17,0,17];props.forEach(p=>p.position.set(slots.splice(Math.floor(Math.random()*slots.length),1)[0],.1,13+Math.random()*4))
 $('approve').hidden=true;$('plan').textContent='Choose a task';scan();controls()
}
function halt(msg){
 locked=true;active=false;queue=[];$('approve').hidden=true;log('BLOCK · '+msg+' · Reset to resume');controls()
}
function parse(){
 let v=$('job').value.trim().toLowerCase()
 if(['pack all','అన్నీ పెట్టు'].includes(v))return [0,1,2]
 if(v==='బంతి పెట్టు')return [2]
 if(!/^pack (the )?(bottle|cube|ball)( then (the )?(bottle|cube|ball))*$/.test(v))return []
 let a=v.match(/bottle|cube|ball/g).map(x=>names.indexOf(x));return new Set(a).size===a.length?a:[]
}
function start(ids){
 if(locked||active||testing)return
 if(!ids.length)return log('BLOCK · Choose a preset or use “Pack bottle then ball”.')
 if(props.some(p=>p.position.z>25))reset()
 revision++;order=ids;active=true;index=0;$('plan').textContent=ids.map(i=>names[i]).join(' → ');pick()
}
function motion(name,team,ends,duration,closed,carry){
 queue.push({name,team,ends,duration,closed,carry,t:0})
}
function pick(){
 neutral();scan()
 let id=order[index],p=found[id]
 if(!p)return halt('Missing '+names[id])
 let k=p.x<-8?-1:p.x>8?1:0,a=arms[k<0?0:1]
 let go=(name,v,d,c=false,l=false)=>motion(name,[a],[v],d,c,l?id:undefined)
 head.rotation.y=Math.atan2(p.x,p.z+5)
 log('ALLOW · '+names[id]+' at '+p.x.toFixed(1)+', '+p.z.toFixed(1)+' cm')
 go('Approach',V(p.x,14,p.z),1.6);go('Reach',V(p.x,3.6,p.z),.65)
 go('Grip',V(p.x,3.6,p.z),.28,true,true);go('Lift',V(p.x,14,p.z),.7,true,true)
 go('Carry',V(k*9,14,32),1,true,true);go('Place',V(k*9,4.5,32),.68,true,true)
 go('Release',V(k*9,14,32),.65);go('Return',a.home,1);controls()
}
function lift(){
 if(locked||!active||queue.length||$('approve').hidden)return
 $('approve').hidden=true;log('APPROVED · Both handles')
 for(let [name,h,c,l] of [['Align',14],['Reach',2],['Raise tray',11,true,true],['Lower tray',2,true,true],['Release',14]])
 motion(name,arms,arms.map(a=>V(a.k*16,h,32)),1,c,l?'tray':undefined)
 motion('Finish',arms,arms.map(a=>a.home),1);controls()
}
function step(dt){
 let q=queue[0];if(!q||locked)return
 q.from??=q.team.map(a=>a.hand.position.clone())
 q.t=Math.min(1,q.t+dt/q.duration)
 let points=q.ends.map((v,i)=>q.from[i].clone().lerp(v,q.t*q.t*(3-2*q.t)))
 if(points.some((v,i)=>!solve(q.team[i],v)))return halt('Reach limit')
 points.forEach((v,i)=>pose(q.team[i],v,q.closed))
 if(q.carry==='tray'){bin.position.y=points[0].y-2;props.forEach(p=>p.position.y=bin.position.y+1)}
 else if(q.carry!==undefined)props[q.carry].position.copy(points[0]).sub(V(0,3.5,0))
 if(q.t<1)return
 queue.shift()
 if(!queue.length){
 if(q.name==='Finish')finish()
 else if(++index<order.length)pick()
 else if(order.length===3){neutral();scan();$('approve').hidden=false;log('Review tray before lifting with both arms.')}
 else finish()
 }
 controls()
}
let memory=[]
function remember(a){
 memory=a;$('memory').textContent=a.map(i=>names[i]).join(' → ')||'No saved order'
 try{localStorage.setItem('nova12',JSON.stringify(a))}catch{}
}
function finish(){active=false;neutral();scan();remember(order.slice());log('Complete · Order saved')}
try{let a=JSON.parse(localStorage.nova12);if(Array.isArray(a)&&new Set(a).size===a.length&&a.every(i=>[0,1,2].includes(i)))remember(a)}catch{}
$('repeat').onclick=()=>{if(!memory.length)return log('Complete a task first.');reset();start(memory.slice())}
$('forget').onclick=()=>remember([])
$('run').onclick=()=>start(parse())
$('shuffle').onclick=$('reset').onclick=()=>{reset();log('New scene')}
$('scan').onclick=scan
$('shift').onclick=()=>{let p=props[order[index]];p.position.z=p.position.z<15?18:12;queue=[];log('Target moved · Replanning');pick()}
$('yes').onclick=lift;$('no').onclick=()=>{$('approve').hidden=true;finish();controls()}
$('stop').onclick=()=>halt('Emergency stop')
$('intrude').onclick=()=>{guard.visible=true;halt('Operator in work area')}
for(let txt of ['Pack all','Pack ball then bottle','అన్నీ పెట్టు','బంతి పెట్టు']){
 let b=document.createElement('button');b.textContent=txt;b.onclick=()=>$('job').value=txt;$('presets').append(b)
}
$('save').onclick=()=>{let a=document.createElement('a');a.download='nova-trace.json';a.href=URL.createObjectURL(new Blob([JSON.stringify(trace,null,2)]));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),500)}
$('oldlab').onclick=()=>{let f=$('classic');if(!$('lab').hidden&&!f.srcdoc)f.srcdoc=ORIGINAL;f.hidden=!f.hidden;$('lab').hidden=!f.hidden;$('oldlab').textContent=f.hidden?'Open earlier labs':'Return to vision lab'}
async function benchmark(){
 testing=true;let pass=0,total=0
 for(let j=0;j<100&&!locked;j++){
 reset();found.forEach((v,i)=>{total++;if(v&&Math.hypot(v.x-props[i].position.x,v.z-props[i].position.z)<.5)pass++})
 $('stats').textContent=pass+' / '+total+' marker centres within 5 mm'
 if(j%4===0)await new Promise(requestAnimationFrame)
 }
 testing=false;controls();log($('stats').textContent);return pass
}
$('test').onclick=benchmark
$('ask').onclick=async()=>{
 if(location.origin!=='http://127.0.0.1:8812')return $('model').textContent='Launch server.py to use Qwen.'
 let ids=parse(),rev=revision;if(!ids.length)return log('Choose a valid task.')
 scan();let canvas=document.createElement('canvas');canvas.width=360;canvas.height=216;canvas.getContext('2d').putImageData(raw,0,0)
 $('model').textContent='Checking snapshot…'
 try{
 let res=await fetch('/ground',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ids,image:canvas.toDataURL().split(',')[1]})})
 if(!res.ok)throw Error()
 let data=await res.json()
 $('model').textContent=rev!==revision?'Scene changed. Check again.':'Qwen visible targets for '+ids.map(i=>names[i]).join(', ')+ ' · '+(data.visible.join(', ')||'none')
 }catch{$('model').textContent='Local model unavailable or invalid reply.'}
}
reset()
let last=performance.now()
function animate(t){if(!$('lab').hidden){step(Math.min(.08,(t-last)/1000));r.render(s,camera)}last=t;requestAnimationFrame(animate)}
requestAnimationFrame(animate)
