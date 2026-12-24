"""Garden elevation in local rear-wall coordinates, measured from the right wall."""
from math import hypot
from .roof import tube


def garden_side(s):
    w,d,h=s.w,s.depth,s.upper
    # The upper deck sits on two stone piers. Top boards and nosings follow the width.
    for j in range(3):
        x=.12+j*.315
        z=-.047-j*.15
        s.box('patio.riser','paving',-x,w+x,d,d+2.42+.32*j,s.ground,z-.042,.004)
        s.box('patio.tread','paving',-x-.02,w+x+.02,d,d+2.44+.32*j,z-.042,z,.005)
    for x in (.26,w-.26):
        s.box('patio.pier','base',x-.255,x+.255,d+1.51,d+2.02,-.047,h-.313,.007)
        s.box('patio.cap','base',x-.26,x+.26,d+1.505,d+2.025,h-.313,h-.28,.004)
    s.box('balcony.beam','wood',.025,w-.025,d+1.54,d+1.99,h-.28,h-.104,.006)
    for j in range(13):
        x=.11+(w-.22)*j/12
        s.box('balcony.joist','wood',x-.057,x+.057,d,d+2.03,h-.194,h-.074,.004)
    for j in range(14):
        y=d+.01+.146*j
        s.box('balcony.deck','wood',.04,w-.04,y,y+.142,h-.074,h-.032,.002)
    s.box('balcony.edge','wood',.04,w-.04,d+2.03,d+2.064,h-.208,h-.074,.004)
    # Inclined braces are extruded in the railing plane, with the two diagonals offset in depth.
    def fence(front,origin,length,panels):
        x,y=origin
        style=s.config.get('options',{}).get('rail','Drewniana')
        def xyz(u,z,q):
            return (x+u,y-q,z) if front else (x+q,y+u,z)
        def beam(a,b,c,e,width,offset,depth,name):
            length=hypot(c-a,e-b)
            dx,dz=(e-b)*width/(2*length),(a-c)*width/(2*length)
            outline=[(a+dx,b+dz),(c+dx,e+dz),(c-dx,e-dz),(a-dx,b-dz)]
            def plane(q):
                return [xyz(u,z,q) for u,z in outline]
            uv=[(0,0),(length,0),(length,width),(0,width)]
            zone='glazing' if name=='glass' else 'wood' if style=='Drewniana' else 'rail'
            s.meshes['balcony.'+name,zone,.002].solid(plane(offset-depth/2),plane(offset+depth/2),uv)
        pitch=length/panels
        for j in range(panels+1):
            u=j*pitch
            if front or j==0:
                beam(u,h-.032,u,h+.975,.105,0,.105,'post')
            if j<panels:
                if style=='Szklana':
                    beam(u+.058,h+.55,u+pitch-.058,h+.55,.84,0,.014,'glass')
                elif style=='Pozioma':
                    for k in range(1,8):
                        beam(u,h+.08+.112*k,u+pitch,h+.08+.112*k,.021,0,.018,'bar')
                elif style=='Pionowa':
                    for k in range(1,10):
                        a=u+pitch*k/10
                        beam(a,h+.08,a,h+.98,.027,0,.023,'bar')
                else:
                  for k in (0,1):
                    beam(u+.04,h+.105+k*.83,u+pitch-.04,h+.935-k*.83,.055,.022 if k else -.022,.042,'cross')
        beam(0,h+.075,length,h+.075,.078,0,.09,'lower')
        beam(-.06,h+1.018,length+.06,h+1.018,.086,0,.13,'handrail')
    depth=s.config.get('options',{}).get('balconyDepth',0)/100
    if depth:
        opening=s.config['openings']['loft']
        left=opening['offset']-opening['width']/2
        right=left+opening['width']
        a,b=max(.16,left-.48),min(w-.16,right+.48)
        s.box('front.deck','wood',a,b,-depth-.13,0,h-.19,h-.028,.006)
        fence(True,(a+.08,-depth),b-a-.16,3)
        for x in (a+.08,b-.08):fence(False,(x,-depth),depth,1)
    edge=max(.455,(h+1.075-s.soffit)/max(.4,s.slope))
    fence(True,(edge,d+1.973),w-2*edge,5)
    for x in (edge,w-edge):
        fence(False,(x,d+.062),1.911,2)
    if s.slope:s.box('balcony.collar','wood',w/2-1.32,w/2+1.32,d+1.71,d+1.85,s.ridge-1.55,s.ridge-1.41,.006)

    # Fireplace, a recessed hearth and a wood stack. Keep the chimney clear of the movable doors.
    limit=w-s.g['rearChimneyStart']
    x=limit-.54
    def stone(tag,l,r,y0,y1,z0,z1,zone='base',bevel=.004):
        s.rect('rear','hearth.'+tag,zone,w-x-r,w-x-l,z0,z1,y1,y0,bevel)
    stone('foot',-.54,.54,0,.58,-.047,.36)
    stone('back',-.54,.54,0,.14,.36,1.04,'trim')
    for l in (-.54,.4):
        stone('jamb',l,l+.14,.14,.58,.36,1.04)
    stone('mantel',-.54,.54,0,.58,1.04,1.27)
    stone('hood',-.54,.54,0,.42,1.27,h-.2)
    rear_top=s.ridge if s.slope else s.soffit+.77
    stone('stack',-.51,.51,0,.38,h-.2,rear_top+.29)
    stone('ledge',-.54,.54,.07,.63,.36,.404,'trim')
    stone('opening',-.505,.505,0,.378,rear_top+.29,rear_top+.39,'trim')
    stone('crown',-.58,.58,-.07,.45,rear_top+.39,rear_top+.476,'paving')
    for u in (-.28,0,.28):
        tube(s,'hearth.flue','trim',[(x+u,d+.18,rear_top+.46),(x+u,d+.18,rear_top+.66)],.074)
    for i in range(3):
        tube(s,'hearth.logs','wood',[(x-.31,d+.235+.115*(i%2),.48+.115*(i//2)),
                                    (x+.31,d+.235+.115*(i%2),.48+.115*(i//2))],.059)
    # Second chimney in the left pitch above the front service rooms.
    sx=w*.19
    from math import radians,tan
    top=s.ridge if s.slope else s.soffit+sx*tan(radians(s.g['pitchDegrees']))+.88
    bottom=s.soffit+sx*s.slope-.26
    s.box('service.stack','base',sx-.22,sx+.22,2.14,2.59,bottom,top+.12,.005)
    s.box('service.vent','trim',sx-.21,sx+.21,2.155,2.575,top+.12,top+.23)
    s.box('service.crown','paving',sx-.27,sx+.27,2.09,2.64,top+.23,top+.304,.006)
