"""Small, deterministic planting study for the render only."""
from random import Random
from math import sin,cos,pi,sqrt
import bpy as b


def plant(sample,simple):
    rng=Random(513)
    g=sample.ground+.006
    w=sample.w
    leaves=[simple('leaf',c,.64) for c in ('#384322','#637538','#90A656','#ACBC69','#495733','#BC9654')]
    verts,faces,colors=[],[],[]
    def blade(x,y,h,r,angle,thick,c):
        n=len(verts)
        dx,dy=cos(angle),sin(angle)
        for t,width in ((0,1),(.48,.82),(.8,.5),(1,.02)):
            bend=r*t**1.65
            for sign in (-1,1):
                verts.append((x+dx*bend+sign*dy*width*thick,y+dy*bend-sign*dx*width*thick,
                              g+h*t*(1.9-1.11*t)))
        for j in (n,n+2,n+4):
            faces.append((j,j+1,j+3,j+2))
            colors.append(c)

    def tuft(x,y,h,count,seed=False):
        for i in range(count):
            a=rng.uniform(0,2*pi)
            t=rng.random()
            r=h*t*.35
            c=rng.choice([0,1,1,2,2,3,4])
            height=h*(1.15-.6*t)*rng.uniform(.7,1.3)
            blade(x+cos(a)*r,y+sin(a)*r,height,h*(.12+t*.51),a,.009*h,c)
            if seed and i%8==0:
                blade(x,y,height*1.52,h*.5*t,a,.004,5)
    if sample.model['modelId']=='newhouse':
        for i in range(370):
            x,y=rng.uniform(-1.56,sample.a-3.11),rng.uniform(-1.93,-.93)
            if i>105:
                x,y=rng.choice((-1.37,w+1.51))+rng.uniform(-.45,.37),rng.uniform(-.19,sample.depth+1.4)
            tuft(x,y,rng.uniform(.22,.62),91)
            if i%27==1:tuft(x,y,.88,428,True)
        for i in range(76):
            x,y=rng.uniform(-6.5,sample.a-3.6),rng.uniform(-5.84,-4.43)
            if i>42:
                x,y=rng.uniform(-6.1,-4.54),rng.uniform(-4.4,sample.depth+4)
            tuft(x,y,rng.uniform(.28,.65),148,i%4==1)
        for i in range(52000):
            x,y=rng.uniform(-7,w+7),rng.uniform(-8,sample.depth+7)
            if (-4.1<x<w+1.2 and -4<y<sample.depth+4) or (sample.a-2.85<x<w+.06 and y<0):
                continue
            blade(x,y,rng.uniform(.026,.064),.045,rng.uniform(0,2*pi),.004,rng.choice([0,1,1,2,4]))
    else:
        for i in range(125):
            x=rng.uniform(-1.3,w-2.95)
            y=rng.uniform(-1.84,-.43)
            tuft(x,y,rng.uniform(.16,.42),72)
        for i in range(130):
            tuft(w+rng.uniform(.33,1.31),rng.uniform(2.4,sample.depth+1.6),rng.uniform(.22,.6),78)
        for x,y,h in [(w-3.54,-1,.74),(.22,-.74,.94),(-.6,-1.45,.69),
                      (w+.94,2.77,.86),(w+1.02,3.8,.74),(w+1,7,.94),(w+1,8.2,.89)]:
            tuft(x,y,h,570,True)
        for i in range(84):
            tuft(w+rng.uniform(.45,2.5),rng.uniform(-4.2,-1.2),rng.uniform(.19,.62),78)
        for i in range(53):
            tuft(w-rng.uniform(2.45,3.8),rng.uniform(-4.8,-2.36),rng.uniform(.12,.37),65)
        for i in range(54000):
            x,y=rng.uniform(-4,w+7),rng.uniform(-7,sample.depth+6.6)
            if (-.86<x<8.39 and -1.68<y<10.22) or (-1.0<x<w+1.0 and sample.depth-.2<y<sample.depth+3.28) or (abs(x-w+1)<1.27 and y<0):
                continue
            blade(x,y,rng.uniform(.026,.064),.045,rng.uniform(0,2*pi),.004,rng.choice([0,1,1,2,4]))
    me=b.data.meshes.new('Garden')
    me.from_pydata(verts,[],faces)
    for m in leaves:
        me.materials.append(m)
    me.polygons.foreach_set('material_index',colors)
    obj=b.data.objects.new('Grasses',me)
    b.context.scene.collection.objects.link(obj)
    # Dappled shadows from a crown beyond the camera.
    verts,faces=[],[]
    for _ in range(50):
        x,y,z=rng.uniform(1.7,8.25),rng.uniform(-8,-6),rng.uniform(3.2,9.3)
        for i in range(74):
            px,py,pz=x+rng.gauss(0,.35),y+rng.gauss(0,.24),z+rng.gauss(0,.31)
            r=rng.uniform(.033,.115)
            n=len(verts)
            verts.extend([(px+cos(a)*r,py+rng.uniform(-.045,.045),pz+sin(a)*r*.62) for a in range(6)])
            faces.append(list(range(n,n+6)))
    me=b.data.meshes.new('Canopy')
    me.from_pydata(verts,[],faces)
    me.materials.append(leaves[0])
    obj=b.data.objects.new('Canopy',me)
    obj.visible_camera=False
    b.context.scene.collection.objects.link(obj)

def shrubs(sample,simple):
    """Irregular boxwood mounds and border planting beyond the paths."""
    rng=Random(625)
    verts,faces,colors=[],[],[]
    w=sample.w
    def mound(x,y,r,h,count):
        tone=rng.choice([0,1,1,2])
        for i in range(count):
            az=rng.random()*2*pi
            nz=rng.uniform(.01,1)
            t=rng.uniform(.62,1.08)
            dx,dy=cos(az),sin(az)
            rr=sqrt(1-nz*nz)*r*t
            px,py,pz=x+dx*rr,y+dy*rr,sample.ground+h*t*nz
            l=rng.uniform(.022,.061)*max(1,r*1.98)
            a=az+rng.uniform(-1.3,1.3)
            vx,vy=l*cos(a),l*sin(a)
            n=len(verts)
            verts.extend([(px,py,pz),(px+vx*.5-vy*.38,py+vy*.5+vx*.38,pz+l*.42),
                          (px+vx,py+vy,pz+l*.6),(px+vx*.5+vy*.38,py+vy*.5-vx*.38,pz+l*.3)])
            faces.append((n,n+3,n+2,n+1))
            colors.append(max(0,min(5,round(nz*3+t+tone+rng.uniform(-1,1))-2)))
    for x,y,r,h in [(w+.87,4.4,.62,.75),(w+.79,5.25,.48,.58),(w+1.23,5.13,.37,.45),
                    (w+1,7.44,.52,.65),(w+.8,7.99,.65,.82),(.45,-1,.55,.72),
                    (1.12,-.87,.42,.49),(2.85,-.89,.59,.65),(3.25,-1.27,.34,.41),
                    (w+1,-2,.52,.64),(w+1.4,-2.61,.39,.45)]:
        mound(x,y,r,h,2600)
    if sample.model['modelId']=='newhouse':
        for j in range(45):
            x,y=rng.uniform(-1.5,-.83),rng.uniform(-1,sample.depth+1.1)
            if j>24:x,y=rng.uniform(.25,w-.3),sample.depth+rng.uniform(1.63,2.1)
            if not ((x<0 and 12<y<15) or (x<1.38 and y>sample.depth)):
                mound(x,y,rng.uniform(.32,.68),rng.uniform(.32,.79),1740)
    for i in range(0 if sample.model['modelId']=='newhouse' else 52):
        x,y=(-5.4,-4+i*.88) if i<26 else (i-27,sample.depth+8.9)
        if i>=26 and x>-.75: continue
        mound(x,y,rng.uniform(.9,1.38),rng.uniform(1,1.9),2550)
    # Distant hedge masks the ground transition without obstructing the orbit.
    for j in range(120):
        a=j*2*pi/120
        radius=48 if sample.model['modelId']=='newhouse' else 27
        mound(w/2+radius*cos(a),5+radius*sin(a),rng.uniform(1.46,2.1),rng.uniform(1.85,3.55),720)
    if sample.model['modelId']=='newhouse':
        # Continuous undergrowth behind the outer leaf clusters.
        last=None
        for i in range(1601):
            angle=2*pi*i/1600
            x,y=w/2+48.3*cos(angle),5+48.3*sin(angle)
            top=1.44+.29*cos(angle*15)+.25*sin(angle*31)+rng.random()*.32
            n=len(verts)
            verts.extend([(x,y,sample.ground-.02),(x,y,top)])
            if last is not None:
                faces.append((n-2,n-1,n+1,n))
                colors.append(rng.choice((0,0,1)))
            last=n
    mesh=b.data.meshes.new('Hedges')
    mesh.from_pydata(verts,[],faces)
    for c in ('#182911','#223617','#2E481C','#455F26','#668138','#8FA558'):
        mesh.materials.append(simple('foliage',c,.57))
    mesh.polygons.foreach_set('material_index',colors)
    b.context.scene.collection.objects.link(b.data.objects.new('Boxwood',mesh))


def verge(sample,simple):
    """Fine, arching tufts, seed spikes and a scattered gravel margin."""
    rng=Random(72)
    w=sample.w
    palette=['#273B27','#476248','#758356','#92A769','#C0B07B','#80628B','#AA91BA']
    mats=[simple('leaf',c,.74) for c in palette]
    verts,faces,colors=[],[],[]
    for idx in range(66):
        if idx<23:
            x,y=rng.uniform(-.35,(sample.a-3.28 if sample.model["modelId"]=="newhouse" else w-3.38)),rng.uniform(-1.75,-1.34)
        elif idx<49:
            x,y=w+rng.uniform(1,1.56),rng.uniform(1.34,8.48)
        else:
            x,y=w+rng.uniform(.52,1.4),rng.uniform(-3.19,-1.49)
        r=rng.uniform(.17,.41)
        flowers=idx%5 in (1,3)
        for _ in range(144):
            a=rng.uniform(0,2*pi)
            t=rng.random()
            dx,dy=cos(a),sin(a)
            l=r*(.66+.48*rng.random())
            c=rng.choice([0,1,1,2,2,3])
            stem=flowers and rng.random()<.18
            h=l*(1.55 if stem else 1.05-.57*t)
            n=len(verts)
            for k in range(6):
                u=k/5
                run=r*.28*t+l*t*(.56*u if stem else u**1.6)
                z=sample.ground+.006+h*u*(1 if stem else 2.65-1.92*u)
                width=.002 if stem else .005*(1-u*.97)
                verts.extend([(x+run*dx+q*dy*width,y+run*dy-q*dx*width,z) for q in (-1,1)])
                if k:
                    p=n+2*k
                    faces.append((p-2,p-1,p+1,p))
                    colors.append(c)
            if stem:
                for j in range(5):
                    s=j*.014
                    n=len(verts)
                    px,py=x+run*dx+s*dx*t*.49,y+run*dy+s*dy*t*.49
                    size=.012-j*.001
                    verts.extend([(px+size*cos(a),py+size*sin(a),z+s) for a in range(5)]+[(px,py,z+s+.021)])
                    for i in range(5):
                        faces.append((n+i,n+(i+1)%5,n+5))
                        colors.append(rng.choice((5,6)))
    mesh=b.data.meshes.new('Garden border')
    mesh.from_pydata(verts,[],faces)
    for m in mats:
        mesh.materials.append(m)
    mesh.polygons.foreach_set('material_index',colors)
    b.context.scene.collection.objects.link(b.data.objects.new('Garden border',mesh))


def border(s,simple):
    """Plantings around the back steps, keeping a clear strip across the garden doors."""
    rng=Random(512)
    verts,faces,colors=[],[],[]
    for j in range(135):
        if j<68:
            x,y=rng.uniform(-.4,s.w+.3),s.depth+rng.uniform(3.42,4.19)
            if abs(x-s.w*.54)<1.02: continue
        else:
            x,y=rng.choice((-1,1)),rng.uniform(1,s.depth+3.6)
            x=rng.uniform(-1.85,-1.14) if x<0 else s.w+rng.uniform(1.13,1.85)
        r=rng.uniform(.18,.42)
        for i in range(94):
            a=2*pi*rng.random()
            u=rng.random()
            dx,dy=r*u*cos(a),r*u*sin(a)
            h=r*(rng.uniform(.91,1.57)-.54*u)
            n=len(verts)
            for k in range(4):
                t=k/3
                for sign in (-1,1):
                    q=.011*sign*(1.15-t)
                    verts.append((x+dx*(.18+t),y+dy*(.18+t)+q,s.ground+h*(1.68*t-.68*t*t)+q*.32))
                if k:
                    p=n+2*k
                    faces.append((p-2,p-1,p+1,p))
                    colors.append(3 if j%4==0 and i%3==0 and k==3 else i%3)
    mesh=b.data.meshes.new('Garden lavender')
    mesh.from_pydata(verts,[],faces)
    for c in ('#455726','#687A37','#A3A460','#B38ECD'):
        mesh.materials.append(simple('leaf',c,.8))
    mesh.polygons.foreach_set('material_index',colors)
    b.context.scene.collection.objects.link(b.data.objects.new('Garden lavender',mesh))
