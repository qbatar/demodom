"""Small-scale landscaping, terrace furniture and architectural lighting for Cycles."""
import bpy as b
from math import sin,cos,pi
from mathutils import Vector
from random import Random


def dress(s,simple):
    w,d=s.w,s.depth
    hip=s.model['modelId']=='newhouse'
    rng=Random(72)
    objects=[]
    graphite=simple('Graphite','#2A2B2A',.33,.38)
    beam=simple('Path lens','#FFF1D8')
    ceramic=simple('Clay','#AD9E86')
    green=simple('Rosemary','#445728')
    sand=simple('Outdoor canvas','#DDD2BD')
    ochre=simple('Cinnamon','#985635')
    oak=simple('Teak','#995D3B')
    amber=simple('Cane','#BE8855')
    flame=simple('Embers','#FF912F')
    def glow(mat,colour):
        shader=mat.node_tree.nodes.get('Principled BSDF')
        shader.inputs['Emission Color'].default_value=(*colour,1)
        return shader.inputs['Emission Strength']
    path_lens=glow(beam,(1,.57,.23))
    embers=glow(flame,(1,.205,.018))

    def solid(tag,mat,center,radius,base,top,n=32,r2=None,turn=0):
        x,y=center
        if r2 is None:r2=radius
        def ring(r,z):
            a,c=r if isinstance(r,tuple) else (r,r)
            return [(x+cos(t)*a*cos(turn)-sin(t)*c*sin(turn),y+cos(t)*a*sin(turn)+sin(t)*c*cos(turn),z)
                    for t in (2*pi*i/n for i in range(n))]
        verts=ring(radius,base)+ring(r2,top)
        faces=[list(reversed(range(n))),list(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        key=(tag,mat)
        if key not in batch:batch[key]=([],[])
        vs,fs=batch[key]
        fs.extend([tuple(k+len(vs) for k in f) for f in faces])
        vs.extend(verts)
    batch={}
    def seat(x,y,turn):
        solid('chair',oak,(x,y),.295,-.046,.285,r2=.39)
        solid('cushion',sand,(x,y),.395,.277,.386,r2=.385)
        for j in range(64):
            a=turn+pi*(.91*j/63-.455)
            z=.49+.34*sin(pi*j/63)
            p=(x+.388*cos(a),y+.388*sin(a))
            solid('wicker',amber if j%3 else oak,p,.012,.27,z,6)
            solid('rim',oak,p,.016,z,z+.016,8)
        solid('pillow',sand if turn<2 else ochre,(x+.205*cos(turn),y+.205*sin(turn)),(.13,.21),.36,.71,20,(.076,.22),turn)
    if hip:
        w,d=5.52,s.e+.62
    seat(w-3.49,d+1.18,2.67)
    seat(w-1.42,d+1.13,.5)
    solid('table',oak,(w-2.46,d+1.54),.37,-.047,.344,48,.295)
    for j in range(19):
        radius=.376-.004*j
        solid('binding',amber,(w-2.46,d+1.54),radius,-.03+j*.020,-.022+j*.020,48)
    solid('table',amber,(w-2.46,d+1.54),.417,.344,.385,48)
    def pot(x,y,z,r):
        solid('pot',ceramic,(x,y),r*.75,z,z+1.65*r,24,r)
        solid('pot',ceramic,(x,y),r*1.03,z+1.52*r,z+1.69*r,24)
        for k in range(80):
            a=rng.random()*pi*2;v=r*rng.random()
            solid('leaves',green,(x+v*cos(a),y+v*sin(a)),.12*r,z+1.65*r,z+2*r+rng.random()*1.7*r,4,.008)
    pot(w-2.47,d+1.53,.39,.066)
    pot(w-4.34,d+.46,-.047,.22)
    pot(w-4.33,d+.92,-.047,.132)
    if hip:w,d=s.w,s.depth
    for j in range(0 if hip else 11):
        x=w-5.49+rng.uniform(-.255,.255)
        solid('fire',flame,(x,d+.326),.054,.49,rng.uniform(.66,.93),5,.002)
    garden_lights=[]
    def lamp(name,point,energy,size,colour,kind='POINT',aim=None,day=0):
        data=b.data.lights.new(name,kind)
        data.color=colour
        if kind=='POINT':data.shadow_soft_size=size
        else:data.shape='DISK';data.size=size
        o=b.data.objects.new(name,data)
        b.context.scene.collection.objects.link(o)
        o.location=point
        if aim:o.rotation_euler=Vector(aim).to_track_quat('-Z','Y').to_euler()
        o.visible_camera=False
        o.visible_glossy=False
        o.visible_transmission=False
        garden_lights.append((data,energy,day))
    warm=(1,.61,.298)
    lamp('Garden bounce',(w*1.1,d+6.6,6),235,8.5,(1,.85,.67),'AREA',(-3,-6,-3.6),1680)
    lamp('Blue hour',(w+3.5,d*.48,13.4),1540,12,(.39,.54,1),'AREA',(-.35,0,-1))
    lamp('Sky fill',(-5,d*.42,9.3),820,11,(.38,.54,1),'AREA',(.73,0,-1))
    if s.config.get('options',{}).get('outdoor'):
        for x in ([.22,w-.19] if hip else [w-.26]):lamp('Facade',(x,-.12,1.48),38,.16,warm,'AREA',(0,-.25,-1))
    # Backlighting on the folds, with a second bounce into the living room.
    for key,o in s.config['openings'].items():
        wall=o['wall']
        z=(s.upper if wall.endswith('gable') else 0)+o['sill']+o['height']*.57
        x,y,z=s.along(wall,o['offset'],z,-1.62)
        if key=='gate':continue
        direction={'front':(0,-1,0),'rear':(0,1,0),'right':(1,0,0),'entry':(0,-1,0) if hip else (1,0,0),'side':(1,0,0),'garage':(1,0,0),'left':(-1,0,0),'suite':(-1,0,0),'patio':(0,1,0)}[wall.split('-')[0]]
        lamp('Room '+key,(x,y,z),216,1.25,warm,'AREA',direction,6)
    if hip:
        for x,y in [(1.46,2.68),(s.a-1.94,2.52),(s.a-.65,.51),(1.2,s.e+.82),(4.42,s.e+.99),(3,d-.72)]:
            solid('downlight',graphite,(x,y),.082,2.387,2.404)
            solid('lens',beam,(x,y),.066,2.383,2.39)
            lamp('Downlight',(x,y,2.365),40,.21,warm,'AREA',(0,0,-1))
        lamp('Garage wash',(w-3.25,-3.12,3.45),148,4.2,(1,.72,.44),'AREA',(0,1,-.65))
        lamp('Dusk fill',(-3,4,9),1350,10,(.51,.64,1),'AREA',(.4,.1,-1))
        lamp('Front fill',(3,-4,3.7),195,6.4,(1,.85,.66),'AREA',(0,1,-.38),620)
        for x,y in [(1,-.97),(3.25,-1.1),(w+.88,-1.45),(w+1.06,5),(-1.06,4.52),(-1.2,s.e),(1,d+1.83),(6.8,d+1.83)]:
            solid('bollard',graphite,(x,y),.068,s.ground,.132,12)
            solid('lens',beam,(x,y),.061,.132,.21,12)
            solid('bollard',graphite,(x,y),.074,.21,.23,12)
            lamp('Path',(x,y,.26),13,.16,warm)
    else:
        for x in (w-1.6,w-5.12):
            solid('downlight',graphite,(x,d+1.19),.084,2.744,2.788)
            solid('lens',beam,(x,d+1.19),.067,2.738,2.746)
            lamp('Deck light',(x,d+1.19,2.723),36,.2,warm,'AREA',(0,0,-1))
        lamp('Back wall',(w/2,d*.57,1.74),190,2.2,warm,'AREA',(0,-1,0))
        lamp('Upstairs',(w/2,d*.61,4.24),220,2.2,warm,'AREA',(0,-1,0))
        lamp('Hearth',(w-5.49,d+.44,.72),31,.22,(1,.27,.034))
        lamp('Porch',(w-1.01,.93,2.27),45,.24,warm,'AREA',(0,0,-1))
        lamp('Balcony',(w/2,d+.91,5.75),57,.7,warm,'AREA',(0,0,-1))
        lamp('Loft',(w/2,-.44,5.75),24,.38,warm,'AREA',(0,0,-1))
        lamp('Skylight',(w/2,4.76,4.85),112,1.46,warm,'AREA',(1,0,1))
        for x,y in [(w-2.7,-2.14),(w+.7,-2.14),(w-2.7,-4.75),(w+.7,-4.75),
                    (w+2.01,2.1),(w+2.01,7.63),(.25,d+3.69),(w-.25,d+3.69),(w*.29,d+3.69)]:
            solid('bollard',graphite,(x,y),.053,s.ground,-.108,12)
            solid('lens',beam,(x,y),.049,-.108,-.038,12)
            solid('bollard',graphite,(x,y),.061,-.038,-.012,12)
            lamp('Path',(x,y,-.021),7,.135,warm)
    for (name,mat),(vs,fs) in batch.items():
        mesh=b.data.meshes.new(name)
        mesh.from_pydata(vs,[],fs)
        mesh.materials.append(mat)
        obj=b.data.objects.new(name,mesh)
        b.context.scene.collection.objects.link(obj)
        if name in ('chair','table','pot','cushion','pillow'):
            mod=obj.modifiers.new('Soft edges','BEVEL')
            mod.width=.037 if name in ('pillow','cushion') else .006
            mod.segments=4
            obj.modifiers.new('Normals','WEIGHTED_NORMAL')
        if name=='fire':
            objects.append(obj)
    def toggle(dusk):
        for light,watts,day in garden_lights:light.energy=watts if dusk else day
        for o in objects:o.hide_render=not dusk
        path_lens.default_value=8 if dusk else 0
        embers.default_value=14 if dusk else 0
    return toggle
