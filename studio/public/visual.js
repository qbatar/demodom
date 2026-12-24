const wrap=(i,n)=>((i%n)+n)%n
const url=(job,i)=>'/api/frame/'+job.id+'/'+String(i).padStart(3,'0')+'.png'
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms))
async function api(path,body){
  const res=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
  const result=await res.json()
  if(!res.ok)throw Error(result.error)
  return result
}

export function visualization({$,view,model,stage,preset,toast,restore,current,same,icon}){
  const panel=$('#visual'),compare=$('#comparison'),output=$('#output')
  const vis={active:false}
  let mode='still',saved=null,serial=0,job=null,locked=false,player,index=0,start=null
  panel.innerHTML=`
    <div class="sidehead"><h1>Wizualizacja</h1><span class="code">Cycles</span></div>
    <div class="subtabs" id="modes">
      <button data-kind="still" class="selected">Kadr</button>
      <button data-kind="spin">Obrót 360°</button>
      <button data-kind="compare">Porównanie</button>
    </div>
    <div id="production">
      <div id="still">
        <h2>Widok z kamery</h2>
        <p class="note">Ustaw kamerę i kliknij „Renderuj kadr”. Najpierw zobaczysz podgląd, potem gotowy obraz.</p>

      </div>
      <div id="spin" hidden>
        <h2>Obrót wokół domu</h2>
        <p class="note">Seria ujęć na stałej wysokości dla Twojej konfiguracji. Przeciągaj obraz lub włącz odtwarzanie.</p>
      </div>
      <div id="time" class="subtabs" aria-label="Pora dnia">
        <button data-time="day" aria-pressed="true" class="selected">Dzień</button>
        <button data-time="evening" aria-pressed="false">Wieczór</button>
      </div>
      <label class="row" for="quality">Jakość</label>
      <select class="select" id="quality"></select>
      <button class="green wide" id="render"></button>
      <div id="monitor" hidden>
        <progress value="0" max="1"></progress>
        <div class="row" aria-live="polite"><span id="status"></span><button id="stop">Zatrzymaj</button></div>
      </div>
      <div id="scrub" hidden>
        <div class="row"><button id="play" title="Odtwórz">${icon('play')}</button>
        <input type="range" min="0" max="35" value="0" aria-label="Klatka obrotu"><output></output></div>
      </div>
      <div id="zoomTools" hidden>
        <button id="smaller" title="Pomniejsz obraz">${icon('minus')}</button>
        <button id="fit" title="Dopasuj obraz">100%</button>
        <button id="larger" title="Powiększ obraz">${icon('plus')}</button>
      </div>
      <a id="download" class="outline wide" hidden download>${icon('download')} Pobierz obraz PNG</a>
      <button id="hide" class="wide" hidden>Pokaż model 3D</button>
      <p class="note" id="cost"></p>
      <div id="numbers"></div>
      <a class="outline wide" id="gallery" href="/${model.base.modelId}" target="_blank" rel="noopener">Galeria · dzień i wieczór ${icon('next')}</a>
    </div>
    <div id="references" hidden>
      <h2>Podgląd 3D i Cycles</h2>
      <p class="note">Przesuń linię na obrazie. Po lewej jest render, po prawej model 3D z tej samej kamery. Wybierz jeden z dwóch wzorcowych projektów. Twoje ustawienia pozostaną zachowane.</p>
      <button class="wide outline" id="base">Tynk i dachówka</button>
      <button class="wide outline" id="edited">Cegła i blacha</button>
    </div>`
  const quality=$('#quality'),status=$('#status'),scrub=$('#scrub input')
  let timeOfDay='day',scale=1,tx=0,ty=0
  // Translation is a fraction of the viewport, so a resize preserves the focal point.
  function zoom(factor,x=.5,y=.5){
    const value=Math.min(8,Math.max(1,scale*factor))
    const offset=(u,p)=>Math.max(1-value,Math.min(0,p-(p-u)*value/scale))
    tx=offset(tx,x);ty=offset(ty,y);scale=value
    const img=output.querySelector('img')
    if(img)img.style.transform='translate('+100*tx+'%,'+100*ty+'%) scale('+value+')'
    $('#fit').textContent=Math.round(value*100)+'%'
    $('#smaller').disabled=value===1
    $('#larger').disabled=value===8
  }
  stage.addEventListener('wheel',e=>{
    if(!locked)return
    e.preventDefault()
    if(output.hidden)return
    const rect=output.getBoundingClientRect()
    const delta=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?rect.height:1)
    zoom(Math.exp(-Math.max(-450,Math.min(450,delta))*.0018),
         (e.clientX-rect.x)/rect.width,(e.clientY-rect.y)/rect.height)
  },{passive:false,capture:true})
  $('#smaller').onclick=()=>zoom(.8)
  $('#larger').onclick=()=>zoom(1.25)
  $('#fit').onclick=()=>zoom(0)
  function lock(value){
    locked=value
    vis.locked=value;document.body.classList.toggle('locked',value)
    $('#steps').inert=value;$('#quote').disabled=value
    $('#project').disabled=value
    controls(!value)
    for(const a of document.querySelectorAll('[data-kind],[data-time],#quality,#render,#view,#home,#plus,#minus'))a.disabled=value
    $('#visualize').innerHTML=value?icon('close')+'Anuluj':icon('back')+'Wróć do edycji'
    $('#render').hidden=value
    $('#gallery').hidden=value
    $('#zoomTools').hidden=true
    $('#cost').textContent=value?'Kamera jest zablokowana. Powiększ obraz kółkiem myszy. Kliknij „Anuluj”, aby wrócić do ustawiania kamery.':'Rozmiar dotyczy dłuższego boku. Po rozpoczęciu renderu kamera pozostanie zablokowana do kliknięcia „Anuluj”.'
    zoom(0)
  }
  function controls(show){
    stage.classList.toggle('comparing',!show)
    view.controls.enabled=show
  }
  function toggle(active){
    vis.active=active
    document.body.classList.toggle('rendering',active)
    $('#edit').hidden=active;panel.hidden=!active
    for(const id of ['history','open','save'])$('#'+id).hidden=active
    $('#visualize').innerHTML=active?icon('back')+'Wróć do edycji':icon('camera')+'Wizualizacja<span class="grow"></span>'+icon('next')
    select('still')
    if(innerWidth<=820)window.scrollTo(0,0)
  }
  function pause(){
    clearInterval(player);player=null
    $('#play').innerHTML=icon('play');$('#play').title='Odtwórz'
  }
  function clearImage(){
    pause();start=null
    output.hidden=true;output.replaceChildren()
    $('#scrub').hidden=$('#download').hidden=$('#hide').hidden=true
    controls(true)
  }
  function stop(){
    ++serial
    if(job&&['rendering','waiting'].includes(job.state))api('stop/'+job.id,{}).catch(e=>toast(e.message))
    job=null;$('#monitor').hidden=true
    $('#render').disabled=quality.disabled=false
  }
  function select(kind){
    if(locked||kind===mode&&mode==='compare')return
    stop();clearImage()
    compare.hidden=true
    if(saved){restore();saved=null;preset('home')}
    mode=kind
    view.lighting(vis.active&&kind!=='compare'?timeOfDay:'day')
    document.querySelectorAll('[data-kind]').forEach(a=>a.classList.toggle('selected',a.dataset.kind===kind))
    $('#references').hidden=kind!=='compare'
    $('#production').hidden=kind==='compare'
    $('#spin').hidden=kind!=='spin';$('#still').hidden=kind!=='still'
    const spin=kind==='spin'
    quality.innerHTML=spin?
      '<option value="preview">36 ujęć · 1200 × 800</option><option value="fine">72 ujęcia · 1800 × 1200</option>':
      '<option value="preview">Standard · 1800 px</option><option value="fine">Wysoka · 2880 px</option><option value="ultra">Prezentacja · 3840 px</option>'
    $('#cost').textContent=spin?'Gotowa seria otworzy się od razu. Nowy obrót może potrwać kilka lub kilkadziesiąt minut. Przerwaną serię można wznowić.':
      'Rozmiar dotyczy dłuższego boku. Po rozpoczęciu renderu kamera pozostanie zablokowana do kliknięcia „Anuluj”.'
    label()
    if(kind==='compare')reference('base')
  }
  function label(){
    $('#render').innerHTML=icon(mode==='spin'?'orbit':'camera')+(mode==='spin'?
      (timeOfDay==='day'&&quality.value==='preview'&&same(current(),model.base)?'Otwórz obrót 360°':'Przygotuj obrót 360°'):'Renderuj kadr')
  }
  async function reference(key){
    saved??=current()
    const token=++serial
    try{
      const response=await fetch('/api/mesh',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(model[key])})
      if(!response.ok)throw Error('Nie można załadować wariantu porównawczego.')
      const buffer=await response.arrayBuffer()
      if(serial!==token)return
      view.setModel(buffer,model[key])
    }catch(e){if(serial===token)toast(e.message);return}
    preset('match');controls(false)
    $('#comparison img').src='/reference/'+(model.base.modelId==='newhouse'?(key==='base'?'newhouse':'newhouse-edited'):key)+'.png'
    compare.hidden=false
    for(const id of ['base','edited'])$('#'+id).classList.toggle('chosen',key===id)
  }
  function showFrame(i){
    if(!job?.count)return
    index=wrap(i,job.count)
    const src=url(job,index)
    let img=output.querySelector('img')
    if(!img){
      img=new Image()
      img.alt=model.name+(mode==='spin'?' · obrót 360°':' · render Cycles')
      img.draggable=false;output.append(img)
    }
    img.src=src
    const spin=mode==='spin'
    output.classList.toggle('turn',spin)
    output.hidden=false;$('#scrub').hidden=!spin
    if(spin){
      controls(false)
      scrub.value=index
      $('#scrub output').textContent=Math.round(index*360/job.total)+'°'
      for(const delta of [-2,-1,1,2])new Image().src=url(job,(index+delta+job.count*2)%job.count)
    }
    if(!spin){
      $('#zoomTools').hidden=false
      zoom(1)
    }
    $('#download').href=src
    $('#download').download=model.name+'-'+(spin?index:'kadr')+'.png'
    $('#download').hidden=false;$('#hide').hidden=!spin||job.state!=='done'
  }
  function renderPose(){
    const pose=view.pose(),base=model.front
    // OrbitControls can introduce tiny rounding differences even on a preset.
    if(quality.value==='ultra'&&['eye','target','lens','aspect','shift'].every(k=>
      [pose[k]].flat().every((n,i)=>Math.abs(n-[base[k]].flat()[i])<1e-8)))return base
    return pose
  }
  async function begin(){
    stop();clearImage()
    const token=serial,kind=mode
    if(kind==='still')lock(true)
    $('#monitor').hidden=false;$('#stop').hidden=locked
    $('#render').disabled=quality.disabled=true
    $('progress').value=0;status.textContent='Przygotowuję scenę…'
    try{
      let j=await api('render',{config:current(),kind,timeOfDay,quality:quality.value,pose:renderPose()})
      if(token!==serial){
        if(j.state!=='done'&&job?.id!==j.id)await api('stop/'+j.id,{})
        return
      }
      while(token===serial){
        const prev=job?.count||0
        job=j
        if(j.state==='error')throw Error('Błąd Blendera. Sprawdź plik blender.log dla tej wizualizacji.')
        if(j.state==='stopped')throw Error('Renderowanie zatrzymane.')
        const done=j.state==='done',spin=kind==='spin'
        $('progress').value=j.count/j.total
        status.textContent=j.state==='waiting'?'Oczekiwanie na kartę graficzną…':spin?
          (done?'Gotowe':'Renderowanie')+' · '+j.count+' / '+j.total:
          done?'Gotowy kadr':j.count?'Dopracowuję szczegóły…':'Renderuję podgląd…'
        if(spin)scrub.max=Math.max(0,j.count-1)
        if(j.count>prev&&(!spin||prev===0))showFrame(spin?0:j.count-1)
        if(done){
          $('#stop').hidden=true;$('#hide').hidden=locked
          $('#render').disabled=quality.disabled=locked
          break
        }
        await wait(850)
        if(token!==serial)return
        j=await api('job/'+j.id)
      }
    }catch(e){
      if(token===serial){
        if(locked){
          status.textContent='Błąd renderowania. Kliknij „Anuluj”, aby wrócić.'
        }else{stop();clearImage()}
        toast(e.message)
      }
    }
  }
  $('#time').onclick=e=>{
    const button=e.target.closest('[data-time]')
    if(!button||locked||quality.disabled)return
    timeOfDay=button.dataset.time
    view.lighting(timeOfDay)
    for(const el of document.querySelectorAll('[data-time]')){
      el.classList.toggle('selected',el===button)
      el.setAttribute('aria-pressed',el===button)
    }
    stop();clearImage();label()
  }
  $('#stop').onclick=$('#hide').onclick=()=>{stop();clearImage()}
  $('#render').onclick=begin
  quality.onchange=()=>{stop();clearImage();label()}
  $('#play').onclick=()=>{
    if(player){pause();return}
    $('#play').innerHTML=icon('pause');$('#play').title='Pauza'
    player=setInterval(()=>showFrame(index+1),Math.max(100,6500/job.total))
  }
  scrub.oninput=()=>{pause();showFrame(+scrub.value)}
  output.onpointerdown=e=>{
    if(mode!=='spin'||!job)return
    pause();output.setPointerCapture(e.pointerId)
    start={x:e.clientX,i:index}
  }
  output.onpointermove=e=>{
    if(!start||!job)return
    const i=start.i-Math.round((e.clientX-start.x)*job.total/output.clientWidth)
    if(wrap(i,job.count)!==index)showFrame(i)
  }
  output.onlostpointercapture=()=>start=null
  for(const key of ['base','edited'])$('#'+key).onclick=()=>reference(key)
  $('#comparison input').oninput=e=>compare.style.setProperty('--cut',e.target.value+'%')
  $('#modes').onclick=e=>{if(e.target.dataset.kind)select(e.target.dataset.kind)}
  $('#visualize').onclick=()=>{
    if(locked){stop();clearImage();lock(false)}
    else toggle(!vis.active)
  }
  vis.setTime=t=>{timeOfDay=t;for(const b of document.querySelectorAll('[data-time]')){b.classList.toggle('selected',t===b.dataset.time);b.setAttribute('aria-pressed',t===b.dataset.time)}}
  vis.getTime=()=>timeOfDay
  return vis
}
