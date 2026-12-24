"""Carino with covered garden terrace. Coordinates and UV lengths in metres, Z up."""
from math import sin, dist, ceil, tan, radians
from .roof import build_roof
from .terrace import garden_side
from .joinery import door
from collections import defaultdict
from config.carino import walls, ridge_z, floor_z, check_geometry


class Mesh:
    def __init__(self):
        self.vertices, self.faces, self.uv = [], [], []

    def solid(self, bottom, top, uv):
        n = len(bottom)
        start = len(self.vertices)
        self.vertices.extend(bottom + top)
        for indices in [list(reversed(range(n))), list(range(n, 2*n))]:
            self.faces.append(tuple(start+i for i in indices))
            self.uv.append([uv[i % n] for i in indices])
        depth = dist(top[0],bottom[0])
        for i in range(n):
            j = (i+1) % n
            length = dist(bottom[i], bottom[j])
            self.faces.append(tuple(start+k for k in (i,j,j+n,i+n)))
            if abs(bottom[i][2]-bottom[j][2]) > .99*length:
                self.uv.append([(k[0]+k[1],k[2]) for k in (bottom[i],bottom[j],top[j],top[i])])
            else:
                self.uv.append([(0,0),(length,0),(length,depth),(0,depth)])


class Sample:
    def __init__(self, model, config, *, detail=True):
        self.detail = detail
        check_geometry(model, config)
        self.meshes = defaultdict(Mesh)
        self.config = config
        self.model = model
        self.g = model['geometry']
        self.d = config['dimensions']
        self.w, self.depth = self.d['width'], self.d['depth']
        self.ridge = ridge_z(model, self.d)
        self.segments = walls(model,self.d)
        self.a = self.segments['front'][1][0]
        self.b = self.g['porchDepth']
        self.ground = self.g['groundZ']
        self.upper = self.g['atticFloorZ']
        self.soffit = self.d['wallHeight']-.235
        self.slope=tan(radians(self.g['pitchDegrees']))
        if self.g.get('shape','Dwuspadowy')!='Dwuspadowy':
            self.soffit+=1.65
            self.slope=0
        self.build()

    def panel(self, wall, name, zone, points, outside, inside, bevel=0, shift=(0,0)):
        # Points are CCW in (distance along wall, height). Extrusion goes outwards.
        def plane(t):
            return [self.along(wall,u,z,t) for u,z in points]
        if self.model['modelId']=='carino' and zone in ('base','facade') and name.startswith(('wall.', 'socle.')):
            perimeter={'front':0, 'entry':self.a,'return':self.a+self.b,
                       'right':self.w+self.b,'left':-self.depth,'rear':self.w+self.depth}
            shift=(perimeter[wall],0)
        uv = [(u+shift[0],z+shift[1]) for u,z in points]
        self.meshes[name,zone,bevel].solid(plane(inside),plane(outside),uv)

    def rect(self,wall,name,zone,u,v,z,h,out=0,back=-.24,bevel=0,shift=(0,0)):
        if v-u > 1e-6 and h-z > 1e-6:
            self.panel(wall,name,zone,[(u,z),(v,z),(v,h),(u,h)],out,back,bevel,shift)

    def box(self,name,zone,x0,x1,y0,y1,z0,z1,bevel=0):
        self.rect('front',name,zone,x0,x1,z0,z1,-y0,-y1,bevel)

    def holes(self,wall):
        for key,o in self.config['openings'].items():
            if o['wall']==wall:
                low = floor_z(self.model,wall)+o['sill']
                yield key,o['offset']-o['width']/2,o['offset']+o['width']/2,low,low+o['height']

    def wall(self,wall,length,top,start=0,thickness=.24):
        cursor = start
        for key,l,r,b,t in sorted(self.holes(wall),key=lambda a:a[1]):
            for x,y,z,h in [(cursor,l,0,top),(l,r,0,b),(l,r,t,top)]:
                self.rect(wall,'wall.'+wall,'facade',x,y,z,h,0,-thickness)
            cursor = r
            self.joinery(wall,key,l,r,b,t)
        self.rect(wall,'wall.'+wall,'facade',cursor,length,0,top,0,-thickness)
        self.rect(wall,'socle.'+wall,'base',start,length,self.ground,0,-.013,-thickness)
        self.rect(wall,'flashing.'+wall,'trim',start,length,-.016,0,.002,-.04,.002)

    def joinery(self,wall,key,l,r,b,t):
        def piece(tag,zone,u,v,z,h,front,back,bev=.003):
            self.rect(wall,key+'.'+tag,zone,u,v,z,h,front,back,bev)
        def ring(tag,zone,margin,width,out,back):
            x,y,z,h = l+margin,r-margin,b+margin,t-margin
            for u,v,low,high in [(x,x+width,z,h),(y-width,y,z,h),
                                 (x+width,y-width,z,z+width),(x+width,y-width,h-width,h)]:
                piece(tag,zone,u,v,low,high,out,back,min(.002,width/4))
        opening=self.config['openings'][key]
        style=self.config.get('options',{}).get('doorStyle','Projektowe')
        if opening['kind']=='door' and style!='Projektowe':
            door(piece,l,r,b,t,style=='Z przeszkleniem',self.config['finishes']['entry-door']['material']=='wood-oak')
            return
        # Corner casements meet at the 160 mm return, with no overlapping jambs.
        frame_depth=.19
        if key=='corner':
            frame_depth=min(frame_depth,l)
        elif key=='kitchen-side':
            frame_depth=min(frame_depth,dist(*self.segments[wall])-r)
        ring('frame','frames',0,.061,-.085,-frame_depth)
        ring('seal','trim',.061,.012,-.093,-.159)
        if self.detail:
            ring('stop','frames',.048,.013,-.080,-.093)
            ring('weatherstrip','trim',.001,.007,-.082,-.095)
        if opening['kind']=='door' and key!='service':
            x = r-.245
            for u,v in [(l+.073,x),(x+.11,r-.073)]:
                piece('leaf','entry-door',u,v,b+.073,t-.073,-.098,-.175)
            piece('glass','glazing',x,x+.11,b+.073,t-.073,-.116,-.122)
            for u in (x,x+.10):
                piece('trim','trim',u,u+.01,b+.073,t-.073,-.097,-.172)
            for j in range(1,7):
                piece('groove','trim',l+.075,x,.08+j*.28,.084+j*.28,-.097,-.099,.0006)
            for z in (.71,1.52):
                piece('mount','steel',l+.155,l+.19,z,z+.034,-.025,-.104)
            piece('pull','steel',l+.155,l+.19,.58,1.7,-.004,-.034,.009)
            piece('threshold','frames',l,r,0,.023,.035,-.15)
            piece('escutcheon','steel',l+.141,l+.203,.945,1.05,-.083,-.10,.009)
            piece('cylinder','trim',l+.158,l+.186,.966,1.012,-.079,-.084,.005)
            piece('lock','steel',l+.166,l+.179,.981,1.007,-.077,-.08,.001)
            for h in (.28,1.05,1.82):
                piece('hinge','steel',r-.082,r-.057,h,h+.11,-.081,-.109,.011)
            if self.detail:
                for i in range(4):
                    piece('tread','steel',l+.06,r-.06,.023,.025,.02-.017*i,.015-.017*i,.0007)
        else:
            ring('sash','frames',.073,.04,-.101,-.184)
            ring('gasket','trim',.113,.009,-.109,-.13)
            piece('glass','glazing',l+.122,r-.122,b+.122,t-.122,-.117,-.123,.001)
            piece('innerpane','glazing',l+.122,r-.122,b+.122,t-.122,-.148,-.154,.001)
            piece('sill','frames',l-.032,r+.032,b-.027,b+.005,.066,-.119)
            piece('drip','frames',l-.032,r+.032,b-.047,b,.067,.058)
            if self.detail:
                ring('bead','frames',.112,.005,-.098,-.111)
                ring('spacer','steel',.122,.006,-.124,-.147)
                for u in (l+.16,r-.20):
                    piece('weep','trim',u,u+.04,b+.026,b+.034,-.083,-.086,.001)
                for u in (l-.031,r+.018):
                    piece('sill.end','frames',u,u+.013,b-.024,b+.018,.069,-.09,.002)
            if key in ('terrace','living','suite','corner','study','bedroom'):
                mid=(l+r)/2
                piece('mullion','frames',mid-.054,mid+.054,b+.073,t-.073,-.09,-.18,.004)
                piece('pull','steel',mid-.025,mid-.005,b+(t-b)*.4,b+(t-b)*.56,-.048,-.086)
            if wall.endswith('-gable'):
                width=min(.056,(self.soffit+min(l,self.w-r)*self.slope-t)*.45)
                for side in (l-width,r):
                    piece('reveal','wood',side,side+width,b,t,.058,-.003,.003)
                piece('head','wood',l-width,r+width,t,t+width,.058,-.003,.003)
            if wall=='front-gable' and self.config['openings'][key]['kind']=='balcony' and not (key=='loft' and self.config.get('options',{}).get('balconyDepth')):
                for z in range(6):
                    piece('rail','steel',l-.07,r+.07,b+.14+z*.153,b+.16+z*.153,.137,.115,.008)
                for x in (l-.05,r+.05):
                    piece('rail','steel',x-.015,x+.015,b+.1,b+.93,.118,.095)
                    for level in (.15,.9):
                        piece('rail.fix','steel',x-.018,x+.018,b+level,b+level+.03,.115,.016)
            if key=='utility':
                for j in range(5):
                    piece('blind','linen',l+.01,r-.01,t-.14-j*.049,t-.127-j*.049,-.27,-.32,.004)
            if key in ('living','suite','study','bedroom','garden','kitchen','dining','loft','terrace','balcony-left','balcony-right'):
                # Folded textile on the room side, always following the opening.
                width=.15 if wall=='rear-gable' else .36 if key=='loft' else .48
                for start in (max(.245,l-.04),r-width+.04):
                    count=44 if self.detail else 18
                    for j in range(count):
                        u=start+width*j/count
                        v=start+width*(j+1)/count
                        def fold(i):
                            return -.365+.032*sin(10*3.141593*i/count)
                        a,c=fold(j),fold(j+1)
                        self.meshes[key+'.linen','linen',0].solid(
                            [self.along(wall,k,z,w-.003) for k,z,w in ((u,b,a),(v,b,c),(v,t,c),(u,t,a))],
                            [self.along(wall,k,z,w) for k,z,w in ((u,b,a),(v,b,c),(v,t,c),(u,t,a))],
                            [(u,b),(v,b),(v,t),(u,t)])

    def along(self,wall,u,z,offset):
        (x,y),(xx,yy)=self.segments[wall]
        length=dist((x,y),(xx,yy))
        dx,dy=(xx-x)/length,(yy-y)/length
        return (x+dx*u+dy*offset,y+dy*u-dx*offset,z)

    def gable(self,wall):
        holes=sorted(self.holes(wall),key=lambda a:a[1])
        b=self.upper
        spans=[]
        last=0
        for key,l,r,low,high in holes:
            self.joinery(wall,key,l,r,low,high)
            spans.append((last,l))
            last=r
        spans.append((last,self.w))
        # Intersect each course with both roof planes and the opening.
        w = self.w
        peak = self.soffit+w/2*self.slope
        wood = self.config['finishes']['gables']['material']=='wood-oak'
        def band(z,h,x,y,zone,front,back,j):
            # Clip polygon against x >= z-soffit and x <= w-(z-soffit).
            p = [(x,z),(y,z),(y,h),(x,h)]
            for side in (1,-1):
                def clearance(pt):
                    return (pt[0] if side==1 else w-pt[0])*self.slope+self.soffit-pt[1]
                clipped=[]
                for a,c in zip(p,p[1:]+p[:1]):
                    da,dc = clearance(a),clearance(c)
                    if da>=0:
                        clipped.append(a)
                    if da*dc<0:
                        clipped.append(tuple(v+(u-v)*da/(da-dc) for v,u in zip(a,c)))
                p=clipped
            if len(p)>=3:
                self.panel(wall,('gable.' if wall=='front-gable' else 'rear-gable.')+zone,zone,p,front,back,
                           .002 if zone=='gables' and wood else 0,(j*.343,j*.131))
        courses=[(b,peak,spans)]
        for _,l,r,low,high in holes:
            courses.extend([(b,low,[(l,r)]),(high,peak,[(l,r)])])
        for low,high,intervals in courses:
            if high<=low:continue
            for x,y in intervals:
                if not wood:
                    band(low,high,x,y,'gables',.02,-.24,0)
                    continue
                band(low,high,x,y,'trim',0,-.24,0)
                for j in range(ceil((peak-b)/.143)):
                    z = b+j*.143
                    a,c=max(low,z+.006),min(high,z+.143)
                    if c-a>.001:
                        band(a,c,x,y,'gables',.024,0,j)

    def build(self):
        w,d,a,b,z = self.w,self.depth,self.a,self.b,self.soffit
        # Butt joints, including the re-entrant corner behind the door.
        front_depth=.24
        return_depth=.24
        self.wall('front',a,self.upper,thickness=front_depth)
        self.wall('entry',b,2.34,start=front_depth)
        self.wall('return',w-a,2.34,start=-.24,thickness=return_depth)
        self.wall('right',d-b-.24,z,start=return_depth)
        self.wall('left',d-front_depth,z,start=.24)
        self.wall('rear',w,self.upper)
        self.box('upper.left','facade',0,.24,0,front_depth,self.upper,z)
        self.box('upper.right.corner','facade',w-.24,w,b,b+return_depth,2.34,z)
        spans=sorted(self.holes('right'),key=lambda hole:hole[1])
        for j in range(10 if len(spans)>1 else 0):
            self.rect('right','inlay','wood',spans[0][2],spans[1][1],.835+j*.15,.981+j*.15,
                      .021,-.002,.002,(j*.31,j*.22))
        # The flue is a fixed roof detail, independent of the window offsets.
        x,y=w/2+.94,d*.60
        top=self.ridge+.04
        if not self.slope:
            angle=tan(radians(self.g['pitchDegrees']))
            run=w-x if self.g['shape']=='Kopertowy' else x
            top=z+.235+run*angle+.84
        self.box('chimney','base',x-.195,x+.195,y-.238,y+.238,z+(.64 if self.slope else 0),top,.008)
        self.box('cap','paving',x-.238,x+.238,y-.286,y+.286,top,top+.09,.009)
        for offset in (-.115,.115):
            self.box('vent','trim',x-.197,x+.197,y+offset-.09,y+offset+.09,top-.108,top-.036,.003)
        self.box('beam','wood',w/2-1.33,w/2+1.33,-.57,-.44,self.ridge-1.55,self.ridge-1.41,.006)
        self.box('lintel','facade',a,w,0,b,2.34,self.upper)
        # Back face turns into the recessed wall at the door.
        lintel=self.meshes['lintel','facade',0]
        lintel.uv[0]=[(u+b,v) for u,v in lintel.uv[0]]
        self.box('upper.right','facade',w-.24,w,0,b,self.upper,z)
        self.box('column','base',w-.52,w,0,.52,-.04,2.34,.005)
        self.box('column.cap','trim',w-.518,w-.002,.002,.518,2.327,2.345,.002)
        self.box('bell','trim',a-.205,a-.115,-.026,0,1.26,1.428,.009)
        self.box('bell.button','steel',a-.178,a-.142,-.032,-.025,1.295,1.331,.012)
        for j in range(3):
            left,right,front=a-.14-.27*j,w+.23+.27*j,-.24-.31*j
            h=-.024-j*.155
            self.box('steps','paving',left+.018,right-.018,front+.018,b,self.ground,h-.04,.004)
            self.box('steps.nosing','paving',left,right,front,b,h-.04,h,.004)
            self.box('steps.shadow','trim',left+.016,right-.016,front+.016,b,h-.048,h-.041,.001)
        self.box('floor','wood',.24,w-.24,b+.24,d,-.12,0)
        self.box('hall.floor','wood',.24,a-.24,.24,b+.24,-.12,0)
        self.box('loft.floor','wood',.24,w-.24,.24,d,2.67,self.upper)
        self.gable('front-gable')
        self.gable('rear-gable')
        garden_side(self)
        if self.slope:build_roof(self)


def make_sample(model,config,*,detail=True):
    from config.options import effective_model
    from .features import customize
    model=effective_model(model,config)
    if model['modelId']=='newhouse':
        from .newhouse import NewHouse
        s=NewHouse(model,config,detail=detail)
    else:s=Sample(model,config,detail=detail)
    customize(s)
    return s
