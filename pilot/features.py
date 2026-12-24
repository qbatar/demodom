"""Optional additions shared by the browser mesh and Cycles."""
from math import ceil, dist, radians, tan
from collections import defaultdict
from .joinery import fittings


def plate(s,name,zone,points,thick,bevel=.004):
    s.meshes[name,zone,bevel].solid([(x,y,z-thick) for x,y,z in points],points,
                                     [(x,y) for x,y,z in points])


def roof(s,o,nh,shape):
    w,d=s.w,s.depth
    e=o.get('eave',81 if nh else 63)/100
    z=s.d['wallHeight']+(0 if nh or shape=='Dwuspadowy' else 1.65)
    slope=tan(radians(s.g['pitchDegrees']))
    standard=shape==('Kopertowy' if nh else 'Dwuspadowy')
    def level(x,y):
        if shape=='Kopertowy':rise=min(x,w-x,y,d-y)
        elif shape=='Dwuspadowy':rise=min(x,w-x)
        else:rise=x
        return z+rise*slope-(.118 if standard and nh else 0)
    def rect(name,zone,x,y,a,b,h,t):
        plate(s,name,zone,[(u,v,level(u,v)+h) for u,v in [(x,y),(a,y),(a,b),(x,b)]],t)
    if not standard:
        from .cover import alternative
        alternative(s,o,shape,e,z)
    if o.get('dormer'):
        # Short shed dormer on the free front portion of the east roof plane.
        y=1.48
        outer=w-.33
        base=level(outer,y)
        top=base+1.32
        inner=outer-1.42/slope
        for u in (y-.75,y+.63):
            s.box('dormer.side','gables',inner,outer,u,u+.12,base-.12,top,.008)
        for l,r in [(y-.65,y-.52),(y+.52,y+.65)]:
            s.box('dormer.face','gables',outer-.12,outer,l,r,base-.12,top,.006)
        for a,b in [(base-.12,base+.23),(top-.14,top)]:
            s.box('dormer.face','gables',outer-.12,outer,y-.52,y+.52,a,b,.005)
        from .joinery import rim
        def piece(tag,zone,l,r,low,high,out,back,bev=.002):
            s.box('dormer.'+tag,zone,outer+back,outer+out,l,r,low,high,bev)
        l,r,low,high=y-.52,y+.52,base+.23,top-.14
        rim(piece,'frame','frames',l,r,low,high,.063,-.032,-.137)
        rim(piece,'seal','trim',l+.063,r-.063,low+.063,high-.063,.011,-.043,-.10,.001)
        rim(piece,'sash','frames',l+.074,r-.074,low+.074,high-.074,.034,-.05,-.135)
        for out in (-.067,-.094):
            piece('light','glazing',l+.108,r-.108,low+.108,high-.108,out,out-.006)
        piece('sill','frames',l-.042,r+.042,low-.024,low+.006,.076,-.073)
        piece('drip','frames',l-.042,r+.042,low-.047,low,.076,.068)
        # Lead flashing steps around the cheeks, then turns down at the front.
        for u,v in [(y-.86,y-.74),(y+.74,y+.86)]:
            plate(s,'dormer.flashing','trim',[(x,k,level(x,k)+.043)
                  for x,k in [(inner,u),(outer+.07,u),(outer+.07,v),(inner,v)]],.055)
        piece('apron','trim',y-.76,y+.76,base-.068,base+.12,.018,-.012)
        def cap(tag,zone,l,r,offset,depth):
            plate(s,'dormer.'+tag,zone,[(x,k,top+h+offset) for x,k,h in [
                (inner,l,.23),(outer+.16,l,.10),(outer+.16,r,.10),(inner,r,.23)]],depth)
        cap('cover','roof',y-.87,y+.87,0,.12)
        for j in range(5):
            u=y-.86+j*.43
            cap('fold','roof',u-.01,u+.01,.029,.035)
        piece('fascia','trim',y-.89,y+.89,top-.036,top+.018,.17,.13)
    # Pictorial panel array on a single plane. kWp is for estimating only.
    rows={0:0,4:2,6:3,8:4}[o.get('pv',0)]
    for i in range(rows):
        for j in range(5):
            if nh and shape=='Kopertowy':
                x,y=w/2-2.85+j*1.14,.18+i*.9
                a,b=x+1.12,y+.88
            else:
                # Leave the service stack and both hip ridges clear.
                if shape=='Kopertowy':
                    x,y=.15+i*.45,2.88+j*.8
                    a,b=x+.429,y+.776
                else:
                    x,y=.12+i*w*.11,((d-6)/2 if nh else 2.88)+j*1.2
                    a,b=x+w*.11-.025,y+1.17
            rect('pv.mount','frames',x,y,a,b,.155,.13)
            rect('pv.panel','solar',x+.019,y+.019,a-.019,b-.019,.165,.012)


def customize(s):
    nh=s.model['modelId']=='newhouse'
    o=s.config.get('options',{})
    shape=s.g['shape']
    roof(s,o,nh,shape)
    if not o:return
    w,d=s.w,s.depth
    finishes={'Jak ramy':'frames','Jak ściany':'facade','Jak elewacja':'facade','Drewno':'wood',
              'Kamień':'rock','Deska drewniana':'wood','Kompozyt':'deck','Jak dach':'roof'}
    # Remap only the chosen wall and retain the original identifiers for picking.
    meshes=defaultdict(type(next(iter(s.meshes.values()))))
    for (name,zone,bev),mesh in s.meshes.items():
        key,_,wall=name.partition('.')
        if key in ('chimney','cap','vent','flue'):
            if o.get('chimney')=='Bez komina':continue
            if key=='chimney':zone=finishes.get(o.get('chimney'),zone)
        if name=='beam' and shape!='Dwuspadowy':continue
        if key in ('pier','column') or name=='patio.pier':zone=finishes.get(o.get('posts'),zone)
        if name in ('soffit','roof.soffit','roof.eave','roof.deck'):zone=finishes.get(o.get('soffit'),zone)
        if name in ('patio.tread','terrace.nosing'):zone=finishes.get(o.get('terrace'),zone)
        if key in ('wall','boards','shell','gable','rear-gable') and zone!='trim':
            if key in ('gable','rear-gable'):wall='front-gable' if key=='gable' else key
            if wall in o.get('accents',{}):zone='accent-'+wall
        if (name,zone,bev) in meshes:name+='.'+str(len(meshes))
        meshes[name,zone,bev]=mesh
    s.meshes=meshes
    for wall,segment in s.segments.items():
        if wall=='front' and nh:continue
        length=dist(*segment)
        holes=sorted(s.holes(wall),key=lambda p:p[1])
        profile=o.get('profiles',{}).get(wall)
        if profile or o.get('cornice') and not wall.endswith('gable'):
            for tag in ([profile] if profile else [])+(['Gzyms'] if o.get('cornice') and profile!='Gzyms' and not wall.endswith('gable') else []):
                base=s.upper if wall.endswith('gable') else 0
                low,h={'Gzyms':(2.22,.105),'Listwa':(.56,.064),'Pas':(.32,.33),'Rowek':(.48,.026)}[tag]
                if base and tag=='Gzyms':low=.83
                z=low+base
                cursor=0
                for _,l,r,b,t in holes+[('',length,length,z,z+h)]:
                    if b>z+h+.05 or t<z-.06:continue
                    s.rect(wall,'detail.'+wall,'trim' if tag=='Rowek' else 'profile',cursor,l,z,z+h,.046 if tag!='Gzyms' else .115,-.004,.004)
                    cursor=r
        for key,l,r,b,t in holes:
            kind=s.config['openings'][key]['kind']
            if kind in ('window','slider','balcony'):
                fittings(s,wall,key,l,r,b,t,o)
    pzone=finishes.get(o.get('posts'),'base')
    for p in o.get('pillars',[]):
        x,y,a=w*p['x'],d*p['y'],p['size']/200
        s.box('pillar',pzone,x-a,x+a,y-a,y+a,s.ground,s.upper if nh else 2.34,.005)
    for p in o.get('rooms',[]):
        if p['kind']!='Ściana':continue
        x,y,u,v=w*p['x'],d*p['y'],w*p['u'],d*p['v']
        length=dist((x,y),(u,v))
        dx,dy=(v-y)*.06/length,(x-u)*.06/length
        z=s.upper*p['floor']
        edge=[(x+dx,y+dy),(u+dx,v+dy),(u-dx,v-dy),(x-dx,y-dy)]
        s.meshes['interior','facade',.002].solid([(a,b,z) for a,b in edge],[(a,b,z+ (min(2.2,s.soffit-z) if z else 2.4)) for a,b in edge],edge)
    if o.get('canopy','Bez przedłużenia')!='Bez przedłużenia':
        zone='wood' if 'drewniana' in o['canopy'] else 'facade'
        a,b,y=(.05,5.6,d+.15) if nh else (.12,w-.12,d+2.01)
        h=2.39 if nh else 2.62
        for x in (a,b-.17):
            s.box('canopy.post',zone,x,x+.17,y+1.7,y+1.87,s.ground,h,.008)
        for start in (y,y+1.7):s.box('canopy.beam',zone,a,b,start,start+.17,h-.17,h,.006)
        if o['canopy']=='Daszek płaski':s.box('canopy.cover','frames',a,b,y,y+1.87,h,h+.11,.006)
        else:
            for j in range(15):
                x=a+(b-a-.09)*j/14
                s.box('canopy.rib',zone,x,x+.09,y-.09,y+1.98,h,h+.12,.005)
    if o.get('charger'):
        x=w-.26
        s.box('charger','frames',x-.12,x+.12,-.14,0,.78,1.22,.026)
        s.box('display','solar',x-.08,x+.08,-.15,-.14,1.03,1.15,.004)
    if o.get('ac'):
        y=5 if nh else 2
        s.box('hvac','facade',-.63,-.17,y,y+.94,s.ground,s.ground+.64,.018)
        for j in range(11):s.box('hvac.slot','trim',-.64,-.63,y+.06,y+.88,s.ground+.06+.05*j,s.ground+.084+.05*j,.002)
    if o.get('outdoor'):
        for x in ([.22,w-.19] if nh else [w-.26]):
            s.box('sconce','frames',x-.07,x+.07,-.11,0,1.53,1.81,.008)
            s.box('lens','linen',x-.06,x+.06,-.10,-.01,1.51,1.53,.004)
