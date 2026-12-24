export const money=x=>Math.round(x).toLocaleString('pl-PL')+' zł'
export const area=x=>x.toLocaleString('pl-PL',{maximumFractionDigits:1})+' m²'
export const settings=(m,c)=>({...Object.fromEntries(Object.entries(m.fields).map(([k,f])=>[k,f.default])),...c.options})
export function metrics(m,c){
  const o=settings(m,c),nh=c.modelId==='newhouse'
  const {width:w,depth:d,wallHeight:h}=c.dimensions
  const usable=(x,y)=>nh?x*y-(x-6.9)*3.3-5.7*(y-12.4):x*y-2.1*1.9
  const footprint=usable(w,d)
  const thickness=(parseInt(o.masonry.match(/\d+/)[0])+o.wallCm-45)/100
  const ratio=(footprint-2*(w+d)*thickness)/(nh?usable(14.35,16.4):usable(6.9,9.55))
  const attic=nh?0:o.shape==='Dwuspadowy'?33.06:44
  const living=(nh?116.98:40.86+attic)*ratio,garage=nh?35.99*ratio:0
  const basement=o.cellar?o.cellarArea:0
  const angle=o.shape==='Płaski'?0:o.shape==='Jednospadowy'?8:o.pitch
  const e=o.eave/100, roof=(w+2*e)*(d+(!nh&&o.shape==='Dwuspadowy'?2.78:2*e))/Math.cos(angle*Math.PI/180)
  const wall=h+(!nh&&o.shape!=='Dwuspadowy'?1.65:0)
  const rise=angle?Math.tan(angle*Math.PI/180)*w*(o.shape==='Jednospadowy'?1:.5):o.parapet/100
  return {o,footprint,living,garage,basement,ratio,wall,rise,angle,height:wall+rise-m.geometry.groundZ,roof,total:living+garage+basement}
}

// Illustrative unit rates in PLN. Separate site works for the optional gross-price simulation.
export function estimate(m,c){
  const {o,footprint,total,roof,wall,basement}=metrics(m,c)
  const {width:w,depth:d}=c.dimensions
  const lines=[]
  const add=(name,price,site=false)=>{if(price>0)lines.push({name,net:Math.round(price*o.rate/100),site})}
  const rate=(key,...values)=>values[m.fields[key].enum.indexOf(o[key])]
  const material=id=>({'wood-oak':320,'stone-split':360,'brick-light':265,'metal-coated':225,'plaster-fine':95}[id]||120)
  const holes=Object.values(c.openings)
  const glass=holes.reduce((n,x)=>n+x.width*x.height,0)
  const walls=2*(w+d)*wall-glass
  add('Roboty ziemne i fundamenty',footprint*(rate('foundation',580,720)+o.xps*6))
  add('Piwnica',basement*2450)
  add('Ściany i stropy',walls*rate('masonry',342,286,328,299)+total*490)
  add('Izolacja ścian',walls*(55+o.wallCm*rate('insulation',4,5,8)))
  add('Dach i podbitka',roof*(rate('shape',550,630,510,465)+rate('soffit',45,90,75,60)+(o.shape==='Płaski'?53:c.finishes.roof.material==='tile-flat'?80:53))+(o.cornice?(w+d)*280:0))
  add('Izolacja dachu',roof*o.roofCm*rate('roofIns',4,6,7,10))
  add('Okna połaciowe',o.lights*3200+(o.dormer?12800:0))
  add('Okna i drzwi',holes.reduce((sum,h)=>sum+h.width*h.height*(h.kind==='garage'?730:h.kind==='door'?2200:rate('frameType',1540,835,1350)*(h.kind==='slider'?1.45:1)),0)+(o.gates==='Dwie pojedyncze'?3500:0)+(o.splits?.length||0)*420)
  add('Osłony i okiennice',rate('shades',0,410,620)*Object.entries(c.openings).filter(([id,x])=>!o.unshaded?.includes(id)&&['slider','window','balcony'].includes(x.kind)).reduce((a,[,b])=>a+b.width*b.height,0)+(o.shutters?.length||0)*1620)
  const accents=Object.values(o.accents||{}),fraction=Math.min(.85,accents.length*.12)
  const facade=material(c.finishes.facade.material)*.75+material(c.finishes.gables.material)*.25
  add('Elewacja i detale',walls*((1-fraction)*facade+fraction*accents.reduce((s,f)=>s+material(f.material),0)/Math.max(1,accents.length))+Object.keys(o.profiles||{}).length*1200+(o.pillars?.length||0)*1950)
  if(o.balconyDepth)add('Balkon frontowy',4500+o.balconyDepth*55)
  if(o.rail)add('Balustrada',w*rate('rail',690,820,920,1400))
  add('Zmiany w układzie', (o.rooms||[]).reduce((s,p)=>s+(p.kind==='Schody'?16500:p.kind==='Drzwi'?1700:Math.hypot((p.u-p.x)*w,(p.v-p.y)*d)*420),0))
  add('Woda i kanalizacja',o.waterPoints*820)
  add('Ogrzewanie',rate('heat',39500,71000,18300,9600,0)+rate('distribution',220,155,205,0)*(o.distribution==='Grzejniki'?total:Math.min(o.heatArea||total,total)))
  add('Wentylacja',rate('vent',o.flow*24+o.vents*730+o.exchanger*27+o.humid*6400,4500,7600))
  add('Elektryka',o.power*210+o.circuits*42)
  add('Klimatyzacja i kominek',o.ac*5300+o.fireplace*14000)
  add('Tynki, posadzki i GK',total*(rate('plaster',160,187,0)+rate('screed',86,105,0)+o.ceiling*1.6))
  add('Taras i zadaszenie',(c.modelId==='carino'?w*2.44:21.49)*rate('terrace',365,680,550,750)+rate('canopy',0,15700,23500,18700),true)
  add('Przyłącza',rate('water',7500,14300,0)+rate('sewage',8950,12000,19500,0),true)
  add('Fotowoltaika i magazyn',o.pv*4850+o.battery*2190+o.wiring*1900)
  add('Wyposażenie',o.smart*14600+o.alarm*5950+o.charger*4900+o.outdoor*3400)
  add('Dokumentacja',rate('service',0,6500,11200),true)
  const net=lines.reduce((s,r)=>s+r.net,0),gross=lines.reduce((s,r)=>s+r.net*(r.site?1.23:1.08),0)
  return {net,gross,lines}
}
export const spread=sum=>money(sum*.9).slice(0,-3)+' – '+money(sum*1.1)
export function summary(m,c){
  const {net,gross,lines}=estimate(m,c),{living,garage,basement,roof,height,total}=metrics(m,c)
  const delta=gross-estimate(m,m.base).gross
  return `<div class="report"><strong>${m.name} · kosztorys demo</strong>
    <p class="note">Powierzchnia mieszkalna ${area(living)}${garage?' · Garaż '+area(garage):''}${basement?' · Piwnica '+area(basement):''}<br>Dach ${area(roof)} · Wysokość ${height.toFixed(2)} m</p>
    <h2>${spread(gross)}</h2><p class="note">Przedział brutto ±10% · ${money(gross/total)}/m²<br>Zmiana względem projektu bazowego ${delta>0?'+':''}${money(delta)}</p>
    <table><thead><tr><th>Zakres</th><th>Netto</th><th>Brutto</th></tr></thead><tbody>
    ${lines.map(r=>`<tr><td>${r.name}${r.site?' *':''}</td><td>${money(r.net)}</td><td>${money(r.net*(r.site?1.23:1.08))}</td></tr>`).join('')}
    </tbody><tfoot><tr><th>Suma</th><th>${money(net)}</th><th>${money(gross)}</th></tr></tfoot></table>
    <p class="note">Symulacja na fikcyjnych stawkach. Przyjęto 8% podatku, a dla pozycji z * 23%. Bez gruntu i wyposażenia ruchomego. Kwoty nie stanowią oferty.</p></div>`
}

export function numbers(m,c){
  const {o,living,footprint,garage,roof,wall,height}=metrics(m,c)
  const {width:w,depth:d}=c.dimensions
  const openings=Object.values(c.openings),glass=openings.filter(a=>a.kind!=='garage'&&a.kind!=='door').reduce((n,a)=>n+a.width*a.height,0)+o.lights*.78*1.18
  const exterior=2*(w+d)*wall-openings.reduce((n,a)=>n+a.width*a.height,0)
  const rows=[['Wymiary',w.toFixed(2)+' × '+d.toFixed(2)+' m'],['Wysokość',height.toFixed(2)+' m'],['Mieszkalna',area(living)],['Zabudowa',area(footprint)],['Garaż',area(garage)],['Połacie',area(roof)],['Okna',area(glass)],['Elewacja',area(exterior)],['Dach',o.shape],['Wykończenie',m.catalog[c.finishes.facade.material].label]]
  return `<div class="block"><h3>Dom w liczbach</h3>${rows.map(([a,b])=>`<div class="row"><span>${a}</span><b>${b}</b></div>`).join('')}<p class="note">Wielkości poglądowe dla wybranego wariantu.</p></div>`
}
