"""Roof local axes: metres down the slope, metres along the ridge."""
from math import ceil, sqrt, cos, sin, pi, dist


def exclude(rect, hole):
    """Split a rectangle around an aperture without overlapping the surrounding strips."""
    a,b,c,d=rect
    l,r,x,y=hole
    l,r,x,y=max(l,a),min(r,b),max(x,c),min(y,d)
    if l>=r or x>=y:
        yield rect
    else:
        for i,j,k,m in [(a,l,c,d),(r,b,c,d),(l,r,c,x),(l,r,y,d)]:
            if j-i>1e-6 and m-k>1e-6:
                yield i,j,k,m


def tube(sample,name,zone,path,radius,segments=16):
    """Sweep a circular pipe along a polyline in a vertical XZ plane."""
    mesh=sample.meshes[name,zone,0]
    offset=len(mesh.vertices)
    v=0
    for j,(x,y,z) in enumerate(path):
        a,b=path[max(0,j-1)],path[min(len(path)-1,j+1)]
        tx,tz=(b[0]-a[0])/dist(a,b),(b[2]-a[2])/dist(a,b)
        length=dist(path[j-1],path[j]) if j else 0
        for i in range(segments):
            theta=2*pi*i/segments
            mesh.vertices.append((x-tz*radius*sin(theta),y+radius*cos(theta),z+tx*radius*sin(theta)))
            if j:
                k=offset+(j-1)*segments+i
                p=k+1 if i+1<segments else k-segments+1
                mesh.faces.append((k,p,p+segments,k+segments))
                u=2*pi*radius/segments
                mesh.uv.append([(i*u,v),((i+1)*u,v),((i+1)*u,v+length),(i*u,v+length)])
        v+=length
    for j,order in [(0,range(segments-1,-1,-1)),(len(path)-1,range(segments))]:
        mesh.faces.append(tuple(offset+j*segments+i for i in order))
        mesh.uv.append([(radius*cos(2*pi*i/segments),radius*sin(2*pi*i/segments)) for i in order])


def drainage(s,front,end):
    over=s.config.get('options',{}).get('eave',63)/100
    z=s.d['wallHeight']-over*s.slope-.046
    for side in (-1,1):
        x=(0 if side<0 else s.w)+side*(over+.005)
        def arc(r):
            return [(x+r*cos(pi*i/20),z-r*sin(pi*i/20)) for i in range(21)]
        def profile(tag,y0,y1,outer,inner):
            pts=arc(outer)+list(reversed(arc(inner))) if inner else arc(outer)
            # Clockwise in XZ gives an outward normal along +Y at the far cap.
            s.meshes[tag,'trim',0].solid([(a,y0,c) for a,c in pts],[(a,y1,c) for a,c in pts],pts)
        profile('gutter',front,end,.075,.071)
        for y in (front,end):
            profile('gutter.end',y-.004,y+.004,.078,0)
        for j in range(ceil((end-front)/.67)):
            y=front+.09+j*.67
            if y+.025<end:
                profile('gutter.bracket',y,y+.025,.082,.075)
        for y in ([s.b+.22,s.depth-.24] if side==1 else [.33,s.depth-.24]):
            wall=s.w if side==1 else 0
            u=wall+side*.073
            path=[(x,y,z-.045),(x,y,z-.145),(x-side*.024,y,z-.19),
                  (u+side*.035,y,z-.49),(u,y,z-.54),(u,y,s.ground)]
            tube(s,'pipe','trim',path,.046)
            for h in (.18,1.84,z-.61):
                tube(s,'pipe.clamp','frames',[(u,y,h),(u,y,h+.028)],.053)
                s.box('pipe.anchor','trim',min(wall,u),max(wall,u),y-.014,y+.014,h,h+.028)
            tube(s,'pipe.outlet','trim',[(x,y,z-.03),(x,y,z-.122)],.059)


def build_roof(s):
    front,end=-.70,s.depth+2.08
    opts=s.config.get('options',{})
    co=1/sqrt(1+s.slope**2)
    length=(s.w/2+opts.get('eave',63)/100)/co
    metal=s.config['finishes']['roof']['material']=='metal-seam'
    # Rooflight and chimney centres track the building. Their dimensions remain fixed.
    y=s.depth*opts.get('lightPosition',52)/100
    a,b,c,d=length-.59-2.06,length+.59-2.06,y-.39,y+.39
    lights=[(a,b,c+dy,d+dy) for dy in [0,-1.3,1.3][:opts.get('lights',1)]]
    apertures=list(lights)
    if opts.get('dormer'):
        # Cut only inside the cheeks. t measures distance down the inclined deck.
        outer=s.w/2-.33
        apertures.append(((outer-1.23/s.slope)/co,(outer-.12)/co,.87,2.09))
    for side in (-1,1):
        def point(t,y,n):
            return (s.w/2+side*(t+n*s.slope)*co,y,s.ridge+(n-t*s.slope)*co)

        def strip(name,zone,u,v,y0,y1,base,top,bevel=0,fall=0,cut=True):
            rect=(u,v,y0,y1)
            parts=[rect]
            if cut and side>0:
                for hole in apertures:parts=[p for r in parts for p in exclude(r,hole)]
            for i,j,k,m in parts:
                coords=[(j,k),(i,k),(i,m),(j,m)]
                if side>0:
                    coords.reverse()
                def plane(n):
                    # Mitre the supporting layers at the ridge. Without this cut the
                    # underside of one deck would poke through the opposite roof skin.
                    def vertex(t,y):
                        height=n+fall*(t-u)/(v-u)
                        if t==0 and name in ('roof.deck','roof.membrane','roof.soffit','roof.fascia'):
                            return point(-height*s.slope,y,height)
                        return point(t,y,height)
                    return [vertex(t,y) for t,y in coords]
                uv=[(side*y,-t) for t,y in coords]
                if name in ('roof.tiles','roof.edging'):
                    # RoofingTiles015A is an atlas of 11 x 13 tiles. Its first joint
                    # falls at (14,113) px in the 4096 image, not at the image origin.
                    cell_u,cell_v=2.9/11,2.9/13
                    row=round((length-v)/pitch)
                    col=round((y0-front)/cell_u)
                    def texcoord(t,y):
                        x=y-front
                        if s.detail:
                            x=col*cell_u+.010+.93*(y-y0)
                        return (.010+x, -.080+cell_v*(row+.045+.91*(v-t)/pitch))
                    uv=[texcoord(t,y) for t,y in coords]
                s.meshes[name,zone,bevel].solid(plane(base),plane(top),uv)

        strip('roof.deck','wood',0,length,front,end,-.235*co,-.054)
        strip('roof.membrane','trim',0,length,front,end,-.054,-.032)
        strip('roof.fascia','wood',0,length,front-.038,front,-.19,-.008,.004)
        strip('roof.verge','trim',0,length,front-.054,front-.038,-.049,.016,.002)
        strip('roof.eave','wood',length-.09,length,front,end,-.216,-.025,.004)
        # Recessed soffit boards, grain along Y.
        for j in range(ceil((length-.18)/.14)):
            u=.183+j*.14
            if u>=length:
                break
            strip('roof.soffit','wood',u,min(u+.136,length),front,0,-.183,-.166,.0015)
        strip('roof.fascia','wood',0,length,end,end+.038,-.19,-.008,.004)
        strip('roof.verge','trim',0,length,end+.038,end+.054,-.049,.016,.002)
        for j in range(ceil((length-.18)/.14)):
            u=.183+j*.14
            if u<length:
                strip('roof.soffit','wood',u,min(u+.136,length),s.depth,end,-.183,-.166,.0015)
        for a,b,c,d in lights if side>0 else []:
            for tag,zone,low,high,pad,width in [
                ('apron','trim',.011,.023,.114,.117),('frame','frames',-.17,.078,.002,.058),
                ('seal','trim',.024,.059,-.056,.016)]:
                x0,x1,y0,y1=a-pad,b+pad,c-pad,d+pad
                for rect in ((x0,x0+width,y0,y1),(x1-width,x1,y0,y1),
                             (x0+width,x1-width,y0,y0+width),(x0+width,x1-width,y1-width,y1)):
                    strip('rooflight.'+tag,zone,*rect,low,high,.002,cut=False)
            strip('rooflight.pane','glazing',a+.07,b-.07,c+.07,d-.07,.047,.053,.001,cut=False)
            strip('rooflight.sill','frames',b-.02,b+.09,c-.012,d+.012,.056,.075,.004,cut=False)
        if side>0:
            # Lead flashing wraps around the foot of the chimney.
            flue=s.depth*.60
            strip('flue.apron','trim',.79,1.86,flue-.38,flue+.38,.012,.034,.004)
            tube(s,'flue.small','trim',[(s.w/2+1.09,flue-1.42,s.ridge-1.24),
                                       (s.w/2+1.09,flue-1.42,s.ridge-.68)],.083)
            tube(s,'flue.hat','frames',[(s.w/2+1.09,flue-1.42,s.ridge-.70),
                                        (s.w/2+1.09,flue-1.42,s.ridge-.65)],.115)
        if metal:
            strip('roof.panels','roof',0,length,front,end,-.032,-.023)
            for j in range(ceil((end-front)/.5)):
                k=front+.25+j*.5
                if k+.01<end:
                    strip('roof.seams','roof',0,length,k-.006,k+.006,-.023,.002,.002)
                    strip('roof.fold','roof',0,length,k-.009,k+.009,-.003,.003,.001)
        else:
            pitch=.343
            for j in range(ceil(length/pitch)):
                v=length-j*pitch
                u=max(0,v-pitch-.018)
                if s.detail:
                    # Small, constant lateral joint. Trim edge tiles instead of stretching them.
                    tile_width=2.90/11
                    for k in range(ceil((end-front)/tile_width)):
                        l=front+k*tile_width
                        r=min(l+tile_width-.003,end)
                        if r-l>.001:
                            strip('roof.tiles','roof',u,v,l,r,-.032,-.013,.002,.023)
                else:
                    strip('roof.tiles','roof',u,v,front,end,-.032,-.013,.002,.023)
                strip('roof.edging','roof',u,v,front-.062,front-.054,-.073,-.005,.002,.023)
                strip('roof.edging','roof',u,v,end+.054,end+.062,-.073,-.005,.002,.023)
        strip('roof.ridge','trim',-.018,.12,front-.065,end,.012,.032,.004)
    s.box('ridge','trim',s.w/2-.046,s.w/2+.046,front-.07,end,s.ridge-.048,s.ridge+.045,.018)
    drainage(s,front,end)
