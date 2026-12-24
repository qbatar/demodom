import {settings,metrics,estimate,area,spread,summary,numbers} from './estimate.js'
import {segments,wallLabels,drawing} from './drawing.js'
import {icon} from './icons.js'
import {viewport} from './view.js'
import {visualization} from './visual.js'

const $=s=>document.querySelector(s), canvas=$('#canvas'), stage=$('#stage')
const copy=structuredClone, same=(a,b)=>JSON.stringify(a)===JSON.stringify(b)
const meters=n=>n.toLocaleString('pl-PL',{minimumFractionDigits:2,maximumFractionDigits:4})+' m'
let timer
function toast(message){
  $('#toast').textContent=message;$('#toast').hidden=false
  clearTimeout(timer);timer=setTimeout(()=>$('#toast').hidden=true,3600)
}
const hip=new URLSearchParams(location.search).get('model')==='newhouse'
const model=await fetch(hip?'/api/model/newhouse':'/api/model').then(r=>r.json())
const project=$('#project')
project.value=model.base.modelId
model.name=project.selectedOptions[0].textContent
document.title=model.name+' · Forma | Konfigurator domów'
canvas.setAttribute('aria-label','Obracany model 3D domu '+model.name)
$('.code').textContent=model.reference
const switchTo=id=>location.assign(id==='newhouse'?'/?model=newhouse':'/')
project.onchange=()=>switchTo(project.value)
window.addEventListener('pageshow',event=>{
  project.value=model.base.modelId
  if(event.persisted){
    // A cached document can predate an import made on the other project page.
    try{
      const latest=localStorage.getItem(localKey)
      if(latest&&latest!==JSON.stringify(current))location.reload()
    }catch{}
  }
})
if(hip)$('#view').add(new Option('Lewy bok','left'),3)
const spec=model.geometry
function run(wall,{width:w,depth:d}){
  if(hip)return {entry:w-spec.garageWidth,gate:spec.garageWidth,garage:spec.garageDepth,
    side:d-spec.garageDepth,rear:w-spec.patioWidth,suite:d-spec.loungeDepth,
    patio:spec.patioWidth,left:spec.loungeDepth-spec.porchDepth}[wall]
  return {left:d,entry:spec.porchDepth,front:w-spec.porchWidth,'front-gable':w,
    right:d-spec.porchDepth,rear:w,'rear-gable':w}[wall]
}
const changes=[],future=[]
let current=model.base,draft=copy(current),mode='facade',zone='facade',item=hip?'corner':'utility',sub='move'
let view,visual,lastBuffer
try{
  view=viewport(canvas,model)
}catch(e){
  $('#loading').textContent='Widok 3D wymaga WebGL 2. Włącz akcelerację sprzętową i odśwież stronę.'
  throw e
}
const zones={facade:'Ściany',gables:hip?'Okładzina':'Szczyt',surround:'Garaż',base:'Cokół',frames:'Ramy','entry-door':'Drzwi',glazing:'Szkło'}
const items=hip?{corner:'Kuchnia · front','kitchen-side':'Kuchnia · bok',entrance:'Drzwi wejściowe',gate:'Brama garażowa',
  'slot-1':'Garaż · okno 1','slot-2':'Garaż · okno 2',service:'Drzwi boczne',study:'Pokój · okno 1',bedroom:'Pokój · okno 2',
  garden:'Sypialnia · ogród',suite:'Sypialnia · taras',terrace:'Drzwi tarasowe',living:'Salon · bok'}:{utility:'Okno frontowe',entrance:'Drzwi wejściowe',loft:'Okno na poddaszu',kitchen:'Okno w kuchni',dining:'Okno w jadalni',terrace:'Drzwi tarasowe','balcony-left':'Balkon · lewe drzwi','balcony-right':'Balkon · prawe drzwi'}
const dims={width:'Szerokość',depth:'Głębokość',wallHeight:'Wysokość ściany'}
const sections={start:'Start',size:'Bryła',roof:'Dach',openings:'Okna i drzwi',systems:'Instalacje',facade:'Elewacja',inside:'Wykończenie',energy:'Energia i sprzęt',visual:'Wizualizacja',summary:'Podsumowanie'}
const order=Object.keys(sections)
const palette=['#F5F2EA','#DDCFB8','#C0BEB6','#94978E','#666E6C','#343A42','#A26348']
const tint={'plaster-fine':'#F5F2EA','brick-light':'#DFCEB9','wood-oak':'#FFFFFF','stone-split':'#FFFFFF','tile-flat':'#343A42','metal-seam':'#434B52','metal-coated':'#282A2C'}
function renderFinish(){
  const {color,material}=draft.finishes[zone]
  const chips=zone==='roof'||zone==='frames'?['#343A42','#434B52','#282A2C','#715143','#974832','#76817A','#E1D9CA']:[...palette]
  if(zone!=='facade'&&zone!=='roof'&&zone!=='frames')chips[0]='#FFFFFF'
  if(zone==='entry-door')chips[1]='#B69174'
  const choices=model.zones[zone].map(key=>{
    const spec=model.catalog[key],checked=key===material
    let bg='url(/maps/'+spec.maps.color+')'
    if(key==='metal-seam')bg='repeating-linear-gradient(105deg,#555e65,#758189 27px,#272e35 28px,#38404a 31px,#959ba0 33px)'
    if(key==='metal-coated')bg='linear-gradient(140deg,#34373c,#62686b,#363a3c)'
    return '<button class="choice '+(checked?'selected':'')+'" data-mat="'+key+'" aria-pressed="'+checked+'"><b style="background-image:'+bg+'"></b><span>'+spec.label+'</span>'+(checked?icon('check'):'')+'</button>'
  }).join('')
  return (zone==='glazing'?'':zone==='roof'&&design().shape==='Płaski'?'<h3>Membrana dachowa</h3>':'<div class="row">Materiał</div><div class="choices">'+choices+'</div>')+
    '<div class="row">Kolor <span class="hex">'+color+'</span></div><div class="chips">'+chips.map(c=>{
      const checked=c===color
      return '<button class="chip '+(checked?'selected ':'')+(parseInt(c.slice(1,3),16)<160?'dark':'')+'" title="'+c+'" style="background:'+c+'" aria-pressed="'+checked+'" data-color="'+c+'">'+(checked?icon('check'):'')+'</button>'
    }).join('')+'<label title="Własny kolor" class="custom '+(!chips.includes(color)?'selected':'')+'">'+icon('plus')+'<input id="customColor" type="color" value="'+color+'" aria-label="Własny kolor"></label></div>'
}
function tabs(list,selected){
  return '<div class="subtabs">'+list.map(([k,label])=>'<button data-tab="'+k+'" class="'+(k===selected?'selected':'')+'" aria-pressed="'+(k===selected)+'">'+label+'</button>').join('')+'</div>'
}
function range(k,label,value,min,max){
  return '<div class="range"><label class="row" for="'+k+'">'+label+'<output>'+meters(value)+'</output></label><input id="'+k+'" type="range" min="'+min+'" max="'+max+'" step="0.0005" value="'+value+'"><small><span>'+meters(min)+'</span><span>'+meters(max)+'</span></small></div>'
}
let diagram='model',floor=0,wall=hip?'entry':'front',point,tool='',network='water',zoom=1,night=false
const kinds={window:'Okno',door:'Drzwi',slider:'Przeszklenie tarasowe',garage:'Brama',balcony:'Drzwi balkonowe'}
const modes={model:'3D',plan:'Rzut',top:'Rzut dachu',section:'Przekrój',network:'Schemat'}
const design=()=>settings(model,draft)
const label=k=>items[k]||kinds[draft.openings[k].kind]+' '+k.slice(4)
const option=(key,name,selected)=>`<option value="${key}" ${key===selected?'selected':''}>${name}</option>`
const btn=(action,title,cls='')=>`<button data-action="${action}" class="action ${cls}">${title}</button>`
const note=s=>`<p class="note">${s}</p>`
const group=(title,s)=>`<div class="block"><h3>${title}</h3>${s}</div>`
const check=(id,title,yes)=>`<label class="field">${title}<input type="checkbox" id="${id}" ${yes?'checked':''}></label>`
function fields(keys){
  const o=design()
  return keys.split(' ').filter(k=>model.fields[k]).map(k=>{
    const f=model.fields[k],v=o[k],id='opt-'+k
    if(f.type==='boolean')return check(id,f.title,v)
    let input
    if(f.enum)input=`<select id="${id}" class="select">${f.enum.map(x=>option(x,x===0?'Brak':x+({pv:' kWp',battery:' kWh',flow:' m³/h',exchanger:' m³/h'}[k]||''),v)).join('')}</select>`
    else if(f.type==='string')input=`<input type="color" id="${id}" value="${v}">`
    else input=`<span class="stepper"><button data-step="-1" aria-label="Zmniejsz">−</button><input id="${id}" type="number" step="${f.step}" min="${f.minimum}" max="${f.maximum}" value="${v}"><button data-step="1" aria-label="Zwiększ">+</button></span>`
    return `<div class="field ${f.enum?'stack':''}"><label for="${id}">${f.title}${f.unit?' ('+f.unit+')':''}</label>${input}</div>`
  }).join('')
}
function wallPicker(add=false){
  const keys=Object.keys(segments(draft)).filter(k=>!add||canAdd(k))
  return `<label class="field stack">Ściana<select id="wall" class="select">${keys.map(k=>option(k,wallLabels[k],wall)).join('')}</select></label>`
}
const canAdd=k=>k!=='gate'&&(hip||k!=='entry')
function choices(c,list){
  return list.map(([value,name])=>option(value,name,c)).join('')
}
function content(){
  const o=design(),stats=metrics(model,draft)
  if(mode==='start'){
    return `<div class="intro"><strong>${model.name}</strong><p>${hip?'Parterowy · garaż dwustanowiskowy':'Dwie kondygnacje · balkon'}<br>${area(stats.living)} powierzchni mieszkalnej</p></div>`+
      note('Projekt zmienisz u góry strony. Ostatnie ustawienia każdego domu zapisują się automatycznie w tej przeglądarce.')+
      btn('example',hip?'Pokaż przykład z dwiema bramami':'Pokaż przykład z lukarną i balkonem')+
      '<a href="/detale/" target="_blank" rel="noopener" class="action">Detale · przed i po ↗</a>'+
      group('Moje warianty',btn('saveCopy','+ Zapisz kopię')+copies().map((c,i)=>`<div class="pair">${btn('load-'+i,'Wariant '+(i+1)+' · '+new Date(c.date).toLocaleDateString('pl-PL'))}${btn('remove-'+i,'Usuń')}</div>`).join(''))+
      group('Pliki i linki',btn('save','Pobierz plik projektu')+btn('open','Otwórz z pliku')+btn('share','Udostępnij wariant'))
  }
  if(mode==='size'){
    const d=draft.dimensions
    return Object.entries(dims).map(([k,label])=>range(k,label,d[k],...model.limits[k])).join('')+
      `<div class="row">Wysokość domu <output id="ridge">${meters(stats.height)}</output></div>`+
      note('Rozmiary stolarki są stałe przy zmianie bryły. Zakresy wymiarów są demonstracyjne.')+
      group('Kondygnacje',fields('gates cellar'+(o.cellar?' cellarArea':''))+btn('section','Pokaż przekrój'))+
      group('Układ wnętrza',note('Wybierz narzędzie i kliknij początek oraz koniec odcinka na rzucie. Drzwi i schody są oznaczeniami na planie.')+
      ['Ściana','Drzwi',...(!hip?['Schody']:[])].map(t=>btn('draw-'+t,t,tool===t?'picked':'')).join('')+
      (tool?btn('end','Zakończ rysowanie'):'')+((o.rooms||[]).length?btn('erase','Usuń ostatni odcinek'):''))+
      group('Ściany i fundamenty',fields('masonry insulation wallCm foundation xps'))
  }
  if(mode==='openings'){
    let s=tabs([['move','Położenie'],['frames','Ramy'],['entry-door','Drzwi'],...(hip?[['garage','Brama']]:[]),['glazing','Szkło']],sub)
    if(sub!=='move')return s+renderFinish()+fields(({frames:'frameType','entry-door':'doorStyle',garage:'gates'})[sub]||'')
    const a=draft.openings[item],d=draft.dimensions
    const length=run(a.wall,d),[lo,hi]=spec.clearance?.[a.wall]??[0,0]
    const dim=(key,title)=>`<label class="field">${title} (cm)<input type="number" min="0" max="570" step="0.5" id="dim-${key}" value="${+(a[key]*100).toFixed(2)}"></label>`
    const windows=['slider','window','balcony'].includes(a.kind)
    const upper=wall.endsWith('gable')
    return s+'<select class="select" aria-label="Wybór okna lub drzwi" id="item">'+Object.keys(draft.openings).map(k=>option(k,label(k),item)).join('')+'</select><br><br>'+
      range('offset','Położenie środka',a.offset,a.width/2+lo,length-a.width/2-hi)+dim('width','Szerokość')+dim('height','Wysokość')+(a.kind==='window'?dim('sill','Parapet'):'')+
      (windows&&o.shades!=='Bez osłon'?check('unshaded','Pomiń osłonę tego okna',o.unshaded?.includes(item)):'')+(windows?check('splits','Szprosy',o.splits?.includes(item)):'')+(a.kind==='window'?check('shutters','Okiennice',o.shutters?.includes(item)):'')+
      (item==='gate'?'':btn('delete','Usuń element','danger'))+note('Przeciągnij na modelu lub rzucie. Odległość mierzymy od lewej krawędzi ściany widzianej z zewnątrz.')+
      group('Nowy otwór',wallPicker(true)+`<select class="select" aria-label="Rodzaj nowego otworu" id="addKind">${choices('window',Object.entries(kinds).filter(([k])=>upper?['window','balcony'].includes(k):['window','door','slider'].includes(k)))}</select>`+btn('add','+ Dodaj na ścianie')+note('Pierwsze wolne miejsce od lewej. Sprawdź odległości od narożników na rzucie.'))+
      group('Osłony i balkon',fields('shades '+(o.shades!=='Bez osłon'?'shadeDrop ':'')+'shutterColor rail '+(o.rail!=='Drewniana'?'railColor ':'')+(draft.openings.loft?'balconyDepth':'')))
  }
  if(mode==='roof')return renderFinish()+group('Konstrukcja',fields('shape '+(o.shape==='Płaski'?'parapet':o.shape==='Jednospadowy'?'':'pitch')+' eave soffit cornice '+(o.shape===model.fields.shape.default?'chimney dormer':''))+
    note('Powierzchnia połaci ok. '+area(stats.roof)+' · '+stats.angle+'°. Wymiary i obróbki są poglądowe.')+btn('top','Pokaż rzut dachu'))+
    group('Okna dachowe',fields('lights '+(o.lights?'lightPosition':'')))+group('Ocieplenie',fields('roofIns roofCm'))
  if(mode==='facade'){
    const accent=o.accents?.[wall]
    return tabs((hip?['facade','gables','surround','base']:['facade','gables','base']).map(k=>[k,zones[k]]),zone)+renderFinish()+
      group('Wybrana ściana',note('Kliknij ścianę na modelu lub na rzucie, aby nadać jej osobne wykończenie.')+wallPicker()+
        `<label class="field stack">Okładzina<select id="accent" class="select">${option('','Zgodnie ze strefą',accent?.material||'')}${['plaster-fine','wood-oak','stone-split','brick-light','metal-coated'].map(k=>option(k,model.catalog[k].label,accent?.material)).join('')}</select></label>
        ${accent?`<label class="field">Kolor okładziny<input id="accentColor" type="color" value="${accent.color}"></label>`:''}
        <label class="field stack">Profil<select id="profile" class="select">${['','Listwa','Gzyms','Pas','Rowek'].map(k=>option(k,k||'Bez profilu',o.profiles?.[wall]||'')).join('')}</select></label>`+fields('profileColor'))+
      group('Słupy',fields('posts')+btn('pillar',tool==='pillar'?'Zakończ':'Dodaj słup na rzucie')+(o.pillars?.length?btn('unpillar','Usuń ostatni słup'):'')+note('Słupy możesz ustawiać pod zadaszeniem wejścia'+(hip?' lub tarasu.':'.')))
  }
  if(mode==='systems')return btn('network','Pokaż schemat')+group('Woda i kanalizacja',fields('waterPoints water sewage'))+
    group('Ogrzewanie',fields('heat distribution '+(['Podłogówka','Mieszane'].includes(o.distribution)?'heatArea':'')+' fireplace')+note('Łącznie ok. '+area(stats.total)+'. Koszt podłogówki jest ograniczony do tej powierzchni.'))+
    group('Wentylacja',fields('vent '+(o.vent==='Rekuperacja'?'vents flow exchanger humid':'')))+group('Elektryka i chłodzenie',fields('power circuits ac'))
  if(mode==='inside')return group('Ściany i posadzki',fields('plaster screed ceiling'))+group('Taras',fields('terrace canopy')+btn('garden','Widok od ogrodu'))
  if(mode==='energy')return group('Energia',fields('pv '+(o.pv?'battery':'wiring'))+btn('top','Rozmieszczenie paneli'))+group('Wyposażenie',fields('smart alarm charger outdoor'))
  if(mode==='summary')return btn('print','Drukuj / zapisz PDF')+btn('share','Udostępnij')+summary(model,draft)+numbers(model,draft)+group('Założenia kosztorysu',fields('service rate'))
}
function ui(){
  if(visual?.active)$('#numbers').innerHTML=numbers(model,current)
  if(!Object.hasOwn(draft.openings,item))item=Object.keys(draft.openings)[0]
  if(mode==='openings'&&!canAdd(wall))wall=hip?'entry':'front'
  $('.sidehead h1').textContent=sections[mode]
  $('#sections').innerHTML='<div class="content">'+content()+'</div>'
  const price=estimate(model,draft).gross,stats=metrics(model,draft)
  $('#quote').innerHTML=`<b>${area(stats.living)}</b><span>Brutto · demo</span> ${spread(price)}`
  $('#next').textContent=mode==='summary'?'Drukuj PDF':sections[order[order.indexOf(mode)+1]]+' →'
  $('#prev').disabled=mode==='start'
  for(const a of document.querySelectorAll('#steps button'))a.setAttribute('aria-current',a.dataset.mode===(visual?.active?'visual':mode)?'step':'false')
  redraw()
}
function redraw(){
  stage.classList.toggle('diagram',diagram!=='model')
  $('#viewModes').innerHTML=Object.entries(modes).map(([k,v])=>`<button data-view="${k}" aria-pressed="${diagram===k}">${v}</button>`).join('')
  const extra=$('#extras')
  extra.innerHTML=diagram==='network'?`<select id="network" aria-label="Instalacja">${choices(network,Object.entries({water:'Woda',heat:'Ogrzewanie',air:'Wentylacja',power:'Elektryka'}))}</select>`:''
  if((diagram==='plan'||diagram==='network')&&!hip)extra.innerHTML+=`<select id="floor" aria-label="Kondygnacja">${choices(floor,[[0,'Parter'],[1,'Góra']])}</select>`
  extra.hidden=!extra.innerHTML
  const paper=$('#drawing')
  paper.hidden=diagram==='model'
  if(!paper.hidden){
    paper.innerHTML=drawing(model,draft,diagram,floor,item,wall,point,network)
    const svg=paper.querySelector('svg')
    svg.style.width=svg.style.height=zoom*100+'%'
  }
  $('#hint').innerHTML=paper.hidden?icon('orbit')+' Przeciągnij, aby obrócić':tool?(tool==='pillar'?'Wskaż słup':point?'Wskaż koniec':'Wskaż początek'):'Widok poglądowy'
}

function history(){
  $('#undo').disabled=!changes.length;$('#redo').disabled=!future.length
}
const storageKey=c=>'forma.'+c.modelId+'.'+c.modelVersion
const localKey=storageKey(model.base)
let rev=0,running=false,scheduled=false,gesture=null
function saveState(){
  try{localStorage.setItem(localKey,JSON.stringify(current))}catch{}
  history()
}
function errorText(msg){
  if(hip)return msg.replace(/[a-z][a-z0-9-]*/g,k=>items[k]||dims[k]||k)
  return msg.replace(/utility|entrance|loft|kitchen|dining|terrace|balcony-left|balcony-right|wallHeight|width|depth|right|rear-gable|rear|front-gable|front|entry/g,k=>items[k]||dims[k]||({rear:'ogrodowej','rear-gable':'szczytowej od ogrodu',right:'bocznej',front:'frontowej','front-gable':'szczytowej',entry:'we wnęce'})[k])
}
function busy(value){
  for(const id of ['save','open','visualize','reset','project'])$('#'+id).disabled=value
  if(value)$('#undo').disabled=$('#redo').disabled=true
  else history()
}
// Only UI edits and validated history can reuse a mesh. Files and saved drafts always go through validation.
function sameShape(a,b){
  return a.modelId===b.modelId&&same(a.dimensions,b.dimensions)&&same(a.openings,b.openings)&&model.shapeKeys.every(k=>same(a.options?.[k],b.options?.[k]))&&
    ['roof','gables','entry-door'].every(k=>a.finishes[k].material===b.finishes[k].material)
}
async function load(data,kind='change',group=null,raw=null){
  if(kind!=='file'&&kind!=='init')draft=copy(data)
  const id=++rev
  const task={data:copy(data),kind,group,id,raw}
  scheduled=task
  if(running)return
  running=true;busy(true)
  while(scheduled){
    const t=scheduled;scheduled=null
    try{
      let buffer=lastBuffer
      const rebuild=!buffer||t.kind==='file'||t.kind==='init'||!sameShape(current,t.data)
      if(rebuild||!same(current.options,t.data.options)){
        const response=await fetch(rebuild?'/api/mesh':'/api/validate',{method:'POST',headers:{'Content-Type':'application/json'},body:t.raw??JSON.stringify(t.data)})
        if(!response.ok)throw Error((await response.json()).error)
        if(rebuild)buffer=await response.arrayBuffer()
      }
      if(t.id!==rev)continue
      if(t.data.modelId!==model.base.modelId){
        if(t.kind!=='file')throw Error('Niezgodny projekt')
        localStorage.setItem(storageKey(t.data),JSON.stringify(t.data))
        draft=copy(current)
        switchTo(t.data.modelId)
        break
      }
      const repaint=['railColor','profileColor','shutterColor'].some(k=>current.options?.[k]!==t.data.options?.[k])
      if(rebuild||repaint||!same(current.finishes,t.data.finishes))view.setModel(buffer,t.data)
      lastBuffer=buffer
      if(!same(current,t.data)){
        if(t.kind==='undo'){future.push(current);changes.pop()}
        else if(t.kind==='redo'){changes.push(current);future.pop()}
        else if(t.kind!=='init'&&(!t.group||!t.group.saved)){
          changes.push(current);if(changes.length>60)changes.shift()
          future.length=0;if(t.group)t.group.saved=true
        }
      }
      current=t.data;draft=copy(current);saveState()
      if(t.kind==='file')toast('Wczytano projekt '+model.name)
      if(!gesture)ui()
    }catch(e){
      if(t.id!==rev)continue
      if(t.kind==='init'&&!same(t.data,model.base)){
        load(model.base,'init');toast('Przywrócono ustawienia początkowe.');continue
      }
      draft=copy(current)
      if(t.kind==='init')$('#loading').textContent='Nie udało się otworzyć modelu. Odśwież stronę.'
      toast(errorText(e.message))
      if(!gesture)ui()
    }
  }
  running=false;busy(false)
}
function change(fn,g=null){
  const next=copy(draft);fn(next)
  if(!same(next,draft))load(next,'change',g)
}
function setDiagram(name){
  spin(false)
  if(name!=='plan'){point=null;tool=''}
  diagram=name;zoom=1;redraw()
}
function openSection(key){
  if(visual?.locked)return
  if(key==='visual'){if(!visual.active)$('#visualize').click();return}
  if(visual?.active)$('#visualize').click()
  if(key!==mode){tool='';point=null}
  mode=key;zone=key==='openings'?'frames':key;sub='move';ui()
  $('#edit').scrollTop=0
  $('#steps [aria-current=step]')?.scrollIntoView({block:'nearest',inline:'nearest'})
}
$('#steps').innerHTML=order.map((k,i)=>`<button data-mode="${k}"><small>${String(i+1).padStart(2,'0')}</small>${sections[k]}</button>`).join('')
$('#steps').onclick=e=>{const key=e.target.closest('button')?.dataset.mode;if(key)openSection(key)}
$('#prev').onclick=()=>openSection(order[order.indexOf(mode)-1])
$('#next').onclick=()=>mode==='summary'?printQuote():openSection(order[order.indexOf(mode)+1])
$('#quote').onclick=()=>openSection('summary')
const copyKey=localKey+'.variants'
function copies(){try{return JSON.parse(localStorage.getItem(copyKey))||[]}catch{return []}}
function printQuote(){
  const o=settings(model,current)
  const active={
    pitch:['Dwuspadowy','Kopertowy'].includes(o.shape),parapet:o.shape==='Płaski',lightPosition:o.lights>0,
    cellarArea:o.cellar,shadeDrop:o.shades!=='Bez osłon',dormer:o.shape==='Dwuspadowy',
    heatArea:['Podłogówka','Mieszane'].includes(o.distribution),wiring:!o.pv,battery:!!o.pv,
    chimney:o.shape===model.fields.shape.default
  }
  for(const key of ['flow','vents','humid','exchanger'])active[key]=o.vent==='Rekuperacja'
  $('#paper').innerHTML=summary(model,current)+'<section>'+numbers(model,current)+'<h2>Wybrane parametry</h2><div class="parameters">'+
    Object.entries(model.fields).filter(([k,f])=>f.type!=='string'&&active[k]!==false).map(([k,f])=>`<div>${f.title} — ${typeof o[k]==='boolean'?(o[k]?'Tak':'Nie'):o[k]} ${f.unit||({flow:'m³/h',exchanger:'m³/h',pv:'kWp',battery:'kWh'}[k]||'')}</div>`).join('')+'</div></section>'
  $('#paper .parameters').insertAdjacentHTML('beforeend',Object.entries(current.finishes).map(([k,f])=>
    `<div>${zones[k]||({roof:'Dach',garage:'Brama'}[k])} — ${k==='roof'&&o.shape==='Płaski'?'Membrana':model.catalog[f.material].label} ${f.color}</div>`).join(''))
  window.print()
}
function update(fn){
  change(d=>{d.schemaVersion=2;d.options??={};fn(d.options,d)})
}
function addOpening(){
  const kind=$('#addKind').value
  const upper=wall.endsWith('gable')
  const w={window:.9,door:.98,slider:1.9,balcony:.9}[kind],h={window:upper?1:1.3,door:2.1,slider:2.22,balcony:2.1}[kind]
  const length=run(wall,draft.dimensions)
  const {o,angle}=metrics(model,draft)
  const edge=upper&&o.shape==='Dwuspadowy'?Math.ceil(100*(2.96+h+(kind==='window'?.9:0)+.26-draft.dimensions.wallHeight)/Math.tan(angle*Math.PI/180))/100:.28
  const [lo,hi]=upper?[edge,Math.max(edge,wall==='rear-gable'?length-4.91:0)]:spec.clearance?.[wall]??({right:[.34,.36],left:[.38,.47],rear:[.26,length-4.91]}[wall]||[.27,.27])
  const ranges=Object.entries(draft.openings).filter(([,a])=>a.wall===wall).map(([id,a])=>{
    const margin=a.width*(design().shutters?.includes(id)?1:.5)+spec.openingGap
    return [a.offset-margin,a.offset+margin]
  }).sort((a,b)=>a[0]-b[0])
  let start=lo
  for(const [x,y] of ranges){if(x-start>=w)break;start=Math.max(start,y)}
  if(start+w>length-hi+.00001){toast('Za mało miejsca. Przesuń istniejące otwory lub wybierz inną ścianę.');return}
  let i=1
  while(draft.openings['add-'+i])i++
  item='add-'+i;floor=+upper
  update((o,d)=>d.openings[item]={kind,wall,width:w,height:h,sill:kind==='window'?.9:0,offset:+(start+w/2).toFixed(4)})
  setDiagram('plan');$('#edit').scrollTop=0
}
function action(a){
  if(['share','open','save'].includes(a))$('#'+a).click()
  if(a==='print')printQuote()
  if(a==='example'){
    const sample=copy(model.base)
    sample.schemaVersion=2
    sample.options={pv:6,lights:2,shades:'Żaluzje',profiles:{rear:'Listwa'},accents:{left:{material:'brick-light',color:'#FFEEDD'}},
      outdoor:true,charger:true,ac:2,canopy:'Pergola drewniana',...(hip?{gates:'Dwie pojedyncze',pitch:24,shape:'Kopertowy'}:
        {rail:'Pionowa',dormer:true,balconyDepth:105,shutters:['utility'],pitch:41,eave:75,cornice:true})}
    setDiagram('model');preset('home');load(sample)
  }
  if(a==='saveCopy'||a.startsWith('remove-')){
    const list=copies()
    if(a==='saveCopy')list.push({date:Date.now(),data:current})
    else list.splice(+a.slice(7),1)
    try{localStorage.setItem(copyKey,JSON.stringify(list));ui()}catch{toast('Brak miejsca w przeglądarce')}
  }
  if(a.startsWith('load-'))load(copies()[+a.slice(5)].data,'file')
  if(a==='garden'){setDiagram('model');preset('garden')}
  if(modes[a])setDiagram(a)
  if(a==='delete')update((o,d)=>{
    delete d.openings[item]
    if(item==='loft')delete o.balconyDepth
    for(const k of ['shutters','splits','unshaded'])if(o[k])o[k]=o[k].filter(id=>id!==item)
  })
  if(a==='add')addOpening()
  if(a.startsWith('draw-')||a==='pillar'||a==='end'){
    tool=a==='pillar'?(tool==='pillar'?'':'pillar'):a.slice(5);point=null
    if(a==='pillar')floor=0
    setDiagram('plan');ui()
  }
  if(a==='erase'||a==='unpillar')update(o=>o[a==='erase'?'rooms':'pillars'].pop())
}
$('#sections').onclick=e=>{
  const b=e.target.closest('button')
  if(!b)return
  const {mat,color,tab,step,action:key}=b.dataset
  if(key)return action(key)
  if(step){
    const a=b.parentElement.querySelector('input')
    a.stepUp(+step);a.dispatchEvent(new Event('change',{bubbles:true}));return
  }
  if(tab){sub=tab;zone=tab;ui()}
  if(mat&&mat!==draft.finishes[zone].material){
    change(d=>{
      d.finishes[zone]={material:mat,color:tint[mat]}
      if(zone==='frames'&&d.options)d.options.frameType=mat==='wood-oak'?'Drewno':'Aluminium'
    });ui()
  }
  if(color){change(d=>d.finishes[zone].color=color);ui()}
}
function endGesture(){gesture=null;if(!running)ui()}
$('#sections').oninput=e=>{
  const a=e.target
  if(a.type==='range'){
    gesture??={}
    const n=+a.value
    a.parentNode.querySelector('output').value=meters(n)
    change(d=>{if(a.id==='offset')d.openings[item].offset=n;else d.dimensions[a.id]=n},gesture)
    if($('#ridge'))$('#ridge').value=meters(metrics(model,draft).height)
  }
}
$('#sections').onchange=e=>{
  const a=e.target,id=a.id
  if(a.type==='number'&&(!a.checkValidity()||!a.value)){toast('Zakres od '+a.min+' do '+a.max);ui();return}
  if(id==='item'){item=a.value;wall=draft.openings[item].wall;floor=+wall.endsWith('gable');ui()}
  if(a.type==='range')endGesture()
  if(id==='customColor'){change(d=>d.finishes[zone].color=a.value.toUpperCase());ui()}
  if(id==='wall'){wall=a.value;floor=+wall.endsWith('gable');ui()}
  if(id.startsWith('dim-'))update((o,d)=>d.openings[item][id.slice(4)]=+a.value/100)
  if(id.startsWith('opt-')){
    const k=id.slice(4),f=model.fields[k]
    const v=a.type==='checkbox'?a.checked:typeof f.default==='number'?+a.value:a.value
    update((o,d)=>{
      o[k]=v
      if(k==='shape'&&v!==model.fields.shape.default){delete o.dormer;delete o.chimney}
      if(k==='dormer'&&v&&o.lightPosition<47)o.lightPosition=47
      if(k==='frameType')d.finishes.frames={material:v==='Drewno'?'wood-oak':'metal-coated',color:v==='Drewno'?'#FFFFFF':v==='PCV'?'#F5F2EA':'#282A2C'}
      if(k==='pv'){if(v)delete o.wiring;else delete o.battery}
    })
    if(diagram==='network'){
      network=['heat','distribution','heatArea','fireplace'].includes(k)?'heat':['power','circuits'].includes(k)?'power':['water','sewage','waterPoints'].includes(k)?'water':'air'
    }
  }
  if(['shutters','splits','unshaded'].includes(id))update(o=>{o[id]=a.checked?[...(o[id]||[]),item]:o[id].filter(k=>k!==item)})
  if(id==='accent'||id==='profile')update(o=>{
    const map=o[id+'s']??={}
    if(!a.value)delete map[wall]
    else map[wall]=id==='profile'?a.value:{color:tint[a.value],material:a.value}
  })
  if(id==='accentColor')update(o=>o.accents[wall].color=a.value)
}
$('#share').onclick=()=>{
  const url=new URL(location.href)
  url.hash='projekt='+encodeURIComponent(JSON.stringify(current))
  $('#url').value=url.href;$('#links').showModal()
}
$('#copy').onclick=async()=>{
  $('#url').select()
  try{await navigator.clipboard.writeText($('#url').value);$('#links').close();toast('Skopiowano link do wariantu')}
  catch{toast('Skopiuj zaznaczony link za pomocą Ctrl+C')}
}
function receive(){
  if(!location.hash.startsWith('#projekt='))return
  const value=location.hash.slice(9)
  window.history.replaceState(null,'',location.pathname+location.search)
  try{
    const raw=decodeURIComponent(value)
    if(raw.length>32768)throw Error()
    const c=JSON.parse(raw)
    if(c.modelId!==model.base.modelId)throw Error()
    $('#incoming').onclose=()=>{if($('#incoming').returnValue==='open')load(c,'file',null,raw)}
    $('#incoming').showModal()
  }catch{toast('Nieprawidłowy link do projektu')}
}

$('#undo').onclick=()=>load(changes.at(-1),'undo')
$('#redo').onclick=()=>load(future.at(-1),'redo')
$('#reset').onclick=()=>{point=null;tool='';floor=0;setDiagram('model');load(model.base);openSection('facade');preset('home')}
$('#open').onclick=()=>$('#file').click()
$('#file').onchange=async e=>{
  const file=e.target.files[0];e.target.value=''
  if(!file)return
  try{
    if(file.size>32768)throw Error()
    const raw=await file.text()
    await load(JSON.parse(raw),'file',null,raw)
  }catch{toast('Wybierz prawidłowy plik projektu JSON do 32 KB.')}
}
$('#save').onclick=()=>{
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(current,null,2)],{type:'application/json'}))
  a.download=model.name+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
}
function preset(name){
  $('#view').value=name;stage.classList.toggle('match',name==='match')
  view.preset(name,current.dimensions);view.resize()
}
$('#view').onchange=e=>preset(e.target.value)
let rotation=0
function spin(on){
  cancelAnimationFrame(rotation)
  view.controls.autoRotate=on
  view.controls.autoRotateSpeed=.9
  $('#rotate').setAttribute('aria-pressed',String(on))
  $('#rotate').innerHTML=icon(on?'pause':'play')+(on?'Zatrzymaj':'Autoobrót')
  function animate(){view.controls.update();rotation=requestAnimationFrame(animate)}
  if(on)animate()
}
$('#rotate').onclick=()=>spin(!view.controls.autoRotate)
function light(evening){
  night=evening
  const t=night?'evening':'day'
  view.lighting(t);visual.setTime(t)
  $('#daylight').textContent=night?'Wieczór':'Dzień'
}
$('#daylight').onclick=()=>light(!night)
$('#viewModes').onclick=e=>{
  const k=e.target.closest('button')?.dataset.view
  if(k){setDiagram(k);ui()}
}
$('#extras').onchange=e=>{
  point=null
  if(e.target.id==='floor'){floor=+e.target.value;if(floor&&tool==='pillar')tool=''}
  else network=e.target.value
  redraw()
}
function magnify(factor){
  if(diagram==='model'){view.zoom(1/factor);return}
  zoom=Math.min(6,Math.max(1,zoom*factor))
  const p=$('#drawing'),x=(p.scrollLeft+p.clientWidth/2)/p.scrollWidth,y=(p.scrollTop+p.clientHeight/2)/p.scrollHeight
  redraw()
  p.scrollTo(p.scrollWidth*x-p.clientWidth/2,p.scrollHeight*y-p.clientHeight/2)
}
$('#plus').onclick=()=>magnify(1.18)
$('#minus').onclick=()=>magnify(1/1.18)
$('#home').onclick=()=>{if(diagram==='model')preset('home');else{zoom=1;redraw()}}
const paper=$('#drawing')
function cursor(e){
  const pos=new DOMPoint(e.clientX,e.clientY).matrixTransform($('#world').getScreenCTM().inverse())
  return {x:+(pos.x/draft.dimensions.width).toFixed(4),y:+(pos.y/draft.dimensions.depth).toFixed(4)}
}
let moving
paper.onpointerdown=e=>{
  if(diagram==='top'&&e.target.dataset.light)moving={light:true}
  else if(diagram==='plan'&&!tool&&e.target.dataset.opening){
    item=e.target.dataset.opening
    openSection('openings')
    moving={item}
  }else return
  paper.setPointerCapture(e.pointerId)
}
paper.onpointermove=e=>{
  if(!moving||!e.buttons)return
  const {x,y}=cursor(e)
  if(moving.light){
    const val=Math.round(100*(hip&&design().shape==='Kopertowy'?1-y:y))
    moving.value=Math.max(40,Math.min(56,val))
  }else{
    const a=draft.openings[moving.item]
    const [l,b,r,t]=segments(draft)[a.wall]
    moving.value=+((x*draft.dimensions.width-l)*Math.sign(r-l)+(y*draft.dimensions.depth-b)*Math.sign(t-b)).toFixed(2)
  }
}
paper.onpointerup=()=>{
  const move=moving;moving=null
  if(move?.value==null)return
  if(move.light)update(o=>o.lightPosition=move.value)
  else change(d=>d.openings[move.item].offset=move.value)
}
paper.onpointercancel=()=>moving=null
paper.onclick=e=>{
  if(diagram!=='plan')return
  if(!tool){
    if(e.target.dataset.wall){
      wall=e.target.dataset.wall
      if(mode==='openings'&&canAdd(wall))ui()
      else openSection('facade')
      $('#wall').scrollIntoView({block:'nearest'})
    }
    return
  }
  const p=cursor(e)
  if(p.x<0||p.y<0||p.x>1||p.y>1){toast('Wskaż punkt w obrysie domu');return}
  if(tool==='pillar'){update(o=>(o.pillars??=[]).push({...p,size:30}));return}
  if(!point){point=p;redraw();return}
  update(o=>(o.rooms??=[]).push({...point,u:p.x,v:p.y,floor,kind:tool}))
  point=null
}

$('#expand').onclick=()=>stage.classList.toggle('enlarged')
window.addEventListener('keydown',e=>{if(e.key==='Escape')stage.classList.remove('enlarged')})
let drag
canvas.addEventListener('pointerdown',e=>{
  if(e.button!==0||visual?.active||drag)return
  const hit=view.pick(e),key=hit?.object.name.split('.')[0]
  spin(false)
  if(!Object.hasOwn(current.openings,key)){
    const [name,id]=hit?.object.name.split('.')||[]
    if(mode==='facade'&&['wall','boards','shell','gable','rear-gable'].includes(name)){
      const k=name==='gable'?'front-gable':name==='rear-gable'?name:id
      if(wallLabels[k]){wall=k;ui()}
    }
    return
  }
  const p=hit.point.clone(),q=p.clone()
  const wall=current.openings[key].wall
  if(['front','front-gable','gate'].includes(wall)||(hip&&wall==='entry'))q.x+=1
  else if(wall.startsWith('rear')||wall==='patio')q.x-=1
  else if(['left','suite'].includes(wall))q.z+=1
  else q.z-=1
  const [x,y]=view.projectPoint(p),[a,b]=view.projectPoint(q)
  if(Math.hypot(a-x,b-y)<5)return
  e.stopImmediatePropagation()
  canvas.setPointerCapture(e.pointerId)
  item=key;openSection('openings')
  drag={id:e.pointerId,x:e.clientX,y:e.clientY,dx:a-x,dy:b-y,base:current.openings[key].offset}
  gesture={}
},true)
canvas.addEventListener('pointermove',e=>{
  if(!drag||drag.id!==e.pointerId)return
  const {x,y,dx,dy,base}=drag
  const delta=((e.clientX-x)*dx+(e.clientY-y)*dy)/(dx*dx+dy*dy)
  const n=Math.round((base+delta)*100)/100
  change(d=>d.openings[item].offset=n,gesture)
  const a=$('#offset')
  if(a){a.value=n;a.parentNode.querySelector('output').value=meters(n)}
})
canvas.addEventListener('lostpointercapture',e=>{if(drag?.id===e.pointerId){drag=null;endGesture()}})
visual=visualization({$,view,model,stage,preset,toast,restore:()=>view.setModel(lastBuffer,current),current:()=>current,same,icon})
const toggleVisual=$('#visualize').onclick
$('#visualize').onclick=()=>{
  if(!visual.active)setDiagram('model')
  toggleVisual()
  if(!visual.active)light(visual.getTime()==='evening')
  ui()
}
let initial=model.base
try{initial=JSON.parse(localStorage.getItem(localKey))||initial}catch{}
ui()
await load(initial,'init')
receive()
window.addEventListener('hashchange',()=>{if(!visual.active)receive()})
if($('#loading').textContent.startsWith('Przygotowuję'))$('#loading').hidden=true
