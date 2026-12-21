"""Three original stylized desert cacti. Run with Blender 4.3: blender -b -P build_cacti.py."""
from pathlib import Path
from math import sin, cos, pi
import math
import random
import bpy
from mathutils import Vector

OUT=Path(__file__).absolute().parent
bpy.ops.wm.read_factory_settings(use_empty=True)
SCENE=bpy.context.scene


def linear(t): return t/12.92 if t<=.04045 else ((t+.055)/1.055)**2.4

def color(name, h):
    m=bpy.data.materials.new(name);m.use_nodes=True
    rgba=[linear(int(h[i:i+2],16)/255) for i in [0,2,4]]+[1.]
    m.diffuse_color=rgba
    shader=m.node_tree.nodes.get('Principled BSDF');shader.inputs['Base Color'].default_value=rgba;shader.inputs['Roughness'].default_value=.79
    return m

pollen=color('Flower centers / apricot','EDAA49');ivory=color('Pale flower petals','F8D398');magenta=color('Rose petals','CE6676')
rose=color('Rose petal shade','A44D63');spine=color('Weathered gold areole','A48750');spine_dark=color('Warm dark spines','775340')


def basis(axis):
    z=Vector(axis).normalized(); right=z.cross(Vector((0,1,0)))
    if right.length<.05:right=z.cross(Vector((1,0,0)))
    x=right.normalized(); y=z.cross(x).normalized()
    return x,y,z


class Model:
    def __init__(self,id):
        self.id=id; self.v=[];self.f=[];self.coloridx=[];self.smooth=[]; self.mats=[]
    def faces(self, newvs, polygons, materialseq, smooth=False):
        offset=len(self.v); self.v.extend([(v[0],v[1],max(0.,v[2])) for v in newvs]);self.f.extend(tuple(i+offset for i in f) for f in polygons)
        for m in materialseq:
            if m not in self.mats: self.mats.append(m)
            self.coloridx.append(self.mats.index(m))
        self.smooth.extend([smooth]*len(polygons))
    def sphere(self,at,s,colors,n=9,rings=6,long_axis=(0,0,1),ang=0,rose=False):
        u,v,w=basis(long_axis);at=Vector(at); rows=[]
        for j in range(1,rings):
            ph=pi*j/rings;row=[]
            for i in range(n):
                th=2*pi*i/n+ang; a=1.+.037*cos(i*2.7+j*.6)
                row.append(at+u*(s[0]*sin(ph)*cos(th)*a)+v*(s[1]*sin(ph)*sin(th)*a)+w*(s[2]*cos(ph)))
            rows.append(row)
        vertices=[q for row in rows for q in row]+[at+w*s[2],at-w*s[2]]; faces=[]; mids=[]
        for j in range(len(rows)-1):
            for i in range(n):
                k=(i+1)%n;faces.append((j*n+i,(j+1)*n+i,(j+1)*n+k,j*n+k));mids.append(colors[(i//4+j//3)%len(colors)])
        top=len(vertices)-2; bot=len(vertices)-1; last=n*(len(rows)-1)
        for i in range(n):
            k=(i+1)%n;faces.append((top,i,k));mids.append(colors[-1]);faces.append((bot,last+k,last+i));mids.append(colors[0])
        self.faces(vertices,faces,mids,True)
    def stem(self, nodes, radii, colors, n=16, seed=0., fluting=.17):
        pts=[Vector(q) for q in nodes]; verts=[]; polygons=[]; m=[]
        for j,p in enumerate(pts):
            U,V,W=basis(pts[min(j+1,len(pts)-1)]-pts[max(j-1,0)])
            for i in range(n):
                angle=2*pi*i/n+seed;rho=radii[j]*(1.-fluting*(i%2))*(1.+.04*sin(3*angle+j*.87))
                verts.append(p+rho*(U*cos(angle)+V*sin(angle)))
        for j in range(len(pts)-1):
            for i in range(n):
                k=(i+1)%n; polygons.append((j*n+i,j*n+k,(j+1)*n+k,(j+1)*n+i));m.append(colors[1 if ((i+1)%5==0) else (2 if i%2 else 0)])
        polygons.extend([tuple(reversed(range(n))),tuple((len(pts)-1)*n+i for i in range(n))]);m.extend([colors[2],colors[1]])
        self.faces(verts,polygons,m,True)
    def thorn(self,p,d,length,r,mtl):
        u,v,w=basis(d);p=Vector(p)
        v0=[p+(u*cos(i*2*pi/3)+v*sin(i*2*pi/3))*r for i in range(3)]+[p+w*length]
        f=[(0,1,3),(1,2,3),(2,0,3),(2,1,0)];self.faces(v0,f,[mtl]*4)
    def bloom(self,at,scale,petal,under=rose,angle=0):
        origin=Vector(at);self.sphere(origin-Vector((0,0,.027*scale)),(.063*scale,.063*scale,.041*scale),[under],7,4)
        for i in range(5):
            t=i*(2*pi/5)+angle; norm=Vector((cos(t),sin(t),.38)); c=origin+Vector((cos(t)*.075,sin(t)*.075,.028))*scale
            self.sphere(c,(.036*scale,.026*scale,.072*scale),[under,petal,petal],7,4,norm)
        self.sphere(origin+Vector((0,0,.056*scale)),(.034*scale,.034*scale,.019*scale),[pollen],7,4)
    def export(self):
        mesh=bpy.data.meshes.new(self.id); mesh.from_pydata(self.v,[],self.f);mesh.validate();mesh.update()
        for m in self.mats:mesh.materials.append(m)
        for p,m,s in zip(mesh.polygons,self.coloridx,self.smooth):p.material_index=m;p.use_smooth=s
        obj=bpy.data.objects.new(self.id,mesh);SCENE.collection.objects.link(obj)
        bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);bpy.context.view_layer.objects.active=obj
        bpy.ops.export_scene.gltf(filepath=str(OUT/(self.id+'.glb')),export_format='GLB',use_selection=True,export_yup=True,export_materials='EXPORT',export_animations=False,export_lights=False,export_cameras=False)
        print(self.id,len(mesh.vertices),len(mesh.polygons),len(mesh.materials))


def opuntia():
    mod=Model('cactus_prickly_pear')
    shades=[color('Opuntia / soft sage','6D8551'),color('Opuntia / fresh paddle','8CA169'),color('Opuntia / dark contact edge','506838')]
    fruit=[color('Opuntia / plum fruit','9C4953'),color('Opuntia / sunlit fruit','C4685E')]
    # Each record: base of paddle, offset to its tip, half-width, half-thickness, broad-face twist.
    plates=[((-.32,0,-.015),(.12,0,.98),.275,.090,-.14),((.18,.05,-.015),(.11,.11,.86),.27,.079,.12),((.63,-.03,-.01),(-.032,-.10,.58),.238,.073,.28),
            ((-.18,0,.77),(-.40,-.01,.71),.285,.088,.12),((-.008,-.015,.82),(.10,-.04,.71),.269,.090,-.22),((.29,.17,.71),(.429,.115,.61),.298,.091,.33),
            ((-.51,.022,1.30),(-.47,-.047,.54),.243,.073,-.23),((.088,-.03,1.37),(-.154,-.118,.548),.233,.073,.39),((.67,.27,1.19),(.409,.08,.56),.251,.081,-.32),
            ((.65,-.13,.46),(.388,-.26,.53),.247,.079,.55),((-.51,.01,1.42),(.18,.22,.52),.211,.064,.66)]
    for i,(stem,v,width,depth,twist) in enumerate(plates):
        q=Vector(stem);d=Vector(v);u,b,n=basis(d);mid=q+d*.51; ra=d.length*.53
        mod.sphere(mid,(width,depth,ra),shades,12,7,d,twist)
        for j in range(3):
            dx=(((i+j*2)%5)-2)*.13*width; zz=((j-1)*.43)*ra
            yy=depth*.95*math.sqrt(max(.1,1.-(zz/ra)**2-(dx/width)**2))
            for side in [-1,1]:
                point=mid+u*dx+n*zz+b*(yy*side);mod.thorn(point,b*side+n*.14,.021,.013,spine)
    for x,y,z,a in [(-1.06,-.045,1.81,.42),(-.10,-.16,1.86,.87),(1.08,.32,1.71,1.64),(1.02,-.40,.929,2.4)]:
        mod.sphere((x,y,z+.053),(.056,.056,.104),fruit,8,5,(.16*sin(a),.12,1),a)
    mod.bloom((.02,-.091,1.81),.83,ivory,spine,.16)
    mod.bloom((.90,.323,1.68),.73,ivory,spine,1.4)
    return mod


def organ_pipe():
    mod=Model('cactus_organ_pipe')
    shades=[color('Organ pipe / blue sage','528077'),color('Organ pipe / lit ribs','76A08D'),color('Organ pipe / recessed ribs','395C58')]
    plants=[(-.54,.02,3.54,.238,-.26,.045),(-.13,-.19,2.76,.188,-.029,-.23),(.27,.20,3.91,.236,.19,.015),(.61,-.08,3.08,.207,.22,-.28),(.07,.53,2.55,.181,.04,.18)]
    heights=[0.,.11,.36,.66,.85,.96,.985,1.]
    sizes=[.77,.96,1.0,1.01,.94,.91,.76,.35]
    for i,(x,y,h,r,tx,ty) in enumerate(plants):
        nodes=[(x+tx*k*k+.049*sin(k*6.8+i)*k,y+ty*k*k,h*k) for k in heights]
        mod.stem(nodes,[r*k for k in sizes],shades,18,i*.23,.17)
        for iz in range(2,8):
            z=h*iz*.113; k=z/h
            cx=x+tx*k*k+.049*sin(k*6.8+i)*k;cy=y+ty*k*k
            for j in range(2):
                t=.43+(j*34-i)*.084 + iz*.08
                mod.thorn((cx+r*cos(t)*.92,cy+r*sin(t)*.92,z),(cos(t),sin(t),.28),.026,.018,spine)
    mod.bloom((.46,.232,3.90),.96,ivory,spine,1.1)
    mod.bloom((-.719,.063,3.46),.72,ivory,spine,.12)
    return mod


def barrel_cluster():
    mod=Model('cactus_blooming_barrels')
    shades=[color('Barrel / gold green ribs','819042'),color('Barrel / sun facing grooves','A4A85A'),color('Barrel / dark contact valleys','526635')]
    plants=[(-.58,.29,1.04,.39,-.06,.02),(.12,.22,1.29,.47,.02,.09),(.67,.15,.82,.309,.06,.02),(-.27,-.28,.70,.34,-.03,-.05),(.39,-.32,.56,.27,.03,-.02),(.91,.42,.49,.219,.075,.0)]
    heights=[0.,.12,.28,.52,.71,.85,.93,.97,1.]
    sizes=[.58,.81,.97,1.00,.97,.86,.68,.44,.144]
    for i,(x,y,h,r,tx,ty) in enumerate(plants):
        nodes=[(x+tx*k,y+ty*k,h*k) for k in heights]
        mod.stem(nodes,[r*k for k in sizes],shades,18,i*.15,.22)
        for m in [2,3,4,5,6]:
            high=heights[m];rad=r*sizes[m]
            for j in range(5):
                a=2*pi*j/5+i*.13;d=(cos(a),sin(a),.47)
                mod.thorn((x+tx*high+rad*cos(a)*.95,y+ty*high+rad*sin(a)*.95,high*h),d,.060 if i<3 else .039,.013,spine if (m+j)%3 else spine_dark)
        if i in [0,1,2,3,4]: mod.bloom((x+tx,y+ty,h-.018),[.80,1.22,.84,.83,.62][i],magenta,rose,i*.64)
    return mod


for model in [opuntia(),organ_pipe(),barrel_cluster()]: model.export()
