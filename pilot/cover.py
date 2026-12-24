"""Roof variants. All lengths are metres. On each plane u follows the gutter and v runs uphill."""
from math import ceil, hypot, radians, tan
from .roof import exclude, tube


def clipped(poly,length):
    """Mitre both sides of one hip plane before extrusion."""
    for side in (lambda u,v:u-v,lambda u,v:length-u-v):
        result=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            l,r=side(*a),side(*b)
            if l>=-1e-8:result.append(a)
            if l*r<0 and min(abs(l),abs(r))>1e-8:
                result.append(tuple(i+(j-i)*l/(l-r) for i,j in zip(a,b)))
        poly=result
    return poly


class Plane:
    def __init__(self,s,origin,direction,length,run,pitch,hip=False):
        self.s,self.origin,self.direction=s,origin,direction
        self.length,self.run,self.pitch,self.hip=length,run,pitch,hip
        self.stretch=hypot(1,pitch)
        self.holes=[]

    def xyz(self,u,v,h):
        x,y,z=self.origin
        dx,dy=self.direction
        return x+dx*u-dy*v,y+dy*u+dx*v,z+self.pitch*v+h

    def strip(self,name,zone,u0,u1,v0,v1,lo,hi,bevel=0,*,cut=False,fall=0,atlas=None):
        pieces=[(u0,u1,v0,v1)]
        if cut:
            for hole in self.holes:
                pieces=[p for part in pieces for p in exclude(part,hole)]
        for a,b,c,d in pieces:
            if min(b-a,d-c)<1e-5:continue
            pts=[(a,c),(b,c),(b,d),(a,d)]
            if self.hip:pts=clipped(pts,self.length)
            if len(pts)<3:continue
            def face(z):
                return [self.xyz(u,v,z+fall*(v1-v)/(v1-v0)) for u,v in pts]
            if atlas:
                # Match the 11 by 13 cells of the CC0 tile atlas in both LODs.
                j,k=atlas
                uv=[(.01+(k+.04+.92*(u-u0)/(u1-u0))*2.9/11 if self.s.detail else .01+u,
                     -.08+(j+.04+.92*(v-v0)/(v1-v0))*2.9/13) for u,v in pts]
            else:uv=[(u,v*self.stretch) for u,v in pts]
            self.s.meshes[name,zone,bevel].solid(face(lo),face(hi),uv)

    def skin(self,tile):
        length,run=self.length,self.run
        strip=self.strip
        strip('roof.deck','trim',0,length,0,run,-.163,-.017,cut=True)
        strip('roof.membrane','trim',0,length,0,run,-.018,-.003,cut=True)
        if tile:
            n=ceil(run*self.stretch/.315)
            columns=ceil(length/.273)
            for j in range(n):
                v0,v1=j*run/n,(j+1)*run/n
                # Offset alternate courses by half a tile. The preview keeps the nose of each course.
                for k in range(columns+j%2 if self.s.detail else 1):
                    u=(k-.5*(j%2))*length/columns
                    u0,u1=(max(0,u),min(length,u+length/columns-.003)) if self.s.detail else (0,length)
                    strip('roof.tiles','roof',u0,u1,v0,v1-.002,-.009,.013,.002,
                          fall=.022,cut=True,atlas=(j,k))
        else:
            strip('roof.panels','roof',0,length,0,run,-.008,.005,cut=True)
            count=ceil(length/.526)
            for j in range(1,count):
                u=length*j/count
                strip('roof.seams','roof',u-.006,u+.006,0,run,.004,.039,.002,cut=True)
                strip('roof.fold','roof',u-.009,u+.012,0,run,.035,.045,.002,cut=True)
        for hole in self.holes:self.skylight(*hole)

    def skylight(self,a,b,c,d):
        strip=self.strip
        def frame(name,zone,inset,width,lo,hi):
            l,r=a+inset,b-inset
            f,g=c+inset/self.stretch,d-inset/self.stretch
            dv=width/self.stretch
            for edges in [(l,l+width,f,g),(r-width,r,f,g),(l+width,r-width,f,f+dv),(l+width,r-width,g-dv,g)]:
                strip('rooflight.'+name,zone,*edges,lo,hi,.002)
        frame('flashing','trim',-.104,.108,.043,.051)
        frame('curb','frames',-.015,.061,-.19,.132)
        frame('seal','trim',.046,.012,.081,.121)
        frame('bead','frames',.058,.023,.086,.128)
        strip('rooflight.pane','glazing',a+.081,b-.081,c+.081/self.stretch,d-.081/self.stretch,.093,.101,.001)
        strip('rooflight.well','trim',a,b,c,d,-.215,-.194)
        strip('rooflight.sill','frames',a-.025,b+.025,c-.063,c+.006,.074,.092,.003)

    def eaves(self,over,gutter=True):
        length,run=self.length,self.run
        strip=self.strip
        n=ceil(over*self.stretch/.135)
        strip('roof.fascia','trim',0,length,0,.032,-.208,.009,.003)
        for i in range(n):
            strip('roof.soffit','wood',0,length,i*over/n,(i+1)*over/n-.003,-.184,-.159,.002)
        if not self.hip:
            # Lapped verge and the underside of the overhang on both gable ends.
            for u in (0,length-over):
                strip('roof.soffit','wood',u,u+over,over,run,-.184,-.159,.002)
            for u in (0,length-.036):
                strip('roof.verge','trim',u,u+.036,0,run,-.207,.058,.004)
                strip('roof.hem','roof',u-.012,u+.048,0,run,.051,.064,.003)
        if gutter:
            # Box gutter with open channel, rolled edge and individual brackets.
            end=.066 if self.hip else 0
            for v0,v1,h0,h1 in [(-.126,0,-.139,-.132),(-.126,-.118,-.132,-.029),
                                (-.132,-.114,-.037,-.024),(-.009,0,-.132,-.015)]:
                strip('gutter.channel','trim',-end,length+end,v0,v1,h0-self.pitch*v1,
                      h1-self.pitch*v1,.002,fall=self.pitch*(v1-v0))
            for u in (0,length-.009):
                strip('gutter.end','trim',u,u+.009,-.126,0,-.139,
                      -.029,.002,fall=self.pitch*.126)
            for i in range(ceil(length/.72)):
                u=.15+i*.72
                if u+.03<length:
                    strip('gutter.bracket','trim',u,u+.03,-.131,-.126,-.14+.131*self.pitch,-.04+.131*self.pitch,.002)


def downpipes(s,over,edge,both,flat=False):
    nh=s.model['modelId']=='newhouse'
    for side in ((-1,1) if both else (-1,)):
        wall=0 if side<0 else s.w
        x=wall+side*(over+.06)
        u=wall+side*.073
        if nh:ys=(.25,s.depth-.21) if side<0 else (.37,6.64,s.depth-.2)
        else:ys=(.29,s.depth-.24) if side<0 else (s.b+.22,s.depth-.24)
        for y in ys:
            start=edge+.07 if flat else edge-.12
            if flat:
                s.box('scupper','trim',x-.09,x+.09,y-.12,y+.12,edge-.09,edge+.112,.008)
            tube(s,'pipe','trim',[(x,y,start),(x,y,edge-.253),(x-side*.039,y,edge-.316),
                                   (u+side*.049,y,edge-.57),(u,y,edge-.64),(u,y,s.ground)],.043)
            for z in (.17,1.63,edge-.79):
                tube(s,'pipe.band','frames',[(u,y,z),(u,y,z+.031)],.051)
                s.box('pipe.anchor','trim',min(u,wall),max(u,wall),y-.015,y+.015,z,z+.025)


def ridge(s,start,end,drop,step):
    """Overlapping two-sided ridge caps, also used on the four diagonals."""
    x,y,z=start
    dx,dy,dz=(b-a for a,b in zip(start,end))
    length=hypot(dx,dy)
    count=ceil(hypot(length,dz)/step)
    def pt(t,q):
        return x+dx*t-dy*q/length,y+dy*t+dx*q/length,z+dz*t+.066-abs(q)*drop
    for i in range(count):
        a,b=i/count,(i+1)/count
        for l,r in [(-.137,0),(0,.137)]:
            p=[pt(a,l),pt(b,l),pt(b,r),pt(a,r)]
            s.meshes['ridge.cap','roof',.003].solid([(u,v,h-.085) for u,v,h in p],p,
                [(a*length,l),(b*length,l),(b*length,r),(a*length,r)])
            if i:
                q=[pt(t,u) for t,u in [(a-.011/length,l),(a+.011/length,l),(a+.011/length,r),(a-.011/length,r)]]
                s.meshes['ridge.joint','roof',.002].solid(q,[(u,v,h+.009) for u,v,h in q],
                                                           [(0,0),(.022,0),(.022,.137),(0,.137)])


def flat_roof(s,plane,over):
    """Folded perimeter coping with staggered joints, drip edge and recessed roof surface."""
    z=plane.origin[2]
    w,d=s.w,s.depth
    plane.strip('roof.deck','trim',0,w+2*over,0,d+2*over,-.16,-.006,cut=True)
    plane.strip('roof.soffit','wood',0,w+2*over,0,d+2*over,-.185,-.159,cut=True)
    for i in range(ceil((w+2*over)/1.1)):
        plane.strip('roof.sheet','membrane',1.1*i,min(w+2*over,(i+1)*1.1-.005),
                    0,d+2*over,-.014,0,.001,cut=True)
    for edges in plane.holes:plane.skylight(*edges)
    for x,y,dx,dy,length in [(-over,-over,1,0,w),(w+over,-over,0,1,d),
                              (w+over,d+over,-1,0,w),(-over,d+over,0,-1,d)]:
        length+=2*over
        wall=Plane(s,(x,y,z),(dx,dy),length,.16,0)
        h=s.ridge-z
        wall.strip('parapet','facade',0,length-.16,0,.16,-.14,h-.032)
        wall.strip('coping.shadow','trim',0,length-.16,-.005,.16,h-.044,h-.026)
        wall.strip('coping.drip','trim',0,length,-.01,.07,-.19,-.135,.002)
        n=ceil(length/1.82)
        for j in range(n):
            l=(length-.16)*j/n-.032
            r=(length-.16)*(j+1)/n-.034
            wall.strip('capping','frames',l,r,-.032,.192,h-.03,h,.003,fall=.005)
            wall.strip('capping.hem','frames',l,r,-.032,-.022,h-.061,h-.024,.002)
    downpipes(s,over,z,True,flat=True)


def alternative(s,opts,shape,e,z):
    w,d=s.w,s.depth
    slope=tan(radians(s.g['pitchDegrees']))
    hip=shape=='Kopertowy'
    mono=shape=='Jednospadowy'
    tile=s.config['finishes']['roof']['material']=='tile-flat'
    # Stop the wall under the roof, including at the mitred corners.
    head=z-(.166 if hip or shape=='Płaski' else .19)
    s.box('wall.head','facade',0,w,0,d,s.soffit,head)
    edge=z-e*slope
    run=(w+2*e)/(1 if mono else 2)
    extent=d+2*e
    if shape=='Płaski':
        plane=Plane(s,(-e,-e,z),(1,0),w+2*e,extent,0)
        planes=[plane]
    else:
        left=Plane(s,(-e,d+e,edge),(0,-1),extent,run,slope,hip)
        planes=[left]
        if not mono:planes.append(Plane(s,(w+e,-e,edge),(0,1),extent,run,slope,hip))
        if hip:
            planes.extend([Plane(s,(-e,-e,edge),(1,0),w+2*e,run,slope,True),
                           Plane(s,(w+e,d+e,edge),(-1,0),w+2*e,run,slope,True)])
        else:
            for a,b in ([(0,w)] if mono else [(0,w/2),(w/2,w)]):
                pts=[(a,0),(b,0),(b,d),(a,d)]
                def top(x):return z+(x if mono else min(x,w-x))*slope-.157
                s.meshes['infill','facade',0].solid([(x,y,head) for x,y in pts],
                    [(x,y,top(x)) for x,y in pts],pts)
        plane=planes[0] if mono else planes[1]

    # Apertures are cut through covering and substrate. Keep all four corners on the same plane.
    for i in range(opts.get('lights',1)):
        x=w-1.10 if hip else .72*w
        y=d*opts.get('lightPosition',52)/100+[0,-1.42,1.42][i]
        if shape=='Płaski':u,v=x+e,y+e
        elif mono:u,v=d+e-y,x+e
        else:u,v=y+e,w+e-x
        radius=.58/plane.stretch
        plane.holes.append((u-.425,u+.425,v-radius,v+radius))

    if shape=='Płaski':
        flat_roof(s,plane,e)
        return
    for p in planes:
        p.skin(tile)
        p.eaves(e)
    downpipes(s,e,edge,not mono)
    if mono:
        plane.strip('roof.soffit','wood',0,extent,run-e,run,-.184,-.159,.002)
        plane.strip('roof.head','trim',0,extent,run-.025,run,-.208,.058,.003)
        plane.strip('roof.hem','roof',0,extent,run-.14,run+.01,.052,.066,.002)
        return
    step=.37 if tile else 1.65
    a,b=(w/2,w/2 if hip else -e,s.ridge),(w/2,d-w/2 if hip else d+e,s.ridge)
    ridge(s,a,b,slope,step)
    if hip:
        for x in (-e,w+e):
            ridge(s,(x,-e,edge),a,slope/hypot(1,1),step)
            ridge(s,(x,d+e,edge),b,slope/hypot(1,1),step)
