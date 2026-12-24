"""NewHouse 771 w3. The covered corners and garage are part of the footprint."""
from collections import defaultdict
from math import dist, ceil, radians, tan, cos, sqrt
from config.carino import check_geometry, walls, ridge_z
from .geometry import Mesh, Sample
from .roof import tube
from .joinery import garage,door


class NewHouse(Sample):
    def __init__(self,model,config,*,detail=True):
        check_geometry(model,config)
        self.model,self.config,self.detail=model,config,detail
        self.meshes=defaultdict(Mesh)
        self.d,self.g=config['dimensions'],model['geometry']
        self.w,self.depth=self.d['width'],self.d['depth']
        self.ground=self.g['groundZ']
        self.segments=walls(model,self.d)
        self.a,self.b=self.segments['entry'][1]
        self.c,self.e=self.segments['patio'][0]
        self.ridge=ridge_z(model,self.d)
        over=config.get('options',{}).get('eave',81)/100
        self.soffit=self.d['wallHeight']-max(.72,over*tan(radians(self.g['pitchDegrees']))+.21)
        self.upper=2.4
        self.build()
        # The oak source grain runs along U. Align it with the upright boards.
        for (name,zone,_),mesh in self.meshes.items():
            if zone in ('entry-door','gables') and config['finishes'][zone]['material']=='wood-oak':
                mesh.uv=[[(v,-u) for u,v in face] for face in mesh.uv]

    def joinery(self,wall,key,l,r,b,t):
        def piece(tag,zone,u,v,z,h,out,back,bev=.003):
            self.rect(wall,key+'.'+tag,zone,u,v,z,h,out,back,bev)
        opts=self.config.get('options',{})
        if key=='gate':
            double=opts.get('gates')=='Dwie pojedyncze'
            template=self.model['defaults']['openings']['gate']
            if double or abs(r-l-template['width'])>1e-6 or abs(t-b-template['height'])>1e-6:
                garage(piece,l,r,b,t,double)
                return
            piece('seal','trim',l,r,b,t,-.2,-.25)
            for i in range(5):
                piece('panel','garage',l+.022,r-.022,b+.009+i*t/5,(i+1)*t/5-.004,-.15,-.202,.006)
            for x in (l,r-.018):
                piece('frame','trim',x,x+.018,b,t,-.118,-.2)
            piece('rubber','trim',l,r,-.12,.025,-.155,-.19)
            return
        if key=='entrance':
            style=opts.get('doorStyle','Projektowe')
            if style!='Projektowe':
                door(piece,l,r,b,t,style=='Z przeszkleniem',self.config['finishes']['entry-door']['material']=='wood-oak')
            else:
                x=l+.4
                piece('glass','glazing',l+.04,x,b+.04,t-.04,-.11,-.121)
                for u in (l,x-.04,r-.04):
                    piece('frame','frames',u,u+.04,b,t,-.075,-.188)
                for z in (b,t-.04):
                    piece('frame','frames',l,r,z,z+.04,-.075,-.188)
                piece('core','trim',x,r-.04,b+.04,t-.04,-.111,-.18)
                pitch=(r-.04-x)/9
                for j in range(9):
                    piece('oak','entry-door',x+j*pitch+.002,x+(j+1)*pitch-.002,b+.043,t-.043,-.078,-.115)
                piece('pull','frames',x+.134,x+.166,.32,min(t-.06,2.1),.035,-.009,.008)
                for z in (.49,1.87):
                    piece('mount','frames',x+.14,x+.16,z,z+.024,0,-.08)
                piece('lock','steel',x+.075,x+.105,.98,1.04,-.068,-.081)
            piece('bell','frames',l-.16,l-.082,1.18,1.33,.056,.021)
            # Raised address digits only where the moving leaves leave enough space.
            gap=l-max((hole[2] for hole in self.holes('entry') if hole[2]<l),default=0)
            if gap>.93:
                for j in range(3):
                    u=l-.84+j*.18
                    if j<2:
                        self.rect(wall,'number','frames',u,u+.143,1.548,1.579,.052,.022,.003)
                        self.panel(wall,'number','frames',[(u+.023,1.35),(u+.06,1.35),(u+.143,1.548),(u+.106,1.548)],.052,.022,.003)
                    else:
                        self.rect(wall,'number','frames',u+.043,u+.077,1.35,1.579,.052,.022,.003)
            return
        super().joinery(wall,key,l,r,b,t)
        if key=='service' and opts.get('doorStyle','Projektowe')=='Projektowe':
            piece('pull','steel',l+.16,l+.186,.8,1.52,-.027,-.116)

    def skin(self,wall,start,end):
        """Keep plank joints aligned along the entire run, including window sills."""
        def fill(x,y,z,h):
            if y-x<1e-6 or h-z<1e-6:return
            if wall in ('gate','garage','return'):
                zone='surround'
            elif (wall=='left' and y<=dist(*self.segments[wall])-1.64) or (wall=='rear' and y<=edge):
                zone='facade'
            else:
                zone='gables'
            boards=zone=='gables' and self.config['finishes'][zone]['material']=='wood-oak'
            self.rect(wall,'shell.'+wall,'trim' if boards else zone,x,y,z,h,0,-.16)
            if boards:
                step=.121
                for j in range(int(x/step),ceil(y/step)):
                    self.rect(wall,'boards.'+wall,zone,max(x,j*step+.003),min(y,(j+1)*step-.003),
                              z,h,.022,0,.002,(.276*j,.323*j))
        cursor=start
        edge=next((hole[2] for hole in self.holes('rear') if hole[0]=='garden'),0)
        cuts=[end-1.64] if wall=='left' else []
        def span(u,v,z,h):
            for cut in cuts:
                if u<cut<v:
                    fill(u,cut,z,h)
                    u=cut
            fill(u,v,z,h)
        for key,l,r,b,t in sorted(self.holes(wall),key=lambda hole:hole[1]):
            span(cursor,l,0,self.upper)
            span(l,r,0,b)
            span(l,r,t,self.upper)
            self.joinery(wall,key,l,r,b,t)
            cursor=r
        span(cursor,end,0,self.upper)
        self.rect(wall,'socle.'+wall,'base',start,end,self.ground,0,-.012,-.16)

    def build(self):
        w,d,a,b,c,e,h=self.w,self.depth,self.a,self.b,self.c,self.e,self.upper
        self.segments['front']=((0,0),(w,0))
        for wall,(p,q) in self.segments.items():
            if wall=='front':continue
            u,v={'return':(-.16,.16),'garage':(.16,0),'side':(0,.16),
                 'suite':(.16,-.16),'left':(.16,.16)}.get(wall,(0,0))
            self.skin(wall,u,dist(p,q)-v)
        box=self.box
        box('ceiling','facade',0,w,0,d,h,self.soffit,.006)
        box('floor','wood',.16,w-.16,b+.16,e-.16,-.12,0)
        box('bedroom.floor','wood',c+.16,w-.16,e-.16,d-.16,-.12,0)
        box('garage.floor','paving',a+.16,w-.16,.16,b+.16,-.14,0)
        box('partition','facade',a,a+.16,b+.16,6.8,0,h)
        box('partition','facade',a,w-.16,6.68,6.8,0,h)
        box('partition','facade',c,c+.16,7,e-.16,0,h)
        for y,zone in ((0,'facade'),(d-.44,'surround')):
            box('pier',zone,0,.44,y,y+.44,-.055,h,.005)
            box('pier.cap','trim',.004,.436,y+.004,y+.436,h-.018,h+.005)
        # Flush stone terraces, step returns and a shallow ramp into the garage.
        for j in range(2):
            z=-.047-.133*j
            for x0,x1,y0,y1 in [(-.29-.31*j,a,-.31-.33*j,b),(-.32-.33*j,c+.65,e,d+.99+.34*j)]:
                box('slab','paving',x0+.025,x1-.025,y0+.025,y1-.025,self.ground,z-.059,.005)
                box('terrace.nosing' if y0>0 else 'nosing','paving',x0,x1,y0,y1,z-.059,z,.006)
                box('recess','trim',x0+.022,x1-.022,y0+.022,y1-.022,z-.075,z-.059)
        box('service.step','paving',w,w+.8,6.8,d-.12,self.ground,-.12,.006)
        pts=[(a,-5,self.ground+.014),(w,-5,self.ground+.014),(w,.18,-.012),(a,.18,-.012)]
        self.meshes['ramp','paving',0].solid([(x,y,self.ground-.03) for x,y,z in pts],pts,[(x,y) for x,y,z in pts])
        for i in range(1,7):
            x=a+i*(w-a)/7
            line=[(u,y,self.ground+.016+.294*(y+5)/5.18) for u,y in [(x,-5),(x+.012,-5),(x+.012,-.01),(x,-.01)]]
            self.meshes['ramp.joints','trim',0].solid([(u,y,z-.01) for u,y,z in line],line,[(0,0),(.012,0),(.012,5),(0,5)])
        if self.g.get('shape','Kopertowy')=='Kopertowy':self.hip()

    def hip(self):
        w,d=self.w,self.depth
        slope=tan(radians(self.g['pitchDegrees']))
        opts=self.config.get('options',{})
        over=opts.get('eave',81)/100
        run=w/2+over
        edge=self.ridge-.118-run*slope
        tile=self.config['finishes']['roof']['material']=='tile-flat'
        self.box('soffit','trim',-over,w+over,-over,d+over,self.soffit,edge-.065,.004)
        # Each local roof plane rises along +v. Clip rows and standing seams at both hips.
        for i,(x,y,ux,uy,size) in enumerate([(-over,-over,1,0,w),(w+over,-over,0,1,d),
                    (w+over,d+over,-1,0,w),(-over,d+over,0,-1,d)]):
            length=size+2*over
            def point(u,v,z):
                return (x+u*ux-v*uy,y+u*uy+v*ux,edge+slope*v+z)
            def strip(name,zone,u0,u1,v0,v1,lo,hi,bevel=0,shift=0):
                p=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]
                for distance in (lambda u,v:u-v,lambda u,v:length-u-v):
                    out=[]
                    for a,b in zip(p,p[1:]+p[:1]):
                        l,r=distance(*a),distance(*b)
                        if l>=-1e-8:out.append(a)
                        if l*r<0 and min(abs(l),abs(r))>1e-8:
                            out.append(tuple(k+(j-k)*l/(l-r) for k,j in zip(a,b)))
                    p=out
                if len(p)<3:return
                def plane(z):return [point(u,v,z) for u,v in p]
                self.meshes[name,zone,bevel].solid(plane(lo),plane(hi),[(u+shift,v*sqrt(1+slope*slope)) for u,v in p])
            strip('sarking','trim',0,length,0,run,-.124,-.002)
            strip('gutter','trim',-.08,length+.08,-.104,-.001,-.127,.052,.007)
            if tile:
                n=ceil(run/.303)
                for j in range(n):
                    v0,v1=run*j/n,run*(j+1)/n
                    step=.337 if self.detail else length
                    for k in range(ceil(length/step)):
                        strip('roof.tiles','roof',step*k,min(length,step*(k+1)-.003),v0,v1-.009,-.007,.034,.002,j*.375)
                    strip('roof.lip','roof',0,length,v0,v0+.029,.033,.048,.002)
            else:
                strip('roof.panels','roof',0,length,0,run,-.008,.011)
                for k in range(1,ceil(length/.51)):
                    u=k*.51
                    strip('roof.seams','roof',u-.014,u+.014,0,run,.01,.057,.003)
            # Raised capping along the leading hip. Local width is perpendicular to the diagonal.
            pts=[point(t+q,t-q,z) for t,q,z in [(0,-.071,.078),(run,-.071,.078),(run,.071,.078),(0,.071,.078)]]
            pts.reverse()
            self.meshes['hip.cap','roof',.014].solid([(a,b,c-.114) for a,b,c in pts],pts,[(0,0),(run,0),(run,.2),(0,.2)])
            for j in range(opts.get('lights',1) if i==3 else 0):
                u=d*opts.get('lightPosition',52)/100+over+[0,-1.5,1.5][j]
                strip('rooflight.frame','frames',u-.54,u+.54,run*.43,run*.57,.01,.14,.006)
                strip('rooflight.pane','glazing',u-.49,u+.49,run*.44,run*.56,.141,.161,.003)
                strip('rooflight.well','trim',u-.49,u+.49,run*.44,run*.56,.139,.141)
        self.box('ridge','roof',w/2-.109,w/2+.109,w/2-.04,d-w/2+.04,self.ridge-.147,self.ridge,.018)
        for x,y,top in [(w*.365,d*.393,self.ridge+.025),(w*.739,d*.51,self.ridge-.84)]:
            self.box('chimney','trim',x-.34,x+.34,y-.37,y+.37,edge+.3,top,.005)
            self.box('cap','frames',x-.38,x+.38,y-.41,y+.41,top,top+.055,.009)
            for u in (-.323,0,.323):
                self.box('chimney.band','frames',x+u-.012,x+u+.012,y-.39,y+.39,top-1.7,top,.002)
            tube(self,'flue.vent','trim',[(x,y,top),(x,y,top+.28)],.116)
            for k in range(5):
                z=top+.17+k*.031
                tube(self,'flue.cap','trim',[(x,y,z),(x,y,z+.016)],.145)
        for x,y,side in [(0,.25,-1),(0,d-.21,-1),(w,.37,1),(w,6.64,1),(w,d-.2,1)]:
            pipe=x+side*.083
            tube(self,'pipe','trim',[(pipe,y,self.ground),(pipe,y,self.soffit-.39),
                (pipe+side*.06,y,self.soffit-.32),(x+side*(over+.044),y,self.soffit-.052),(x+side*(over+.044),y,edge-.08)],.052)
            for z in (.25,2.21):
                tube(self,'pipe.band','frames',[(pipe,y,z),(pipe,y,z+.039)],.061)
