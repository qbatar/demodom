import * as T from 'three'

// A seeded planting strip. Leaf cards, ornamental grasses and seed heads share one draw call.
export function garden(scene,hip=false){
  const ground=hip?-.32:-.49
  let seed=127
  const rnd=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
  const grass=document.createElement('canvas')
  grass.width=grass.height=1024
  const ctx=grass.getContext('2d')
  ctx.fillStyle='#50612f';ctx.fillRect(0,0,1024,1024)
  for(let i=0;i<165000;i++){
    ctx.fillStyle=rnd()>.45?'#3f501f69':'#93a54f52'
    ctx.fillRect(rnd()*1024,rnd()*1024,1+rnd()*3,2+rnd()*6)
  }
  const map=new T.CanvasTexture(grass)
  map.wrapS=map.wrapT=T.RepeatWrapping
  map.repeat.set(28,28); map.anisotropy=8; map.colorSpace=T.SRGBColorSpace
  const lawn=new T.Mesh(new T.PlaneGeometry(200,200),new T.MeshStandardMaterial({map,roughness:1,transparent:true}))
  lawn.rotation.x=-Math.PI/2;lawn.position.set(3,ground-.007,-4)
  lawn.material.onBeforeCompile=s=>{
    s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',`
       diffuseColor.a*=1.-smoothstep(25.,57.,length(vViewPosition));
       #include <opaque_fragment>
    `)
  }
  lawn.renderOrder=-2
  lawn.receiveShadow=true;scene.add(lawn)
  const paving=new T.MeshStandardMaterial({color:0xc2bdb2})
  const path=new T.Group();scene.add(path)
  function box(x,z,w,d,h,material,parent=path){
    const mesh=new T.Mesh(new T.BoxGeometry(w,h,d),material)
    mesh.position.set(x,ground-.005+h/2,z)
    mesh.receiveShadow=true;mesh.castShadow=true;parent.add(mesh)
  }
  if(hip){
    box(0,9.5,6.9,9,.013,paving)
    for(let i=0;i<12;i++)box(-4.9,1.22+i*1.1,2.4,1.08,.021,paving)
    const walk=new T.Group();scene.add(walk)
    for(let i=0;i<19;i++)box(-3.1,3.22-1.29*i,1.6,1.28,.018,paving,walk)
    box(1.56,3.22,7.8,1.3,.014,paving,walk)
  }else{
    box(0,5.55,2.52,9.42,.012,new T.MeshStandardMaterial({color:0x534f46}))
    for(let i=0;i<10;i++)for(let j of [-1,1])box(j*.63,1.32+.94*i,1.247,.925,.023,paving)
  }
  const v=[],colors=[],col=new T.Color()
  function blade(x,y,z,dx,h,dz,r,c,shade){
    const ax=r*dz/(Math.hypot(dx,dz)||1),az=-r*dx/(Math.hypot(dx,dz)||1)
    v.push(x-ax,y,z-az,x+ax,y,z+az,x+dx,y+h,z+dz)
    col.setHex(c).multiplyScalar(shade)
    for(const k of [.33,.52,1.25]) colors.push(col.r*k,col.g*k,col.b*k)
  }
  function plant(x,z,size,flower){
    const base=ground
    for(let i=0;i<125;i++){
      const angle=rnd()*Math.PI*2,l=size*(.35+.7*rnd()),f=rnd(),h=l*(1.15-f*.78)
      const dx=l*Math.cos(angle)*f,dz=l*Math.sin(angle)*f
      const a=x+dx*.22,b=z+dz*.22
      blade(a,base,b,dx,h,dz,.008+rnd()*.013,flower?0x688047:0x9aa24a,.45+rnd())
      if(flower&&i%4===0)blade(a+dx*.79,base+h*.77,b+dz*.79,dx*.32,.14,dz*.32,.019,0xc0a1df,.72+rnd())
      if(!flower&&i%11===0)blade(a+dx*.9,base+h*.88,b+dz*.9,dx*.36,.18,dz*.36,.012,0xe6cc89,.65+rnd())
    }
  }
  function bush(x,z,size){
    for(let i=0;i<720;i++){
      const a=rnd()*6.28, r=rnd()**.34, b=rnd()*1.55, w=r*size*Math.cos(b)
      const h=size*r*Math.sin(b)
      blade(x+w*Math.cos(a),ground+h,z+w*Math.sin(a),.105*Math.cos(a),.11,.105*Math.sin(a),.068,0x537031,(.18+h/size)*(.4+rnd()))
    }
  }
  if(hip){
    for(let i=0;i<60;i++)plant(rnd()*5.28-1.66,1+rnd()*1.04,.27+rnd()*.55,i%3===0)
    for(let i=0;i<108;i++)plant(-1-rnd()*.82,.54-rnd()*17.3,.31+rnd()*.56,i%4===0)
    for(let i=0;i<92;i++)plant(16.1+rnd()*.8,.54-rnd()*17.3,.31+rnd()*.47,i%4===0)
    for(let i=0;i<13;i++)bush(-1.27,-1.34*i,.32+rnd()*.43)
    for(let i=0;i<6;i++)bush(-1+i*.82,1.48,.29+rnd()*.38)
    for(let i=0;i<55;i++)bush(-13+i*.81,-32-rnd(),1.15+rnd()*.73)
  }else{
    for(const [x,z] of [[-.25,.35],[.54,.56],[3.75,.48],[7.98,.22],[7.7,-6],[8.2,-6.8]])bush(x,z,.4+rnd()*.33)
    for(let i=0;i<43;i++)plant(rnd()*4.25-.18,.28+rnd()*.88,.24+rnd()*.41,i%3===0)
    for(let i=0;i<69;i++)plant(7.43+rnd()*1.23,.54-rnd()*10.7,.26+rnd()*.53,i%4===0)
    for(let i=0;i<48;i++)bush(-10+i*.63,-26.5-rnd(),1.15+rnd()*.73)
    for(let i=0;i<65;i++)plant(-1.3-rnd()*.64,-rnd()*12.5,.27+rnd()*.43,i%3===0)
  }
  const fixedEnd=v.length,colourEnd=colors.length
  for(let i=0;i<64;i++){
    const x=rnd()*7.8-.45
    if(Math.abs(x-3.68)>1)plant(x,-(hip?1.86:3.45)-rnd()*.58,.23+rnd()*.35,i%3===0)
  }
  const strip=new T.BufferGeometry()
  strip.setAttribute('position',new T.Float32BufferAttribute(v.splice(fixedEnd),3))
  strip.setAttribute('color',new T.Float32BufferAttribute(colors.splice(colourEnd),3))
  strip.computeVertexNormals()
  const edge=new T.Mesh(strip,new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide}))
  edge.castShadow=edge.receiveShadow=true;scene.add(edge)
  if(!hip){
    for(let i=0;i<32;i++)bush(-6-rnd(),-16+i*.76,.82+rnd()*.65)
    for(let i=0;i<14000;i++){
      const x=-2+rnd()*18,z=-10+rnd()*18
      if((x<7.2&&z<.2)||(x>4.18&&x<7.55&&z>0)) continue
      blade(x,ground-.007,z,.04*rnd()-.02,rnd()*.1,.04*rnd()-.02,.012,0x9ca74e,.55+rnd())
    }
  }
  const g=new T.BufferGeometry()
  g.setAttribute('position',new T.Float32BufferAttribute(v,3))
  g.setAttribute('color',new T.Float32BufferAttribute(colors,3))
  g.computeVertexNormals()
  const leaves=new T.Mesh(g,new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide}))
  leaves.castShadow=leaves.receiveShadow=true;scene.add(leaves)
  const ao=document.createElement('canvas');ao.width=ao.height=256
  const c=ao.getContext('2d');c.filter='blur(12px)';c.fillRect(23,23,210,210)
  const shade=new T.Mesh(new T.PlaneGeometry(1,1),new T.MeshBasicMaterial({map:new T.CanvasTexture(ao),transparent:true,opacity:.62,depthWrite:false}))
  shade.rotation.x=-Math.PI/2;scene.add(shade)
  // Local origin is the rear-right corner. Like the Cycles props the grouping follows the wall.
  const terrace=new T.Group();scene.add(terrace)
  const clay=new T.MeshStandardMaterial({color:0xb37749}),linen=new T.MeshStandardMaterial({color:0xeee1c4})
  const pots=new T.MeshStandardMaterial({color:0xc2b39e}),herbs=new T.MeshStandardMaterial({color:0x617343})
  function shell(x,z,y,top,base,h,m,arc=2*Math.PI,turn=0){
    const mesh=new T.Mesh(new T.CylinderGeometry(top,base,h,28,1,false,0,arc),m)
    mesh.position.set(x,y,z);mesh.rotation.y=turn
    mesh.castShadow=mesh.receiveShadow=true;terrace.add(mesh)
  }
  for(const [x,z,r] of [[-3.49,-1.18,Math.PI*.83],[-1.42,-1.13,.14]]){
    shell(x,z,.12,.39,.295,.33,clay)
    shell(x,z,.333,.385,.39,.106,linen)
    shell(x,z,.465,.414,.40,.37,clay,Math.PI*.94,r)
  }
  shell(-2.46,-1.54,.145,.295,.37,.389,clay)
  shell(-2.46,-1.54,.365,.417,.417,.042,clay)
  for(const [x,z,y,r] of [[-4.34,-.46,-.047,.22],[-4.33,-.92,-.047,.13],[-2.47,-1.53,.39,.066]]){
    shell(x,z,y+r*.82,r,.75*r,1.64*r,pots)
    shell(x,z,y+r*2.35,.8*r,.7*r,1.45*r,herbs)
  }
  return ({width,depth})=>{
    terrace.position.set(hip?5.52:width,0,hip?-13.02:-depth)
    edge.position.z=-depth
    edge.scale.x=width/6.9
    path.position.x=width-(hip?3.45:1)
    shade.scale.set(width+2.6,depth+3,1);shade.position.set(width/2,ground-.005,-depth/2)
  }
}
