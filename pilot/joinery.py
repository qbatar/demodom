"""Exterior hardware in metres. u increases to the right as seen from outside."""
from math import ceil


def rim(piece,name,zone,l,r,b,t,width,out,back,bev=.002):
    for x,y,z,h in ((l,l+width,b,t),(r-width,r,b,t),(l+width,r-width,b,b+width),(l+width,r-width,t-width,t)):
        piece(name,zone,x,y,z,h,out,back,bev)


def door(piece,l,r,b,t,glazed,oak):
    """Build the leaf around the daylight opening. Nothing opaque backs the pane."""
    rim(piece,'frame','frames',l,r,b,t,.053,-.061,-.192,.004)
    rim(piece,'seal','trim',l+.053,r-.053,b+.053,t-.053,.012,-.072,-.172)
    left,right,low,high=l+.065,r-.065,b+.065,t-.065
    def board(x,y,z,h):
        if not oak:
            piece('leaf','entry-door',x,y,z,h,-.078,-.161,.004)
            return
        piece('core','trim',x,y,z,h,-.094,-.161,.002)
        n=max(1,round((y-x)/.112))
        for i in range(n):
            u=x+i*(y-x)/n
            piece('leaf','entry-door',u+.0016,u+(y-x)/n-.0016,z,h,-.078,-.094,.0016)
    if glazed:
        # The pull sits on the lock stile, independent of the width of the glass.
        x=left+min(.42,(right-left)*.48)
        y=right-min(.19,(right-left)*.22)
        z,h=low+.122,high-.122
        for rect in [(left,x,low,high),(y,right,low,high),(x,y,low,z),(x,y,h,high)]:
            board(*rect)
        rim(piece,'liner','frames',x,y,z,h,.029,-.067,-.161)
        rim(piece,'gasket','trim',x+.029,y-.029,z+.029,h-.029,.009,-.083,-.14,.001)
        for out in (-.094,-.126):
            piece('glass','glazing',x+.038,y-.038,z+.038,h-.038,out,out-.006,.001)
    else:
        board(left,right,low,high)
    u=left+.153
    for v in (low+.40,high-.40):
        piece('boss','steel',u-.022,u+.022,v-.03,v+.03,-.066,-.086)
        piece('mount','frames',u-.016,u+.016,v-.022,v+.022,.011,-.069)
    piece('pull','frames',u-.02,u+.02,low+.24,high-.24,.039,.003,.009)
    piece('pull.edge','steel',u-.010,u+.010,low+.245,high-.245,.040,.037,.001)
    piece('escutcheon','frames',left+.035,left+.085,b+.95,b+1.06,-.061,-.081,.006)
    piece('cylinder','steel',left+.047,left+.073,b+.982,b+1.024,-.057,-.064,.005)
    piece('keyhole','trim',left+.058,left+.062,b+.99,b+1.011,-.055,-.058,.001)
    piece('threshold','frames',l,r,b,b+.035,.021,-.077)
    for i in range(3):
        piece('tread','steel',l+.04,r-.04,b+.035,b+.038,.011-.022*i,.006-.022*i,.001)


def garage(piece,l,r,b,t,double):
    mid=(l+r)/2
    if double:
        piece('post','surround',mid-.105,mid+.105,b,t,0,-.238,.005)
        piece('post.cap','trim',mid-.105,mid+.105,b-.014,b+.05,.004,-.24)
    for a,c in ([(l,mid-.105),(mid+.105,r)] if double else [(l,r)]):
        piece('seal','trim',a,c,b,t,-.204,-.226)
        for x in (a,c-.047):
            piece('frame','trim',x,x+.047,b,t,-.105,-.206,.004)
            piece('guide','frames',x+.005,x+.042,b+.01,t-.01,-.092,-.109)
            piece('weatherstrip','trim',x-.004,x+.051,b+.01,t-.03,-.133,-.155)
        piece('lintel','frames',a+.046,c-.046,t-.052,t,-.094,-.206,.004)
        piece('rubber','trim',a+.048,c-.048,b-.045,b+.028,-.135,-.19,.004)
        pitch=(t-b-.075)/5
        for i in range(5):
            z=b+.03+i*pitch
            piece('panel','garage',a+.049,c-.049,z,z+pitch-.009,-.15,-.205,.005)
            piece('hem','garage',a+.049,c-.049,z+.004,z+.019,-.147,-.151,.002)
            piece('lip','garage',a+.051,c-.051,z+pitch-.026,z+pitch-.012,-.148,-.151,.002)
        u=(a+c)*.5
        z=b+pitch*1.6
        piece('handle','trim',u-.145,u+.145,z,z+.05,-.139,-.159,.006)
        piece('grip','frames',u-.134,u+.134,z+.033,z+.058,-.122,-.145,.005)
        for x in (u-.13,u+.13):
            piece('pin','steel',x-.004,x+.004,z+.016,z+.024,-.137,-.141,.001)


def fittings(s,wall,key,l,r,b,t,opts):
    def part(tag,zone,x,y,z,h,out,back,bev=.002):
        s.rect(wall,key+'.'+tag,zone,x,y,z,h,out,back,bev)
    def blade(tag,zone,x,y,z,offset,width,fall,depth):
        # Clockwise in (outward, height), so the end face points along +u.
        p=[(offset,z),(offset+width,z-fall),(offset+width,z-fall-depth),(offset,z-depth)]
        def end(u):return [s.along(wall,u,h,q) for q,h in p]
        s.meshes[key+'.'+tag,zone,.001].solid(end(x),end(y),[(q,h) for q,h in p])
    if key in opts.get('splits',[]):
        a,c=l+.122,r-.122
        low,high=b+.122,t-.122
        mid=(a+c)*.5
        if key in ('terrace','living','suite','corner','study','bedroom'):
            spans=[(a,mid-.054),(mid+.054,c)]
        else:
            n=3 if c-a>.96 else 2 if c-a>.50 else 1
            spans=[]
            for j in range(n):
                x=a+(c-a)*j/n
                if j:
                    part('divider','frames',x-.019,x+.019,low,high,-.087,-.121)
                    part('bead','frames',x-.012,x+.012,low,high,-.082,-.087)
                spans.append((x+(.019 if j else 0),a+(c-a)*(j+1)/n-(.019 if j<n-1 else 0)))
        z=low+.66*(high-low)
        for x,y in spans:
            part('transom','frames',x,y,z-.019,z+.019,-.087,-.121)
            part('bead','frames',x,y,z-.012,z+.012,-.082,-.087)
    if key in opts.get('shutters',[]):
        for side in (-1,1):
            x=l-(r-l)/2-.02 if side<0 else r+.02
            y=x+(r-l)/2
            hinge=y-.034 if side<0 else x+.034
            rim(part,'shutter','shutter',x,y,b,t,.063,.098,.053,.004)
            n=max(2,round((t-b-.126)/.064))
            pitch=(t-b-.126)/n
            for j in range(n):
                z=b+.063+(j+1)*pitch
                blade('louvre','shutter',x+.062,y-.062,z,.049,.043,pitch-.011,.012)
            for z in (b+.035,t-.035):
                part('strap','trim',x+.016,y-.016,z-.014,z+.014,.105,.098)
                part('hinge','trim',hinge-.019,hinge+.019,z-.031,z+.031,.121,.09,.007)
                for u in (x+.055,y-.055):
                    part('pin','steel',u-.004,u+.004,z-.004,z+.004,.108,.103,.001)

    style=opts.get('shades','Bez osłon')
    if style=='Bez osłon' or key in opts.get('unshaded',[]):return
    venetian=style=='Żaluzje'
    top=t-.114
    part('blindbox','frames',l,r,top,t,.082,-.033,.006)
    part('blindbox.hem','trim',l+.005,r-.005,top,top+.011,.085,-.017)
    for u in (l,r-.026):
        part('track','frames',u,u+.026,b+.006,top,.061,-.018,.003)
        part('track.edge','trim',u+.008,u+.018,b+.009,top,.063,.059,.001)
    length=(top-b-.04)*opts.get('shadeDrop',45)/100
    count=ceil(length/(.06 if venetian else .044))
    if count==0:return
    pitch=length/count
    for j in range(count):
        z=top-j*pitch
        if venetian:
            blade('slat','frames',l+.024,r-.024,z,-.022,.073,.68*pitch,.004)
            part('fold','frames',l+.024,r-.024,z-.68*pitch-.009,z-.68*pitch,.053,.049,.001)
        else:
            part('slat','frames',l+.024,r-.024,z-pitch,z,.031,.013,.002)
            part('bead','frames',l+.024,r-.024,z-pitch,z-pitch+.005,.034,.029,.001)
    if venetian:
        for x in (l+.14,r-.14):
            part('tape','trim',x-.006,x+.006,top-length,top,.056,.053,.001)
    part('rail.end','frames',l+.023,r-.023,top-length-.026,top-length,.056,-.015,.004)
