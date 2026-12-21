"""Original roadside environment models. Blender 4.3+: blender -b -t 6 -P build_environment.py -- --preview"""
import argparse, math, random, sys
from pathlib import Path
from mathutils import Vector
import bpy

p=argparse.ArgumentParser(); p.add_argument('--out',type=Path,default=Path(__file__).parent); p.add_argument('--preview',action='store_true'); a=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
OUT=a.out.resolve(); OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene


def lin(x): return x/12.92 if x<.04045 else ((x+.055)/1.055)**2.4

def mat(name,c,rough=.7,metal=0.,light=0.):
    m=bpy.data.materials.new(name); m.use_nodes=True
    f=[lin(int(c[i:i+2],16)/255) for i in [0,2,4]]+[1.]
    m.diffuse_color=f
    n=m.node_tree.nodes.get('Principled BSDF'); n.inputs['Base Color'].default_value=f
    n.inputs['Roughness'].default_value=rough; n.inputs['Metallic'].default_value=metal
    if light:
        n.inputs['Emission Color'].default_value=f; n.inputs['Emission Strength'].default_value=light
    return m

sand=mat('Sandstone / tan','D6A679'); red=mat('Oxide red','9B3D30'); brighter=mat('Cherry enamel','B73D34',.38)
pink=mat('Faded coral','D58263'); yellow=mat('Old gold','F7C368'); cream=mat('Warm porcelain','F2DFC0',.46)
white=mat('Ivory tube','FFF2B3',.36,0,.7); teal=mat('Petrol blue enamel','287C80',.35); dark=mat('Deep petrol','204F52',.63)
steel=mat('Darkened steel','353C3D',.49,.25); zinc=mat('Brushed aluminium','A0ACA7',.51,.27)
glass=mat('Smoky turquoise glass','3B737C',.21,.12); glint=mat('Faint sky reflectance','86B5A9',.44)
timber=mat('Creosote wood','645240'); shadow=mat('Toasted umber','493B34',.81); concrete=mat('Concrete / pewter','89887D',.83)
concrete2=mat('Concrete / dusty warm','A79E85',.75); ochre=mat('Safety stripe paint','D99A36',.63)
rubber=mat('Tire rubber','27292B',.79); rubber2=mat('Tread rubber','383539',.77); lens=mat('Warm dome light','E7B777',.35,0,1.3)


def root_col(name):
    co=bpy.data.collections.new(name); scene.collection.children.link(co); return co

def move(o,c):
    for src in list(o.users_collection): src.objects.unlink(o)
    c.objects.link(o)

def paint(o,m):
    if m: o.data.materials.append(m)
    return o

def bevel(o,b,segments=1):
    if b:
        v=o.modifiers.new('Face rims','BEVEL'); v.width=b;v.segments=segments
        v.affect='EDGES';v.harden_normals=True
    return o

def cube(c,name,p,d,m,b=0.,rot=0.):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p); o=bpy.context.object;o.name=name;o.dimensions=d
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.rotation_euler.z=rot
    move(o,c);paint(o,m);return bevel(o,b,1)

def cyl(c,name,p,r,d,m,count=12,axis=(0,0,1),b=0.):
    bpy.ops.mesh.primitive_cylinder_add(vertices=count,radius=r,depth=d,location=p);o=bpy.context.object;o.name=name
    o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler();move(o,c);paint(o,m)
    for poly in o.data.polygons:
        if len(poly.vertices)==4: poly.use_smooth=True
    return bevel(o,b)

def path(c,name,points,r,m,res=1,closed=False):
    curve=bpy.data.curves.new(name,'CURVE');curve.dimensions='3D';curve.resolution_u=1;curve.bevel_depth=r;curve.bevel_resolution=res
    s=curve.splines.new('POLY');s.points.add(len(points)-1)
    for pt,p in zip(s.points,points):pt.co=(*p,1)
    s.use_cyclic_u=closed;o=bpy.data.objects.new(name,curve);c.objects.link(o);paint(o,m);return o

def text(c,name,body,p,width,height,m):
    d=bpy.data.curves.new(name,'FONT');d.body=body;d.align_x='CENTER';d.align_y='CENTER';d.size=1.0;d.resolution_u=4;d.extrude=.013
    o=bpy.data.objects.new(name,d);c.objects.link(o);o.rotation_euler.x=math.pi/2;o.location=p;paint(o,m)
    bpy.context.view_layer.update()
    xs=[v[0] for v in o.bound_box]; ys=[v[1] for v in o.bound_box]
    scale=min(width/max(max(xs)-min(xs),.001),height/max(max(ys)-min(ys),.001))
    o.scale=(scale,scale,scale)
    o.location.x-=.5*(max(xs)+min(xs))*scale
    o.location.z-=.5*(max(ys)+min(ys))*scale
    return o

def sign(c,name,p,w,h,body,sub):
    x,y,z=p
    cube(c,name+' outer body',p,(w,.16,h),red,.115)
    cube(c,name+' porcelain face',(x,y-.091,z),(w-.15,.043,h-.15),dark,.07)
    text(c,name+' letters',body,(x,y-.121,z+h*.066),w*.82,h*.53,cream)
    if sub:text(c,name+' subline',sub,(x,y-.126,z-h*.27),w*.8,h*.16,yellow)
    return


def window(c,name,x,y,z,w,h):
    cube(c,name+' recess',(x,y,z),(w+.11,.12,h+.12),shadow,.022)
    cube(c,name+' pane',(x,y-.07,z),(w-.11,.048,h-.10),glass,.016)
    cube(c,name+' frame / top',(x,y-.13,z+h*.5),(w+.17,.115,.07),cream,.016)
    cube(c,name+' frame / sill',(x,y-.16,z-h*.5),(w+.24,.2,.11),cream,.021)
    for ix in [-.5,0,.5]:cube(c,name+' mullion',(x+ix*w,y-.127,z),(.066,.099,h),teal,.01)
    for ix in [-.28,.25]:
        x0=x+ix*w; path(c,'Reflected light',[(x0-.12,y-.098,z-.11*h),(x0+.025,y-.098,z+.26*h)],.014,glint,0)


def tire(c,name,p,r=.36,axis=(1,0,0)):
    cyl(c,name+' tire',p,r,.23,rubber,14,axis,.035)
    off=Vector(axis)*.119;q=Vector(p)
    for sig in [-1,1]:
        cyl(c,name+' hub',tuple(q+off*sig),r*.48,.029,zinc,12,axis,.012)
        cyl(c,name+' cap',tuple(q+off*sig*1.14),r*.21,.031,red,9,axis,.008)


def pump(c,x,y):
    cube(c,'Pump anchoring shoe',(x,y,.29),(.9,.64,.18),steel,.05)
    cube(c,'Porcelain pump body',(x,y,1.02),(.69,.46,1.39),brighter,.12)
    cube(c,'Pump head',(x,y,1.47),(.67,.46,.54),cream,.10)
    cube(c,'Pump meter shade',(x,y-.26,1.51),(.50,.08,.28),dark,.026)
    cube(c,'Ivory meter dial',(x,y-.308,1.537),(.39,.021,.15),cream,.016)
    text(c,'Pump dial digits','000',(x,y-.325,1.537),.25,.092,shadow)
    cube(c,'Turquoise selector',(x,y-.25,1.13),(.23,.05,.19),teal,.024)
    cyl(c,'Glass pump globe',(x,y,1.86),.20,.12,cream,16,b=.016)
    cyl(c,'Glass pump cap',(x,y,1.98),.15,.12,lens,16,b=.025)
    path(c,'Looped black hose',[(x+.33,y+.08,1.53),(x+.54,y+.06,1.48),(x+.62,y+.05,1.15),(x+.62,y-.01,.53),(x+.58,y-.06,.46),(x+.48,y-.14,.54),(x+.48,y-.18,1.01),(x+.38,y-.18,1.17)],.031,rubber,1)
    path(c,'Fuel nozzle',[(x+.355,y-.172,1.21),(x+.45,y-.187,1.30),(x+.37,y-.187,1.4)],.048,zinc,1)


def station():
    c=root_col('Mesa_27 / original service station')
    # Garage footprint x[-7.55,2.21], y[-2.8,3.8]. Open bay faces -Y in Blender (+Z in Godot).
    cube(c,'Low workshop slab',(-2.70,.47,.12),(10.30,7.26,.24),concrete2,.10)
    cube(c,'Garage floor slab',(-2.15,.47,.205),(5.15,6.52,.10),concrete,.035)
    cube(c,'Office and stockroom',(-5.96,.50,1.90),(3.00,6.43,3.40),sand,.05)
    cube(c,'Garage west wall',(-4.42,.51,1.9),(.22,6.45,3.4),pink,.021)
    cube(c,'Garage east wall',(2.03,.51,1.9),(.26,6.45,3.4),sand,.021)
    cube(c,'Garage rear wall',(-1.28,3.61,1.92),(6.50,.24,3.45),sand,.02)
    cube(c,'Garage front right pier',(1.57,-2.62,1.90),(1.00,.33,3.40),sand,.045)
    cube(c,'Garage front left pier',(-4.02,-2.62,1.90),(.63,.33,3.40),sand,.045)
    cube(c,'Front lintel',(-1.54,-2.60,3.23),(5.81,.38,.72),sand,.043)
    cube(c,'Roof slab',(-2.71,.53,3.69),(10.20,6.78,.30),pink,.068)
    cube(c,'Tar roof top',(-2.71,.55,3.85),(9.99,6.55,.09),shadow,.025)
    cube(c,'Rear roof lip',(-2.67,3.94,3.99),(10.22,.14,.42),sand,.031)
    for x in [-7.79,2.39]:cube(c,'Side roof lip',(x,.61,3.99),(.12,6.72,.42),sand,.03)
    cube(c,'Horizontal fascia front',(-2.70,-2.93,3.81),(10.35,.20,.43),red,.045)
    cube(c,'Fascia thin metal stripe',(-2.70,-3.04,3.88),(10.32,.031,.072),cream,.008)
    cube(c,'Pale lower wall band / left',(-6.07,-2.79,.57),(2.73,.086,.51),pink,.011)
    cube(c,'Pale lower wall band / right',(1.65,-2.81,.57),(.89,.07,.49),pink,.011)
    cube(c,'Corner protective strip east',(2.17,.43,.57),(.068,6.24,.49),pink,.014)
    cube(c,'Corner protective strip west',(-7.49,.43,.57),(.068,6.29,.49),pink,.014)
    window(c,'Payment office window',-6.57,-2.76,1.65,1.52,1.42)
    cube(c,'Office exterior door',(-5.20,-2.75,1.34),(.83,.14,2.14),dark,.025)
    cube(c,'Office door glazing',(-5.20,-2.832,1.73),(.60,.031,1.01),glass,.02)
    cyl(c,'Office brass handle',(-4.92,-2.886,1.26),.069,.12,yellow,9,(0,-1,0),.005)
    cube(c,'Door sill',(-5.20,-2.93,.245),(1.04,.4,.11),concrete,.025)
    for x in [-3.61,1.02]:
        cube(c,'Overhead door track upright',(x,-2.785,1.65),(.125,.14,2.87),steel,.02)
        cube(c,'Overhead door guide inside',(x,-.96,2.87),(.105,3.36,.097),steel,.016)
        cube(c,'Corner guard',(x,-3.0,.48),(.13,.13,.61),ochre,.032)
    for j in range(5):cube(c,'Open sectional door rolled overhead',(-1.27,-1.69+j*.39,2.83),(4.57,.376,.09),zinc,.019)
    cube(c,'Bay floor ramp',(-1.31,-3.08,.114),(4.42,.83,.21),concrete,.034)
    for j in range(7):
        cube(c,'Worn ramp embossing',(-1.31,-3.47+j*.1,.222),(4.02,.022,.012),concrete2,.004)
    for x in [-2.7,.0]:
        cube(c,'Workshop interior rib',(x,3.44,1.72),(.15,.16,3.0),timber,.015)
        cube(c,'Service lift guide',(x,.40,.274),(.095,4.0,.05),ochre,.011)
    for x in [-2.4,.51]:
        cube(c,'Interior ceiling fixture',(x,.35,3.45),(1.7,.23,.10),steel,.026)
        cube(c,'Interior diffuse bulb strip',(x,.35,3.388),(1.52,.15,.042),lens,.018)
    cube(c,'Interior workshop bench',(-2.01,2.81,.99),(3.94,.76,.14),timber,.026)
    for x in [-3.76,-.28]:cube(c,'Workbench feet',(x,2.80,.62),(.16,.68,.71),red,.023)
    cube(c,'Painted rear tool panel',(-1.95,3.455,1.87),(3.64,.09,1.14),dark,.023)
    for j in range(6):
        x=-3.45+j*.54; b=1.55+(j%3)*.10
        path(c,'Hanging spanner',[(x-.065,3.384,b+.37),(x-.043,3.378,b+.30),(x,3.378,b+.269),(x+.041,3.378,b+.30),(x+.060,3.384,b+.37)],.030,zinc,0)
        path(c,'Spanner shaft',[(x,3.368,b+.02),(x,3.368,b+.268)],.027,zinc,0)
    cube(c,'Rolling red cabinet',(1.37,2.40,.61),(.80,.64,.78),brighter,.055)
    for j in range(3):cube(c,'Drawer handle',(1.37,2.068,.43+j*.15),(.39,.042,.044),zinc,.011)
    for x in [-.7,-.28]:cyl(c,'Motor oil tin',(x,2.60,1.21),.12,.28,teal,9,b=.013)
    for z in [.48,.73,.96]:tire(c,'Outdoor tire stack',(-7.77,-2.03,z),.38,(0,0,1))
    tire(c,'Spare tire at wall',(-7.86,-1.33,.40),.385,(1,0,0))
    # Decorative rooftop sign, compressor and chimney.
    for x in [-4.84,-.63]:cube(c,'Roof sign support',(x,-2.30,4.30),(.21,.32,1.01),steel,.03)
    sign(c,'Mesa sign',(-2.73,-2.55,4.68),6.04,1.16,'MESA 27','MOTOR WORKS')
    for x in [-5.66,.20]:cyl(c,'Round sign finial',(x,-2.64,4.68),.07,.08,yellow,10,(0,-1,0),.012)
    cube(c,'Rooftop fan cabinet',(-5.54,2.52,4.22),(1.73,1.20,.75),zinc,.065)
    for j in range(5):cube(c,'Compressor louvers',(-5.54,1.90,4.02+j*.104),(1.38,.064,.057),steel,.010)
    cyl(c,'Workshop vent pipe',(1.1,2.70,4.42),.18,1.23,zinc,12,b=.026)
    cyl(c,'Workshop vent cap',(1.1,2.70,5.06),.29,.14,steel,12,b=.022)
    for x in [-7.16,1.55]:
        path(c,'Wall lantern bracket',[(x,-2.74,2.96),(x,-3.0,2.96),(x,-3.02,2.80)],.047,dark,1)
        cyl(c,'Wall enamel lantern shade',(x,-3.03,2.77),.17,.10,teal,12,b=.025)
        cyl(c,'Wall lantern glass',(x,-3.03,2.704),.114,.105,lens,12,b=.014)
    # Detached island canopy. Open underside and real equipment on concrete base.
    cube(c,'Fuel island',(6.28,-.35,.14),(5.69,1.74,.28),concrete2,.19)
    cube(c,'Fuel island safety line',(6.28,-1.176,.192),(5.30,.063,.098),ochre,.012)
    for x in [3.89,8.65]:
        cube(c,'Canopy footing',(x,.31,.32),(.64,.62,.22),concrete,.071)
        cube(c,'Canopy square steel column',(x,.31,1.92),(.29,.32,3.13),teal,.045)
        cube(c,'Canopy orange protective boot',(x,.31,.57),(.38,.41,.69),ochre,.048)
        cube(c,'Canopy upper join',(x,.31,3.49),(.55,.53,.18),dark,.037)
    cube(c,'Canopy central girder',(6.27,.31,3.53),(7.23,.33,.23),steel,.048)
    cube(c,'Canopy oval-ish main roof',(6.33,-.18,3.83),(7.98,4.84,.49),teal,.215)
    cube(c,'Canopy pale undercap',(6.33,-.18,3.621),(7.83,4.64,.173),cream,.074)
    cube(c,'Canopy petrol-highway crown',(6.33,-.18,4.035),(8.07,4.73,.106),red,.043)
    cube(c,'Canopy lower trim copper',(6.33,-2.64,3.75),(7.67,.065,.09),yellow,.022)
    text(c,'Canopy wording','F U E L',(6.32,-2.679,3.927),2.65,.21,cream)
    for x in [4.23,6.29,8.43]:
        for yy in [-1.40,1.12]:
            cube(c,'Canopy lamp housing',(x,yy,3.509),(.88,.34,.12),dark,.042)
            cube(c,'Canopy glowing lamp',(x,yy,3.434),(.75,.23,.053),lens,.028)
    for x in [5.06,7.51]:pump(c,x,-.40)
    for x in [3.88,8.66]:
        cyl(c,'Pump protection bollard',(x,-.94,.596),.09,.73,red,10,b=.024)
        cyl(c,'Stripe on pump bollard',(x,-.94,.81),.094,.14,cream,10,b=.004)
    # Standalone low directional sign, with a folded steel arrow head.
    for z in [.29,1.16]:
        for x in [9.47,10.24]:cyl(c,'Roadside sign stanchion',(x,-3.62,z),.083,1.2 if z>1 else .50,teal,10,b=.013)
    cube(c,'Roadside sign anchor',(9.87,-3.62,.12),(1.41,.63,.24),concrete2,.08)
    sign(c,'Roadside marker',(9.87,-3.62,1.61),1.41,.70,'OPEN','')
    path(c,'Open sign tube accent',[(9.44,-3.755,1.42),(10.29,-3.755,1.42)],.025,white,1)
    return c


def tapered_ribs(c,name,points,radii,phase,base,pale,darkside,sides=16):
    vertices=[];faces=[]; mids=[]
    for j,q in enumerate(points):
        q=Vector(q); v=Vector(points[min(j+1,len(points)-1)])-Vector(points[max(j-1,0)])
        f=v.normalized(); u=f.cross(Vector((0,1,0))).normalized(); w=f.cross(u).normalized()
        for i in range(sides):
            t=2*math.pi*i/sides;rr=radii[j]*(1. if i%2==0 else .87)
            vertices.append(tuple(q+u*(rr*math.cos(t+phase))+w*(rr*math.sin(t+phase))))
    for j in range(len(points)-1):
        for i in range(sides):
            k=(i+1)%sides;faces.append((j*sides+i,j*sides+k,(j+1)*sides+k,(j+1)*sides+i));mids.append([0,2,0,1,0,2,0,1][i%8])
    faces.append(tuple(reversed(range(sides)))); mids.append(0)
    faces.append(tuple((len(points)-1)*sides+i for i in range(sides)));mids.append(1)
    m=bpy.data.meshes.new(name);m.from_pydata(vertices,[],faces);m.update();o=bpy.data.objects.new(name,m);c.objects.link(o)
    for mtl in [base,pale,darkside]:m.materials.append(mtl)
    for poly,mi in zip(m.polygons,mids):poly.material_index=mi;poly.use_smooth=len(poly.vertices)==4
    return o


def cactus():
    c=root_col('Saguaro / desert plant');g=mat('Cactus ribs','52754B');p=mat('Cactus sun-ridge','739555');d=mat('Cactus groove','38553E')
    mar=mat('Bloom warm red','9B3D46',.76);pd=mat('Bloom petals warm pink','D38379',.75); cy=mat('Bloom throat','F9C363',.72)
    tapered_ribs(c,'Cactus trunk',[(0,0,0),(-.012,0,.20),(-.02,.006,1.4),(-.032,0,2.7),(-.085,0,3.59),(-.128,0,4.16),(-.128,0,4.39),(-.12,0,4.49)], [.26,.29,.32,.32,.301,.255,.175,.064], .26,g,p,d)
    tapered_ribs(c,'Western branch',[(-.188,-.01,2.12),(-.46,-.012,2.02),(-.83,-.024,2.04),(-1.07,-.018,2.19),(-1.133,0,2.49),(-1.134,.028,2.91),(-1.147,.038,3.23),(-1.15,.039,3.35),(-1.155,.039,3.41)],[.245,.23,.211,.202,.191,.183,.143,.098,.030],.14,g,p,d)
    tapered_ribs(c,'Eastern branch',[(.20,.036,2.68),(.48,.07,2.53),(.76,.086,2.56),(1.0,.079,2.73),(1.068,.066,3.07),(1.085,.06,3.44),(1.095,.055,3.61),(1.103,.055,3.68)],[.239,.215,.194,.188,.18,.155,.106,.031],.56,g,p,d)
    tapered_ribs(c,'Rear bud',[(.09,.19,1.52),(.18,.37,1.61),(.22,.46,1.83),(.25,.49,2.05),(.255,.5,2.14)],[.156,.140,.127,.098,.03],.3,g,p,d,12)
    for ix, (x,y,z) in enumerate([(-.14,-.035,4.50),(1.112,.028,3.685),(-1.18,.041,3.412)]):
        cyl(c,'Cactus flower cup',(x,y,z+.016),.081,.095,mar,8,b=.023)
        for k in range(5):
            t=2*math.pi*k/5+ix*.28
            cyl(c,'Cactus flower petal',(x+.068*math.cos(t),y+.066*math.sin(t),z+.066),.064,.066,pd,6,(math.cos(t)*.43,math.sin(t)*.43,.88),.009)
        cyl(c,'Cactus pollen centre',(x,y,z+.086),.033,.036,cy,7,b=.008)
    return c


def strata_rock(c,name,x,y,sx,sy,sz,a,seed,colors):
    random.seed(seed);n=9; vv=[]; ff=[]; inds=[]
    ring_h=[(.0,.63),(.135,.96),(.29,1.05),(.45,1.0),(.505,.91),(.61,.86),(.76,.66),(.86,.43),(.91,.18)]
    rel=[random.uniform(.81,1.16) for i in range(n)]; wig=[random.uniform(-.067,.067) for i in range(n)]
    for j,(z,r) in enumerate(ring_h):
        for i in range(n):
            t=2*math.pi*i/n+a; t+=.092*math.sin(i*2.9+j*.75)
            rr=rel[i]*r*(1.+.065*math.sin(j*1.79+i*2.2));u=rr*math.cos(t)*sx;v=rr*math.sin(t)*sy
            w=(z+wig[i]*min(j*.27,1.)+.017*math.sin(i*2+j*1.6))*sz if j else 0.
            vv.append((x+u+.14*sz*z,y+v-.10*sz*z,w))
    for j in range(len(ring_h)-1):
        for i in range(n):
            k=(i+1)%n;ff.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i)); inds.append([2,0,1,1,2,0,3,3][j] if random.random()>.13 else 0)
    ff.append(tuple(range(n-1,-1,-1)));inds.append(2)
    ff.append(tuple((len(ring_h)-1)*n+i for i in range(n)));inds.append(3)
    me=bpy.data.meshes.new(name);me.from_pydata(vv,[],ff);me.update();o=bpy.data.objects.new(name,me);c.objects.link(o)
    for m in colors:me.materials.append(m)
    for f,idx in zip(me.polygons,inds):f.material_index=idx
    return o


def rocks():
    c=root_col('Mesa / weathered sandstone formation')
    colors=[mat(n,col) for n,col in [('Red-brown sandstone','BC7456'),('Warm compressed stratum','CC8766'),('Dark iron stratum','8D5445'),('Sun-bleached upper sandstone','E0A478')]]
    for f in [('Mesa A',-.39,.12,1.91,1.56,2.45,.08,27),('Mesa B',1.25,.30,1.38,1.01,1.64,.19,29),('Fractured toe',-.99,-.92,.94,.71,.93,.49,24),('South fallen fragment',.38,-1.29,.64,.48,.48,.38,26),('North fallen fragment',2.30,-.29,.59,.63,.81,.41,30),('Tiny fragment',-.21,-1.70,.34,.27,.25,.30,22)]:strata_rock(c,*f,colors)
    return c


def export(c,basename):
    # Convert text/curve geometry and bevel it, then merge primitive sets while preserving material names.
    bpy.ops.object.select_all(action='DESELECT')
    for o in c.objects:o.select_set(True)
    o=next(iter(c.objects)); bpy.context.view_layer.objects.active=o
    bpy.ops.object.convert(target='MESH');
    o=next(iter(c.objects));bpy.context.view_layer.objects.active=o
    bpy.ops.object.join();o=bpy.context.object;o.name=basename
    scene.cursor.location=(0,0,0);bpy.ops.object.origin_set(type='ORIGIN_CURSOR',center='MEDIAN')
    bpy.ops.export_scene.gltf(filepath=str(OUT/(basename+'.glb')),export_format='GLB',use_selection=True,export_yup=True,export_materials='EXPORT',export_animations=False,export_cameras=False,export_lights=False)
    return o


def aim(ob,at):
    ob.rotation_euler=(Vector(at)-ob.location).to_track_quat('-Z','Y').to_euler()


def area(name,p,look,power,size,color):
    d=bpy.data.lights.new(name,'AREA');d.energy=power; d.shape='DISK'; d.size=size;d.color=color
    o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=p;aim(o,look)


def previews(st,ca,ro):
    # Render same meshes as the export. Ground and lighting are preview-only.
    ca.location=(12.44,-6.55,0);ro.location=(11.40,3.8,0)
    gallery=root_col('Preview only');ground=mat('Preview dunes','BD855A',.86)
    cube(gallery,'Preview earth',(0,0,-.153),(200,180,.30),ground)
    cam=bpy.data.objects.new('Preview camera',bpy.data.cameras.new('Preview camera'));scene.collection.objects.link(cam);scene.camera=cam
    sun=bpy.data.objects.new('Preview sun',bpy.data.lights.new('Preview sun','SUN')); scene.collection.objects.link(sun)
    sun.data.energy=2.05;sun.data.angle=math.radians(8.0);sun.data.color=(1.,.80,.60);sun.rotation_euler=(math.radians(27),math.radians(-38),math.radians(-30))
    area('Sky bounce',(0,-7.2,12),(0,0,0),710,16,(.71,.85,1.));area('Back edge',(3,5,9),(0,0,0),600,12,(1.,.88,.75))
    w=bpy.data.worlds.new('Dusk fill');scene.world=w;w.use_nodes=True; w.node_tree.nodes.get('Background').inputs[0].default_value=(.51,.62,.78,1);w.node_tree.nodes.get('Background').inputs[1].default_value=.30
    scene.render.engine='CYCLES';scene.cycles.samples=64;scene.cycles.use_denoising=False;scene.cycles.adaptive_threshold=.023
    scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
    scene.render.resolution_x=1024;scene.render.resolution_y=680;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='JPEG';scene.render.image_settings.quality=93
    cam.location=(15.4,-22.2,12.0);cam.data.type='ORTHO';cam.data.ortho_scale=26.0;aim(cam,(2.25,0,2.05));scene.render.filepath=str(OUT/'mesa_27_preview.jpg');bpy.ops.render.render(write_still=True)
    st.hide_render=True;ca.location=(-1.5,0.,0.);ro.location=(2.0,.12,0.)
    scene.render.resolution_x=800;scene.render.resolution_y=590
    cam.location=(7.1,-13.7,6.5);cam.data.ortho_scale=9.4;aim(cam,(.40,0.,1.65));scene.render.filepath=str(OUT/'desert_props_preview.jpg');bpy.ops.render.render(write_still=True)


st=export(station(),'mesa_27_service');ca=export(cactus(),'saguaro_cactus');ro=export(rocks(),'mesa_rock_cluster')
if a.preview:previews(st,ca,ro)
