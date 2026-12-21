"""Generate 3 original desert sandstone variants, one textureless surface each.
blender -b -t 2 -P generate_rocks.py -- /absolute/output/folder
Coordinates before export and in Godot: x width, y up, z depth. Ground y=0.
"""
import bpy,bmesh, math, sys, os, random
from math import sin,cos,tau,pi
OUT=os.path.abspath(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else os.path.dirname(__file__)
os.makedirs(OUT,exist_ok=True)
def blender(v):return (v[0],-v[2],v[1])
def lin(s):
 srgb=[int(s[i:i+2],16)/255 for i in (0,2,4)]
 linear=[(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in srgb]
 # In GL Compatibility vertex tints render darker than the neighbouring base
 # material. Wider values calibrated beside the existing Mesa rock family.
 return [.38*linear[k]+.62*srgb[k] for k in range(3)]
PALETTE=[lin(q) for q in ['A76851','BC7456','C77F5D','CE8D66','DB986D','E0A478','8D5445','AA6549','C48A6B']]
def paint(i,s):
 c=PALETTE[i];return tuple(max(.0,min(1,k*s)) for k in c)+(1.,)
class Rock:
 def __init__(self):self.v=[];self.f=[];self.t=[]
 def point(self,p):self.v.append(blender(p));return len(self.v)-1
 def tri(self,a,b,c,palette,fade):self.f.append((a,b,c));self.t.append(paint(palette,fade))
 def formation(self,spots,origin=(0,0),yaw=0,n=9,seed=1,face_t=.20,top=5):
  # sections describe y, x-radius, z-radius, local shift x/z and colour of
  # the band below. Angular stations persist across layers (erosion grooves).
  rng=random.Random(seed);rb=[]
  sector=[(tau*(i+rng.uniform(-.17,.17))/n,rng.uniform(.78,1.14),rng.uniform(-1,1)) for i in range(n)]
  for j,(y,wx,wz,sx,sz,pal) in enumerate(spots):
   row=[]
   for i,(a,r,f) in enumerate(sector):
    start=r*(1.+face_t*.11*sin(i*1.7+j*.71)+face_t*.13*cos(i*2.7+j*1.24))
    x=sx+cos(a+face_t*.11*sin(j*.81))*wx*start
    z=sz+sin(a+face_t*.087*cos(j*.72))*wz*start
    v=y if not j else y+face_t*min(wx,wz)*(.60*f+.40*sin(i*.72+j*.91))
    row.append(self.point((origin[0]+x*cos(yaw)+z*sin(yaw),max(0.,v),origin[1]-x*sin(yaw)+z*cos(yaw))))
   rb.append(row)
  for j in range(len(rb)-1):
   color=spots[j+1][5]; a,b=rb[j],rb[j+1]
   for i in range(n):
    k=(i+1)%n;var=.88+.22*rng.random();effect=.90+.18*rng.random()
    if (i+j)%3!=0:
     self.tri(a[i],a[k],b[k],color,var);self.tri(a[i],b[k],b[i],color,effect*var)
    else:
     self.tri(a[i],a[k],b[i],color,var);self.tri(a[k],b[k],b[i],color,effect*var)
  # A broken, faceted cap and sealed flat footprint keep each prefab grounded.
  yy,wx,wz,sx,sz,pal=spots[-1]
  top_i=self.point((origin[0]+sx*cos(yaw)+sz*sin(yaw)+wx*.13, yy+min(wx,wz)*.13, origin[1]-sx*sin(yaw)+sz*cos(yaw)-wz*.11))
  low_i=self.point((origin[0],0.,origin[1]))
  for i in range(n):
   k=(i+1)%n;self.tri(rb[-1][i],rb[-1][k],top_i,top,.89+.18*rng.random());self.tri(rb[0][k],rb[0][i],low_i,0,.81+.12*rng.random())

def mat():
 m=bpy.data.materials.new('Mesa Sandstone / vertex colours');m.use_nodes=True
 node=m.node_tree.nodes.get('Principled BSDF');node.inputs['Roughness'].default_value=.92;node.inputs['Base Color'].default_value=(1,1,1,1)
 vc=m.node_tree.nodes.new('ShaderNodeVertexColor');vc.layer_name='SandstoneTone';m.node_tree.links.new(vc.outputs['Color'],node.inputs['Base Color'])
 return m

def export(name,r):
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
 me=bpy.data.meshes.new(name);me.from_pydata(r.v,[],r.f);me.update()
 # Recalculate winding without reordering face/colour identities.
 bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
 obj=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(obj)
 me.materials.append(mat());a=me.color_attributes.new(name='SandstoneTone',type='BYTE_COLOR',domain='CORNER')
 me.color_attributes.active_color_index=0
 for face in me.polygons:
  c=r.t[face.index]
  for i in face.loop_indices:a.data[i].color=c
 bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,name+'.glb'),export_format='GLB',export_apply=True,export_yup=True,export_animations=False,export_cameras=False,export_lights=False,export_image_format='NONE',export_vertex_color='ACTIVE')
 print('ROCK',name,os.path.getsize(os.path.join(OUT,name+'.glb')),'triangles',len(r.f),flush=True)

def shelf():
 a=Rock()
 # Broad wave-cut slab with asymmetrical foot, two dark thin bands and shifted top.
 a.formation([(0,2.44,1.18,.0,.10,0),(.21,2.59,1.34,.0,.10,7),(.38,2.70,1.48,-.10,.10,1),(.48,2.48,1.37,-.29,.04,6),(.67,2.55,1.32,-.02,.08,2),(.84,2.45,1.20,.12,.02,3),(.93,2.31,1.11,.16,-.02,6),(1.10,2.15,1.04,.23,-.073,3),(1.34,1.92,.88,.36,-.166,4)],n=11,seed=91,face_t=.22)
 a.formation([(0,1.03,.58,0,.01,0),(.123,1.16,.65,.0,.04,1),(.244,1.02,.62,.042,.0,7),(.326,.914,.493,.049,-.016,6),(.46,.79,.407,.07,-.04,3)],origin=(-1.5,1.19),yaw=-.22,n=9,seed=15,face_t=.20)
 a.formation([(0,.64,.41,0,0,0),(.128,.77,.41,0,.0,1),(.248,.62,.389,-.05,-.03,7),(.376,.47,.29,-.10,-.01,4)],origin=(1.87,-1.03),yaw=.38,n=7,seed=19,face_t=.32)
 return a

def spire():
 a=Rock()
 # Uneven free-standing erosion pillar: stout dark plinth, steep exposed stem,
 # perched lighter overhang with a distinctive lopsided shoulder.
 a.formation([(0,1.12,.91,0.,.04,0),(.294,1.24,1.00,-.12,.04,7),(.699,1.11,.89,-.06,.08,1),(.948,.983,.783,.02,.1,3),(1.12,.784,.63,.11,.06,6),(1.46,.780,.610,.16,.03,2),(1.965,.637,.532,.209,-.042,3),(2.32,.619,.498,.28,-.10,7),(2.48,.729,.509,.39,-.17,6),(2.69,.998,.572,.52,-.193,2),(2.91,1.022,.588,.54,-.22,4),(3.12,.813,.501,.64,-.25,3),(3.32,.474,.354,.68,-.22,4)],n=10,seed=34,face_t=.27)
 a.formation([(0,.72,.72,0.,0.,0),(.20,.80,.695,0.,.019,7),(.34,.685,.575,.05,.058,1),(.62,.584,.449,.079,.087,3),(.92,.390,.307,.14,.12,4)],origin=(-.95,.28),yaw=-.28,n=8,seed=28,face_t=.33)
 a.formation([(0,.34,.27,0,0,0),(.106,.39,.315,0.,0.,1),(.239,.298,.23,.038,-.03,6),(.396,.236,.195,.074,-.05,3)],origin=(.79,.96),yaw=.19,n=7,seed=39,face_t=.24)
 return a

def chipfield():
 a=Rock()
 # Two oblong separated sedimentary splits and a diagonal chip trail. Flatter,
 # asymmetrically laid pieces, intentionally empty interstices under the wheels.
 a.formation([(0,1.02,.52,0,0,0),(.125,1.14,.59,-.079,-.04,7),(.255,1.05,.545,-.018,.0,2),(.405,.79,.414,.105,.034,3),(.462,.61,.298,.178,.038,5)],origin=(-.97,.214),yaw=-.28,n=9,seed=60,face_t=.29)
 a.formation([(0,.81,.441,0,0,0),(.095,.93,.511,-.018,.045,2),(.189,.81,.409,.021,0.,7),(.302,.64,.296,.074,-.015,4)],origin=(.88,-.213),yaw=.485,n=8,seed=73,face_t=.25)
 for i,(x,z,rx,rz,h) in enumerate([(-1.85,.99,.25,.19,.105),(-1.47,1.05,.37,.22,.187),(-.83,1.02,.22,.22,.143),(-.44,1.12,.30,.166,.117),(.054,.813,.30,.15,.126),(.444,.561,.22,.188,.095),(1.433,.489,.36,.25,.155),(1.66,.08,.23,.13,.087),(1.74,-.32,.16,.12,.078),(-.536,-.456,.229,.164,.081),(.06,-.55,.137,.108,.073),(-.301,-.88,.18,.097,.083)]):
  a.formation([(0,rx*.83,rz*.83,0,0,0),(h*.46,rx,rz,0.,.0,1+(i%3)),(h,rx*.69,rz*.69,.027,.02,4)],origin=(x,z),yaw=1.41*sin(i*2.38),n=5+i%2,seed=111+i*13,face_t=.38,top=4 if i%4==0 else 5)
 return a
if __name__=='__main__':
 export('sandstone_layered_shelf',shelf());export('sandstone_erosion_spire',spire());export('sandstone_chip_field',chipfield())
