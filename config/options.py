"""Optional design and estimate fields for the two existing houses."""
from math import dist
import re
from .carino import walls

FINISHES=['plaster-fine','brick-light','wood-oak','stone-split','metal-coated']
COLOR={'type':'string','pattern':'^#[0-9a-fA-F]{6}$','maxLength':7}
# Options which can affect geometry or zone assignments. Remaining choices are specifications.
SHAPE=('shape','pitch','eave','lights','lightPosition','pv','shades','shadeDrop','shutters',
       'rail','gates','doorStyle','profiles','accents','terrace','canopy','posts','charger','ac',
       'pillars','soffit','cornice','splits','parapet','outdoor','rooms','chimney','frameType','unshaded','balconyDepth','dormer')

def fields(m):
    hip=m['modelId']=='newhouse'
    specs={}
    def choice(key,title,items,default=None):
        specs[key]=dict(title=title,enum=items,default=items[0] if default is None else default)
    def number(key,title,a,b,initial,step=1,unit=''):
        specs[key]=dict(title=title,type='integer' if step==1 else 'number',minimum=a,maximum=b,
                        default=initial,unit=unit,step=step)
    def flag(key,title):
        specs[key]=dict(title=title,type='boolean',default=False)
    if hip:choice('gates','Podział bramy',['Jedna szeroka','Dwie pojedyncze'])
    else:choice('rail','Balustrada balkonu',['Drewniana','Pionowa','Pozioma','Szklana'])
    choice('shape','Kształt dachu',['Dwuspadowy','Kopertowy','Jednospadowy','Płaski'],'Kopertowy' if hip else 'Dwuspadowy')
    number('pitch','Nachylenie',18 if hip else 37,33 if hip else 50,27 if hip else 45,1,'°')
    number('eave','Wysięg okapu',45,90,81 if hip else 63,1,'cm')
    number('lights','Okna dachowe',0,3,1)
    number('lightPosition','Położenie wzdłuż połaci',40,56,52,1,'%')
    number('parapet','Wysokość attyki',15,60,30,1,'cm')
    choice('soffit','Podbitka',['Projektowa','Drewno','Jak ramy','Jak elewacja'])
    flag('cornice','Gzyms pod okapem')
    if not hip:
        number('balconyDepth','Balkon od frontu (0 = francuski)',0,145,0,1,'cm')
        flag('dormer','Lukarna od strony bocznej')
    choice('chimney','Komin',['Projektowy','Jak dach','Jak elewacja','Bez komina'])
    choice('roofIns','Ocieplenie dachu',['Wełna szklana','Wełna skalna','Piana PUR','Płyty PIR'])
    number('roofCm','Grubość izolacji dachu',15,40,25,1,'cm')
    choice('frameType','Technologia ram',['Aluminium','PCV','Drewno'])
    choice('doorStyle','Skrzydło drzwi',['Projektowe','Pełne','Z przeszkleniem'])
    choice('shades','Osłony okien',['Bez osłon','Rolety','Żaluzje'])
    number('shadeDrop','Opuszczenie osłon',0,100,45,1,'%')
    choice('posts','Słupy',['Projektowe','Jak ściany','Drewno','Kamień','Jak ramy'])
    choice('masonry','Ściany nośne',['Ceramika 25 cm','Silikat 18 cm','Silikat 24 cm','Beton komórkowy 24 cm'])
    choice('insulation','Izolacja ścian',['Styropian biały','Styropian grafitowy','Wełna mineralna'])
    number('wallCm','Grubość izolacji ścian',15,30,20,1,'cm')
    choice('foundation','Posadowienie',['Ławy','Płyta'])
    number('xps','Izolacja fundamentu XPS',5,25,15,1,'cm')
    flag('cellar','Piwnica')
    number('cellarArea','Powierzchnia piwnicy',10,130 if hip else 45,30,1,'m²')
    choice('heat','Źródło ciepła',['Pompa powietrzna','Pompa gruntowa','Kocioł gazowy','Elektryczne','Bez źródła'])
    choice('distribution','Rozprowadzenie ciepła',['Podłogówka','Grzejniki','Mieszane','Brak'])
    choice('vent','Wentylacja',['Rekuperacja','Grawitacyjna','Mechaniczna wywiewna'])
    number('circuits','Moduły rozdzielnicy',18,180,90 if hip else 54)
    number('heatArea','Podłogówka (0 = cała powierzchnia)',0,200 if hip else 90,0,1,'m²')
    number('vents','Punkty wentylacyjne',2,40,16 if hip else 10)
    choice('flow','Wydajność rekuperatora',[300,400,500,600,800],400 if hip else 300)
    choice('exchanger','Gruntowy wymiennik ciepła',[0,500,600,700,900])
    flag('humid','Nawilżacz kanałowy')
    number('ac','Klimatyzacja',0,5,0,1,'stref')
    number('power','Punkty elektryczne',0,260,120 if hip else 78)
    number('waterPoints','Punkty wodno-kanalizacyjne',0,60,16 if hip else 11)
    flag('fireplace','Wkład kominkowy z montażem')
    choice('plaster','Tynki wewnętrzne',['Gipsowe','Cementowo-wapienne','Bez tynków'])
    choice('screed','Posadzki',['Cementowe','Anhydrytowe','Bez wylewki'])
    number('ceiling','Zabudowa GK',0,100,0 if hip else 100,1,'%')
    choice('terrace','Taras',['Beton','Deska drewniana','Kompozyt','Kamień'])
    choice('canopy','Przedłużenie tarasu',['Bez przedłużenia','Pergola drewniana','Pergola betonowa','Daszek płaski'])
    choice('water','Woda',['Wodociąg','Studnia głębinowa','Bez przyłącza'])
    choice('sewage','Ścieki',['Kanalizacja','Szambo','Oczyszczalnia','Bez przyłącza'])
    choice('pv','Fotowoltaika',[0,4,6,8])
    flag('wiring','Przygotowanie pod fotowoltaikę')
    choice('battery','Magazyn energii',[0,5,10,15])
    for key,label in [('smart','Inteligentny dom'),('alarm','Alarm i monitoring'),('charger','Ładowarka samochodu'),('outdoor','Oświetlenie elewacji')]:
        flag(key,label)
    choice('service','Dokumentacja i formalności',['Bez usługi','Adaptacja projektu','Adaptacja i pozwolenie'])
    number('rate','Mnożnik cen',50,200,100,1,'%')
    for key,label,default in [('profileColor','Kolor profilu','#ECE4D3'),('shutterColor','Kolor okiennic','#284439'),('railColor','Kolor balustrady','#30383A')]:
        specs[key]=dict(COLOR,title=label,default=default)
    return specs

def schema(m):
    wall_names=[k for k in walls(m,m['defaults']['dimensions']) if k!='return']
    def mapping(names,values):
        return dict(type='object',propertyNames={'enum':names},additionalProperties=values)
    def record(**props):
        return dict(type='object',properties=props,required=list(props),additionalProperties=False)
    def array(items,n=32):
        return dict(type='array',items=items,maxItems=n,uniqueItems=True)
    number=dict(type='number',minimum=0,maximum=1)
    ids=dict(type='string',pattern='^[a-z][a-z0-9-]{0,40}$')
    return dict(type='object',additionalProperties=False,properties={
        **fields(m),
        'accents':mapping(wall_names,record(material={'enum':FINISHES},color=COLOR)),
        'profiles':mapping(wall_names,{'enum':['Gzyms','Listwa','Pas','Rowek']}),
        'shutters':array(ids),'splits':array(ids),'unshaded':array(ids),
        'rooms':array(record(floor={'enum':[0,1]},x=number,y=number,u=number,v=number,
                             kind={'enum':['Ściana','Drzwi','Schody']}),24),
        'pillars':array(record(x=number,y=number,size={'enum':[20,30,40]}),8)
    })

def effective_model(m,c):
    opts=c.get('options',{})
    g=m['geometry']
    hip=m['modelId']=='newhouse'
    shape=opts.get('shape','Kopertowy' if hip else 'Dwuspadowy')
    angle={'Płaski':0,'Jednospadowy':8}.get(shape,opts.get('pitch',g['pitchDegrees']))
    return dict(m,geometry=dict(g,pitchDegrees=angle,shape=shape,parapet=opts.get('parapet',30)/100))

def check_design(m,c):
    opts=c['options']
    baseline=m['defaults']['openings']
    hip=m['modelId']=='newhouse'
    segments=walls(m,c['dimensions'])
    fixed={'gate'} if hip else set()
    if not fixed.issubset(c['openings']) or len(c['openings'])>32:
        raise ValueError('Zachowaj bramę garażową i maksymalnie 32 otwory')
    for key,o in c['openings'].items():
        wall=o['wall']
        if key in baseline:
            if any(o[k]!=baseline[key][k] for k in ('kind','wall')):
                raise ValueError('Nieprawidłowy typ lub ściana otworu')
        elif not (re.fullmatch(r'add-[1-9][0-9]?',key) and wall in segments and
                  wall not in ('gate','return') and (hip or wall!='entry') and o['kind'] in (('window','balcony') if wall.endswith('gable') else ('door','window','slider'))):
            raise ValueError('Niedostępny typ lub ściana nowego otworu')
        w,h,b=o['width'],o['height'],o['sill']
        low={'window':.38,'door':.84,'slider':1.2,'balcony':.78,'garage':4.5 if opts.get('gates')=='Dwie pojedyncze' else 2.4}[o['kind']]
        if key=='entrance':low=1.18 if hip else .9
        if not low<=w<=(5.7 if key=='gate' else 3.8) or not (.48 if o['kind']=='window' else 1.95)<=h<=2.4:
            raise ValueError(f'{key}: niedostępny wymiar stolarki')
        if b>1.8:
            raise ValueError('Niedostępna wysokość parapetu')
        if wall=='entry' and not hip and h>2.31:raise ValueError('Drzwi wychodzą ponad wnękę')
        if o['offset']>dist(*segments[wall]):raise ValueError('Środek poza ścianą')
        if key in opts.get('shutters',[]):
            l,r=o['offset']-w,o['offset']+w
            if o['kind']!='window' or l<.25 or r>dist(*segments[wall])-.25:
                raise ValueError('Brak miejsca na otwarte okiennice przy narożniku')
            for name,other in c['openings'].items():
                gap=w+other['width']*(1 if name in opts['shutters'] else .5)+.07
                if key!=name and wall==other['wall'] and abs(other['offset']-o['offset'])<gap:
                    raise ValueError('Okiennice nachodzą na sąsiedni otwór')
    if opts.get('balconyDepth') and 'loft' not in c['openings']:
        raise ValueError('Balkon wymaga drzwi na froncie poddasza')
    if opts.get('dormer') and (opts.get('shape','Dwuspadowy')!='Dwuspadowy' or opts.get('lightPosition',52)<47):
        raise ValueError('Lukarna wymaga dachu dwuspadowego i okien od 47% połaci')
    for group in ('shutters','splits','unshaded'):
        if set(opts.get(group,[]))-c['openings'].keys():raise ValueError('Nieznany otwór')
    if opts.get('battery') and not opts.get('pv'):raise ValueError('Magazyn wymaga paneli')
    if opts.get('pv') and opts.get('wiring'):raise ValueError('Okablowanie jest już w instalacji')
    w,d=c['dimensions']['width'],c['dimensions']['depth']
    def under_cover(x,y,margin):
        if hip:
            return (x<w-6.9+margin and y<3.3+margin) or (x<5.7+margin and y>12.4-margin)
        return x>w-2.1-margin and y<1.9+margin
    for p in opts.get('pillars',[]):
        x,y,a=w*p['x'],d*p['y'],p['size']/200
        if not under_cover(x,y,-a) or min(x,y,w-x,d-y)<a:
            raise ValueError('Wskaż miejsce pod zadaszeniem z odstępem od krawędzi')
    for p in opts.get('rooms',[]):
        if not p['floor']:
            for n in range(21):
                u=n/20
                if under_cover(w*(p['x']*(1-u)+p['u']*u),d*(p['y']*(1-u)+p['v']*u),0):
                    raise ValueError('Odcinek wychodzi poza wnętrze domu')
        if hip and p['floor'] or dist((p['x'],p['y']),(p['u'],p['v']))<.03:raise ValueError('Nieprawidłowy odcinek rzutu')

EXTRA={
    'profile':('plaster-fine','profileColor','#ECE4D3'),
    'shutter':('wood-oak','shutterColor','#284439'),
    'rail':('metal-coated','railColor','#30383A'),
    'solar':('metal-coated',None,'#182C42'),
    'rock':('stone-split',None,'#FFFFFF'),
    'deck':('wood-oak',None,'#897A68')
}

def finishes(c):
    opts=c.get('options',{})
    return {**c['finishes'],**{'accent-'+wall:f for wall,f in opts.get('accents',{}).items()},
            **{zone:dict(material=key,color=opts.get(field,color)) for zone,(key,field,color) in EXTRA.items()},
            'membrane':dict(material='metal-coated',color=c['finishes']['roof']['color'])}
