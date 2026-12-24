import * as T from 'three'
import {OrbitControls} from './OrbitControls.js'
import {garden} from './garden.js'

export function viewport(canvas,model){
  const hip=model.base.modelId==='newhouse'
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(36,1,.08,250)
  const renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:false})
  renderer.setPixelRatio(Math.min(2,window.devicePixelRatio))
  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFSoftShadowMap
  renderer.setClearColor(0xe4e9e9)
  const controls=new OrbitControls(camera,canvas)
  controls.enablePan=false
  controls.minDistance=9;controls.maxDistance=hip?45:36
  controls.minPolarAngle=.12;controls.maxPolarAngle=Math.PI/2+.033
  controls.rotateSpeed=.63;controls.zoomSpeed=.8
  const group=new T.Group()
  scene.add(group)
  const sun=new T.DirectionalLight(0xfff5e6,2.46)
  sun.target.position.set(hip?7:3.5,2,hip?-8:-4)
  sun.position.copy(sun.target.position).add(new T.Vector3(hip?-11.2:10.6,11.2,16.2))
  sun.castShadow=true;sun.shadow.mapSize.set(2048,2048)
  Object.assign(sun.shadow.camera,{left:-12,right:12,bottom:-12,top:12,near:1,far:48})
  sun.shadow.bias=-.00015;sun.shadow.normalBias=.012
  const ambient=new T.HemisphereLight(0xe9f3ff,0xd7d4ca,1.29)
  scene.add(sun,sun.target,ambient)
  let evening=false
  const grounds=garden(scene,hip)
  let frame=0,shift=0
  function draw(){
    if(!frame) frame=requestAnimationFrame(()=>{
      frame=0;renderer.render(scene,camera)
    })
  }
  const loader=new T.TextureLoader()
  const env=loader.load('/pines.jpg',()=>{
    scene.environment=env
    scene.environmentIntensity=evening?.22:.57
    scene.environmentRotation.y=.05
    draw()
  })
  env.colorSpace=T.SRGBColorSpace;env.mapping=T.EquirectangularReflectionMapping
  // Keep the horizon at the level of the camera for orbit and lens shift.
  const background=new T.Mesh(new T.SphereGeometry(124,64,32),new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false,uniforms:{pano:{value:env},dusk:{value:false}},
    vertexShader:`varying vec3 d;
    void main(){ d=position;gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.0); }`,
    fragmentShader:`uniform bool dusk; uniform sampler2D pano; varying vec3 d;
    void main(){
      vec3 v=normalize(d*vec3(1.,1.9,1.));
      vec2 uv=vec2(fract(0.5+(atan(v.z,v.x)+${hip?"(-.635)":".565"})*0.15915494),0.5+asin(v.y)*0.31830989);
      gl_FragColor=texture2D(pano,uv);
      if(dusk){
        vec3 tone=gl_FragColor.rgb;
        vec3 sky=mix(vec3(.84,.24,.086),vec3(.052,.109,.28),smoothstep(.0,.68,v.y));
        gl_FragColor.rgb=mix(tone*vec3(.15,.16,.29),sky,smoothstep(.22,.74,dot(tone,vec3(.3,.6,.1))));
      }
      #include <colorspace_fragment>
    }`
  }))
  background.renderOrder=-1;scene.add(background)
  const textures={}
  function texture(spec,kind){
    const path=spec.maps[kind]
    if(!path)return null
    if(!textures[path]){
      const tex=loader.load('/maps/'+path,draw)
      tex.colorSpace=kind==='color'?T.SRGBColorSpace:T.NoColorSpace
      tex.wrapS=tex.wrapT=T.RepeatWrapping
      tex.repeat.set(1/spec.sizeM[0],1/spec.sizeM[1]);tex.anisotropy=8
      textures[path]=tex
    }
    return textures[path]
  }
  const fixed={wood:{material:'wood-oak',color:'#FFFFFF'},trim:{color:'#26272A'},steel:{color:'#C0BAB1'},
    linen:{color:'#E7DDC8'},paving:{color:'#ADAAA1'}}
  const gain={'wood-oak':[1.71,1.3,.72],'stone-split':[.44,.55,.88],'plaster-fine':[1.02,1.06,1.12]}
  const materials={}
  function getMaterial(zone,data){
    const [material,field,tint]=model.extra[zone]||[]
    const {material:key,color}=data.finishes[zone]||fixed[zone]||(zone.startsWith('accent-')&&data.options?.accents?.[zone.slice(7)])||
      (zone==='membrane'?{material:'metal-coated',color:data.finishes.roof.color}:{material,color:data.options?.[field]||tint})
    const prev=materials[zone]
    if(prev?.key===key&&prev?.tint===color)return prev
    prev?.dispose()
    const spec=model.catalog[key]
    const mat=new T.MeshStandardMaterial({color,roughness:spec?.roughness??(spec?.maps.roughness?1:.55),metalness:zone==='steel'?.78:0})
    if(zone==='membrane')mat.roughness=.65
    mat.tint=color;mat.key=key
    if(spec){
      mat.color.multiply(new T.Color(...(gain[key]||[1,1,1]))).multiplyScalar(spec.colorGain)
      mat.map=texture(spec,'color');mat.roughnessMap=texture(spec,'roughness')
      if(key!=='metal-seam') mat.normalMap=texture(spec,'normal')
      mat.normalScale.setScalar(key==='tile-flat'?.1:spec.normalStrength||1)
      if(key==='glass-clear'){
        mat.transparent=true;mat.opacity=.55;mat.depthWrite=false
        mat.onBeforeCompile=shader=>{
          shader.uniforms.pines={value:env}
          shader.uniforms.dusk=background.material.uniforms.dusk
          shader.fragmentShader='uniform bool dusk;uniform sampler2D pines;\n'+shader.fragmentShader.replace('#include <opaque_fragment>',`
            vec3 R=inverseTransformDirection(reflect(-normalize(vViewPosition),normal),viewMatrix);
            R=normalize(R+vec3(0.,.26,0.));
            vec2 tex=vec2(fract(.5+(atan(R.z,R.x)-.05)*.15915494),.5+asin(R.y)*.31830989);
            outgoingLight=diffuseColor.rgb*(texture2D(pines,tex).rgb*.82+.009);
            if(dusk)outgoingLight=outgoingLight*.14+diffuseColor.rgb*vec3(.98,.44,.112);
            #include <opaque_fragment>
          `)
        }
      }
    }
    materials[zone]=mat
    return mat
  }
  let activeBuffer=null
  function setModel(buffer,data){
    if(buffer===activeBuffer){
      for(const child of group.children)child.material=getMaterial(child.userData.zone,data)
      draw()
      return
    }
    const size=new DataView(buffer).getUint32(0,true)
    const parts=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,4,size)))
    for(const child of group.children)child.geometry.dispose()
    group.clear()
    let pos=4+size
    for(const [name,zone,n] of parts){
      const attr=new T.InterleavedBuffer(new Float32Array(buffer,pos,5*n),5)
      const g=new T.BufferGeometry()
      g.setAttribute('position',new T.InterleavedBufferAttribute(attr,3,0))
      g.setAttribute('uv',new T.InterleavedBufferAttribute(attr,2,3))
      g.computeVertexNormals()
      const mesh=new T.Mesh(g,getMaterial(zone,data))
      mesh.name=name;mesh.userData.zone=zone
      mesh.receiveShadow=true;mesh.castShadow=zone!=='glazing'
      group.add(mesh);pos+=n*20
    }
    activeBuffer=buffer
    grounds(data.dimensions);draw()
  }
  function project(){
    const w=canvas.clientWidth,h=canvas.clientHeight
    camera.aspect=shift?1.5:w/h
    const base=2*Math.atan(36/78/1.5)
    camera.fov=T.MathUtils.radToDeg(2*Math.atan(Math.tan(base/2)*Math.max(1,1.32/camera.aspect)))
    if(shift) camera.fov=T.MathUtils.radToDeg(2*Math.atan(18/model.front.lens/camera.aspect))
    camera.updateProjectionMatrix()
    camera.projectionMatrix.elements[9]=2*shift*camera.aspect
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert()
    draw()
  }
  function resize(){
    if(!canvas.clientWidth||!canvas.clientHeight)return
    renderer.setSize(canvas.clientWidth,canvas.clientHeight,false)
    project()
  }
  function preset(name,{width:w,depth:d}=model.base.dimensions){
    shift=0
    const views=hip?{
      home:[[-13.65,4.52,19.5],[w/2,2.77,-d*.43]],
      front:[[w/2,3.54,23],[w/2,3.15,-3]],
      side:[[w+25,4.88,-d/2],[w/2,2.96,-d/2]],
      left:[[-24,4.77,-d/2],[w/2,2.98,-d/2]],
      roof:[[-9,28,12],[w/2,2.86,-d/2]],
      garden:[[-13.8,4.65,-d-18.24],[w/2,2.8,-d*.58]],
      patio:[[-9,1.67,-d+2.6],[2.6,1.62,-d+2.45]],
      match:[model.front.eye,model.front.target]
    }:{
      home:[[15.4,4.35,14.4],[3.65,3.15,-3.65]],
      front:[[3.45,3.5,15.95],[3.45,3.5,0]],
      side:[[22,4.7,-4.8],[3.45,3.25,-4.8]],
      roof:[[14,17,6],[3.5,3.6,-4]],
      garden:[[w+7.7,3.98,-d-16.25],[w*.49,3.14,-d+1.42]],
      patio:[[w/2+1.65,1.8,-d-8.8],[w/2,1.8,-d+.45]],
      match:[model.front.eye,model.front.target]
    }
    if(name==='match')shift=model.front.shift
    const [eye,at]=views[name]
    controls.target.fromArray(at);camera.position.fromArray(eye)
    controls.update();project()
  }
  function zoom(k){
    camera.position.sub(controls.target).multiplyScalar(k).add(controls.target)
    controls.update()
  }
  controls.addEventListener('change',draw)
  new ResizeObserver(resize).observe(canvas)
  preset('home');resize()
  function pose(){
    return {eye:camera.position.toArray(),target:controls.target.toArray(),shift,
      lens:18/Math.tan(T.MathUtils.degToRad(camera.fov/2))/camera.aspect,aspect:camera.aspect}
  }
  const ray=new T.Raycaster()
  function pick(e){
    const rect=canvas.getBoundingClientRect()
    ray.setFromCamera(new T.Vector2((e.clientX-rect.x)*2/rect.width-1,1-(e.clientY-rect.y)*2/rect.height),camera)
    return ray.intersectObjects(group.children,false)[0]
  }
  function projectPoint(p){
    const v=p.clone().project(camera)
    return [(v.x+1)*canvas.clientWidth/2,(1-v.y)*canvas.clientHeight/2]
  }
  function lighting(value){
    evening=value==='evening'
    background.material.uniforms.dusk.value=evening
    ambient.intensity=evening?.7:1.29
    ambient.color.setHex(evening?0x9eb7ff:0xe9f3ff)
    sun.color.setHex(evening?0xa9beff:0xfff5e6)
    sun.intensity=evening?.82:2.46
    scene.environmentIntensity=evening?.22:.57
    draw()
  }
  return {preset,resize,zoom,setModel,pick,pose,controls,projectPoint,draw,lighting}
}
