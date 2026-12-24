import {metrics} from './estimate.js'

export const wallLabels={front:'Front',entry:'Wejście',gate:'Brama',garage:'Garaż',side:'Bok prawy',right:'Bok prawy',rear:'Ogród',suite:'Pokój przy tarasie',patio:'Taras',left:'Bok lewy','front-gable':'Szczyt frontowy','rear-gable':'Szczyt ogrodowy'}
export function segments(c){
  const {width:w,depth:d}=c.dimensions
  const a=w-6.9,b=3.3,k=5.7,e=12.4
  return c.modelId==='newhouse'?{entry:[0,b,a,b],gate:[a,0,w,0],garage:[w,0,w,6.8],side:[w,6.8,w,d],rear:[w,d,k,d],suite:[k,d,k,e],patio:[k,e,0,e],left:[0,e,0,b]}:
    {front:[0,0,w-2.1,0],entry:[w-2.1,0,w-2.1,1.9],right:[w,1.9,w,d],rear:[w,d,0,d],left:[0,d,0,0],'front-gable':[0,0,w,0],'rear-gable':[w,d,0,d]}
}
const rooms=[
  [[1.13,1.24,'Gosp.',3.94],[3.5,1.24,'Wejście',2.53],[1.13,3.39,'WC',2.17],[3.28,3.53,'Hol',5.16],[5.53,3.6,'Kuchnia',6.64],[3.94,7.29,'Salon',20.42]],
  [[3.5,1.98,'Sypialnia',12.59],[3.7,4.87,'Hol',3.77],[5.68,4.87,'WC',1.83],[1.8,7.69,'Pokój',6.77],[5.13,7.69,'Pokój',8.10]],
  [[1.92,5,'Kuchnia',10.86],[4.62,5,'Spiż.',2.49],[6.36,5,'Hol',6.88],[2.96,9.43,'Salon',29.28],[7.51,7.98,'WC',3.51],[7.51,10.94,'Łazienka',7.59],[8.39,14.4,'Sypialnia',16.44],[12.78,14.4,'Pokój',11.02],[10.23,11.86,'Hol',13.38],[12.34,9.05,'Pokój',10.17],[12.34,7.56,'Gosp.',5.36],[10.94,3.25,'Garaż',35.99]]
]
const parts=[
  [[2.3,0,2.3,5.97],[0,2.53,4.8,2.53],[0,4.28,2.3,4.28],[4.2,2.53,4.2,4.77],[0,5.97,2.3,5.97]],
  [[0,3.96,6.9,3.96],[0,5.84,6.9,5.84],[2.3,3.96,2.3,5.84],[4.57,3.96,4.57,5.84],[3.45,5.84,3.45,9.55]],
  [[4,3.3,4,6.8],[5.23,3.3,5.23,6.8],[7.45,3.3,7.45,6.8],[0,6.8,14.35,6.8],[5.7,8.2,5.7,12.4],[5.7,8.2,9.1,8.2],[5.7,9.63,9.1,9.63],[9.1,8.2,9.1,12.4],[5.7,12.4,14.35,12.4],[11.18,12.4,11.18,16.4],[10.7,6.8,10.7,11.1],[10.7,11.1,14.35,11.1],[10.7,8.4,14.35,8.4]]
]
export function drawing(m,c,mode,floor,item,wall,point,network){
  const nh=c.modelId==='newhouse',k=nh?2:floor,{width:w,depth:d}=c.dimensions
  const {o,ratio,wall:z,rise,height,angle,basement}=metrics(m,c)
  const sx=w/(nh?14.35:6.9),sy=d/(nh?16.4:9.55),sc=nh?1.52:1
  const section=mode==='section',plan=mode==='plan',roof=mode==='top'
  const h=section?height:d, pad=1.96*sc, cellar=section&&basement?2.55:0
  const ink='#29463e',green='#138964',muted='#587269',light='#e4eee7'
  const line=(x,y,u,v,size=.068,col=ink,attr='')=>`<line x1="${x}" y1="${y}" x2="${u}" y2="${v}" stroke="${col}" stroke-width="${size}" ${attr}/>`
  const rect=(x,y,a,b,fill,attr='')=>`<rect x="${x}" y="${y}" width="${a}" height="${b}" fill="${fill}" ${attr}/>`
  const txt=(x,y,t,size=.235,col=ink)=>`<text transform="translate(${x} ${y}) scale(1 -1)" fill="${col}" font-size="${size*sc}" font-weight="700" text-anchor="middle">${t}</text>`
  const box=(x,y,u,v)=>rect(x,y,u,v,'#fff',`stroke="${ink}" stroke-width=".14"`)
  let s=''
  if(section){
    const high=o.shape==='Jednospadowy'?w:w/2
    s+=box(0,0,w,z)+line(-1,-.28,w+1,-.28,.08,muted)
    if(basement){
      const size=Math.max(w*.36,Math.min(w,basement/d))
      s+=box(0,-2.55,size,2.55)+txt(size/2,-1.3,basement+' m²')
    }
    if(!nh)s+=line(0,2.96,w,2.96,.21)+txt(w/2,4.04,o.shape==='Dwuspadowy'?'Poddasze':'Piętro')
    s+=txt(w/2,1.4,'Parter')
    const e=o.eave/100
    if(angle){
      s+=line(-e,z-rise*e/high,high,z+rise,.16,green)
      if(high<w)s+=line(high,z+rise,w+e,z-rise*e/high,.16,green)
      else s+=line(w,z,w,z+rise,.12)
      s+=txt(w*.28,z+rise*.34+.58*sc,angle+'°')
    }else s+=rect(-e,z,w+2*e,rise,green)
    s+=txt(w/2,z+rise+.54*sc,'Wysokość '+height.toFixed(2)+' m')
  }else if(roof){
    const e=o.eave/100,hip=o.shape==='Kopertowy'
    s+=box(-e,-e,w+2*e,d+2*e)+rect(0,0,w,d,light)
    if(hip){
      for(const x of [-e,w+e])s+=line(x,-e,w/2,w/2)+line(x,d+e,w/2,d-w/2)
      s+=line(w/2,w/2,w/2,d-w/2)
    }else if(o.shape==='Dwuspadowy')s+=line(w/2,-e,w/2,d+e)
    else s+=txt(w/2,d*.83,o.shape)
    for(let i=0;i<o.lights;i++){
      const left=nh&&hip
      const x=left?w*.22:hip?w-1.10:w*.72,y=(left?d*(1-o.lightPosition/100):d*o.lightPosition/100)+[0,-1.36,1.36][i]
      s+=rect(x-.53,y-.46,1.06,.92,'#a4ced8','data-light="true" stroke="#1c6678" stroke-width=".06"')
    }
    if(o.dormer)s+=rect(w-2, .73,1.8,1.5,muted)+txt(w-1.1,1.4,'Lukarna',.18,'white')
    if(o.pv){
      const x=nh&&hip?w/2-2.85:.15,y=nh?(hip?.18:(d-6)/2):2.88
      const a=hip?(nh?5.7:.45*o.pv/2):w*.11*o.pv/2,b=hip?(nh?.45*o.pv:4):6
      s+=rect(x,y,a,b,'#334d63')+txt(x+a/2,y+b/2,'PV',.22,'white')
    }
    s+=txt(w/2,d+1.39,o.shape+' · '+angle+'°')
  }else{
    const outline=nh?`0,3.3 ${w-6.9},3.3 ${w-6.9},0 ${w},0 ${w},${d} 5.7,${d} 5.7,12.4 0,12.4`:
      floor?`0,0 ${w},0 ${w},${d} 0,${d}`:`0,0 ${w-2.1},0 ${w-2.1},1.9 ${w},1.9 ${w},${d} 0,${d}`
    s+=rect(0,0,w,d,light)+`<polygon points="${outline}" fill="white" stroke="${ink}" stroke-width=".14"/>`
    for(const [x,y,a,b] of parts[k])s+=line(x*sx,y*sy,a*sx,b*sy,.073,muted)
    if(!nh)for(let i=0;i<10;i++)s+=line(.3*sx,(4.38+i*.15)*sy,2*sx,(4.38+i*.15)*sy,.034)
    const seg=segments(c)
    for(const [id,p] of Object.entries(seg)){
      if(+id.endsWith('gable')!==floor)continue
      s+=line(...p,.19,id===wall?green:ink,`data-wall="${id}"`)
    }
    for(const [key,a] of Object.entries(c.openings)){
      if(+a.wall.endsWith('gable')!==floor)continue
      const [x,y,u,v]=seg[a.wall],lo=a.offset-a.width/2,hi=lo+a.width,dx=Math.sign(u-x),dy=Math.sign(v-y)
      const start=[x+dx*lo,y+dy*lo],end=[x+dx*hi,y+dy*hi]
      s+=line(...start,...end,.24,'#f8fffe')+line(...start,...end,.13,key===item?'#d06932':'#4893a9',`data-opening="${key}"`)
      if(a.kind==='door')s+=line(...start,start[0]-dy*.8,start[1]+dx*.8,.05)
    }
    if(o.balconyDepth&&floor){const a=c.openings.loft;s+=rect(a.offset-a.width/2-.48,-o.balconyDepth/100,a.width+.96,o.balconyDepth/100,light)}
    for(const p of o.pillars||[])s+=rect(p.x*w-p.size/200,p.y*d-p.size/200,p.size/100,p.size/100,ink)
    for(const p of o.rooms||[])if(p.floor===floor)s+=line(p.x*w,p.y*d,p.u*w,p.v*d,.145,p.kind==='Ściana'?ink:p.kind==='Drzwi'?'#dc8744':green,p.kind==='Schody'?'stroke-dasharray=".1 .05"':'')
    const conduits={water:['Woda i kanalizacja',o.waterPoints+' pkt','#247ba0'],heat:[o.distribution,o.heat,'#bc572a'],power:['Elektryka',o.power+' pkt · '+o.circuits+' mod.','#956b1b'],air:[o.vent,o.ac+' stref klimatyzacji','#366f58']}
    const [label,value,col]=conduits[network]
    for(const [x,y,name,a] of rooms[k]){
      if(plan){
        s+=txt(x*sx,y*sy+.06,name,.207)+txt(x*sx,y*sy-.22*sc,(a*ratio*(floor&&o.shape!=='Dwuspadowy'?44/33.06:1)).toFixed(1),.18,muted)
      }else if(network!=='water'||['Kuchnia','Gosp.','WC','Łazienka'].includes(name)){
        s+=line(w/2,-.44,w/2,y*sy,.065,col)+line(w/2,y*sy,x*sx,y*sy,.065,col)+`<circle cx="${x*sx}" cy="${y*sy}" r=".14" fill="${col}"/>`+txt(x*sx,y*sy+.25,name,.18)
      }
    }
    if(point)s+=`<circle cx="${point.x*w}" cy="${point.y*d}" r=".12" fill="#ca5d31"/>`
    s+=txt(w/2,d+.6*sc,plan?(floor?'Góra':'Parter')+' · powierzchnie w m²':label+' · '+value,.24,green)
  }
  s+=txt(w/2,-cellar-1.36*sc,w.toFixed(2)+' m'+(section?'':'  ×  '+d.toFixed(2)+' m    /    od ulicy'),.26)
  return `<svg role="img" aria-label="Schemat poglądowy domu" viewBox="${-pad} ${-pad} ${w+2*pad} ${h+2*pad+cellar}"><g id="world" transform="translate(0 ${h}) scale(1 -1)">${s}</g></svg>`
}
