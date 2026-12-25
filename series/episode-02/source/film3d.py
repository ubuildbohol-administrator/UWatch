import bpy,sys,math,random
from mathutils import Vector
A=sys.argv[sys.argv.index('--')+1:];SHOT=A[0];N=int(A[1]);OUT=A[2];STILL=[int(x) for x in A[3:]]
D=bpy.data;C=bpy.context;bpy.ops.wm.read_factory_settings(use_empty=True);S=bpy.context.scene;R=random.Random(3)
C.preferences.edit.keyframe_new_interpolation_type='LINEAR'
ez=lambda p:1-(1-min(max(p,0),1))**3
sm=lambda p:(lambda q:q*q*(3-2*q))(min(max(p,0),1))
def mat(n,col,rough=.5,metal=0.):
    m=D.materials.new(n);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=(*col,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal;return m
def wood(n,a,b,rough,scale):
    m=mat(n,a,rough);t=m.node_tree;L=t.links;co=t.nodes.new('ShaderNodeTexCoord');mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=scale;nz=t.nodes.new('ShaderNodeTexNoise');nz.inputs['Scale'].default_value=3;nz.inputs['Detail'].default_value=9;nz.inputs['Distortion'].default_value=.6
    r=t.nodes.new('ShaderNodeValToRGB');r.color_ramp.elements[0].color=(*a,1);r.color_ramp.elements[1].color=(*b,1);r.color_ramp.elements[0].position=.35;r.color_ramp.elements[1].position=.68;p=t.nodes['Principled BSDF'];bu=t.nodes.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.12
    L.new(co.outputs['Object'],mp.inputs[0]);L.new(mp.outputs[0],nz.inputs['Vector']);L.new(nz.outputs[0],r.inputs[0]);L.new(r.outputs[0],p.inputs['Base Color']);L.new(nz.outputs[0],bu.inputs['Height']);L.new(bu.outputs[0],p.inputs['Normal']);return m
def paper(name,mark=None):
    """page material; mark=(f0,f1) sweeps a red highlighter along the headline between two frames"""
    m=mat(name+str(len(D.materials)),(1,1,1),.85);t=m.node_tree;L=t.links;p=t.nodes['Principled BSDF'];im=t.nodes.new('ShaderNodeTexImage');im.image=D.images.load(f'//pages/{name}.png' if D.filepath else bpy.path.abspath(ROOT+f'/pages/{name}.png'),check_existing=True);src=im.outputs[0]
    if mark:
        k=t.nodes.new('ShaderNodeTexImage');k.image=D.images.load(ROOT+f'/pages/{name}_m.png',check_existing=True);k.image.colorspace_settings.name='Non-Color';k.interpolation='Closest'
        lt=t.nodes.new('ShaderNodeMath');lt.operation='LESS_THAN';mx=t.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.blend_type='MULTIPLY';mx.inputs['B'].default_value=(.86,.045,.05,1) if False else (1,.1,.12,1)
        L.new(k.outputs[0],lt.inputs[0]);v=lt.inputs[1];v.default_value=-.01;v.keyframe_insert('default_value',frame=mark[0]);v.default_value=.945;v.keyframe_insert('default_value',frame=mark[1])
        L.new(lt.outputs[0],mx.inputs['Factor']);L.new(src,[i for i in mx.inputs if i.name=='A' and i.type=='RGBA'][0])
        [i for i in mx.inputs if i.name=='B' and i.type=='RGBA'][0].default_value=(.92,.10,.12,1);src=[o for o in mx.outputs if o.type=='RGBA'][0]
    L.new(src,p.inputs['Base Color']);return m
ROOT=bpy.path.abspath('//') or '.'
import os;ROOT=os.getcwd().replace('\\','/')
def sheet(name,m,w=1.5,h=2.,nx=30,ny=40,curl=.035):
    V=[];F=[]
    for j in range(ny+1):
        for i in range(nx+1):V.append(((i/nx-.5)*w,(j/ny-.5)*h,0))
    for j in range(ny):
        for i in range(nx):a=j*(nx+1)+i;F.append((a,a+1,a+nx+2,a+nx+1))
    me=D.meshes.new(name);me.from_pydata(V,[],F);uv=me.uv_layers.new()
    for l in me.loops:x,y,_=V[l.vertex_index];uv.data[l.index].uv=(x/w+.5,y/h+.5)
    me.polygons.foreach_set('use_smooth',[True]*len(F));me.materials.append(m);o=D.objects.new(name,me);S.collection.objects.link(o)
    ph=R.random()*6;o.shape_key_add(name='Basis');rest=o.shape_key_add(name='rest');bent=o.shape_key_add(name='bent')
    for i,(x,y,_) in enumerate(V):
        u,v=x/w*2,y/h*2;e=max(abs(u)**5*(.5+.5*math.sin(ph+y*2)),abs(v)**7*(.5+.5*math.cos(ph+x*2)))
        rest.data[i].co=(x,y,curl*e+.006*math.sin(x*5+ph)*math.sin(y*4)+.012*math.exp(-(y/.05)**2));bent.data[i].co=(x*.93,y,.30*(u*u)+.10*math.sin(y*2.4+ph)*u+.12*v*v)
    rest.value=.9;bent.value=.1;return o
def bake(o,fn,n=None):
    for f in range(0,(n or N)+2):
        r=fn(f)
        for k,v in r.items():
            if k=='bent':
                b=o.data.shape_keys.key_blocks;b['bent'].value=v;b['rest'].value=1-v
                for q in('bent','rest'):b[q].keyframe_insert('value',frame=f)
            else:setattr(o,k,v);o.keyframe_insert(k,frame=f)
def drop(o,f0,x,y,z,rz,dur=9,spin=.9,fromz=2.6,side=0.):
    """fall, slap down, settle"""
    def fn(f):
        p=(f-f0)/dur;q=min(max(p,0),1);e=q**1.7;s=max(f-f0-dur,0);w=math.exp(-s*.45)*math.cos(s*1.1) if p>=1 else 1-e*.2
        return dict(location=(x+side*(1-e),y+.5*(1-e),z+fromz*(1-e)+(.0 if p<1 else .02*max(w,0))),rotation_euler=((1-e)*.9,(1-e)*.35,rz+(1-e)*spin),bent=(max(1-e*.75,0) if p<1 else .25*max(w,0)),hide_render=f<f0)
    bake(o,fn)
def lathe(name,prof,m,n=64):
    V=[];F=[]
    for r,z in prof:
        for k in range(n):a=2*math.pi*k/n;V.append((r*math.cos(a),r*math.sin(a),z))
    for j in range(len(prof)-1):
        for k in range(n):F.append((j*n+k,j*n+(k+1)%n,(j+1)*n+(k+1)%n,(j+1)*n+k))
    F.append(tuple(range(n))[::-1]);F.append(tuple(range((len(prof)-1)*n,len(prof)*n)))
    me=D.meshes.new(name);me.from_pydata(V,[],F);me.polygons.foreach_set('use_smooth',[True]*len(F));me.materials.append(m);o=D.objects.new(name,me);S.collection.objects.link(o)
    b=o.modifiers.new('b','BEVEL');b.width=.006;b.segments=3;b.limit_method='ANGLE';o.modifiers.new('w','WEIGHTED_NORMAL');return o
def gavel(s=1.):
    w=wood('gv',(.045,.014,.006),(.16,.055,.022),.22,(2,2,14));br=mat('brass',(.75,.5,.2),.25,1)
    r=D.objects.new('gavel',None);S.collection.objects.link(r)
    h=lathe('head',[(.0,-.42),(.17,-.42),(.2,-.39),(.2,-.33),(.165,-.30),(.165,-.27),(.19,-.24),(.2,-.1),(.2,.1),(.19,.24),(.165,.27),(.165,.30),(.2,.33),(.2,.39),(.17,.42),(.0,.42)],w)
    bd=lathe('band',[(.203,-.05),(.207,-.045),(.207,.045),(.203,.05)],br)
    k=lathe('handle',[(.0,0),(.05,0),(.052,.25),(.042,.45),(.05,.9),(.07,1.3),(.078,1.6),(.06,1.78),(.035,1.83),(.0,1.84)],w);k.rotation_euler=(0,math.pi/2,0)
    for o in(h,bd,k):o.parent=r
    r.scale=(s,)*3;return r
def block():
    w=wood('bk',(.05,.016,.007),(.15,.05,.02),.45,(6,6,6));return lathe('block',[(.0,0),(.52,0),(.55,.03),(.55,.07),(.5,.1),(.46,.12),(.46,.16),(.44,.18),(.0,.18)],w)
def area(loc,tgt,size,e,col=(1,1,1)):
    l=D.lights.new('a','AREA');l.size=size;l.energy=e;l.color=col;o=D.objects.new('a',l);o.location=loc;o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();S.collection.objects.link(o);return o
def camera(fn,lens=50,fstop=.35):
    c=D.cameras.new('c');c.lens=lens;c.dof.use_dof=True;c.dof.aperture_fstop=fstop;o=D.objects.new('c',c);S.collection.objects.link(o);S.camera=o
    for f in range(N+2):
        loc,tgt,foc,roll=fn(f);q=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler();q.rotate_axis('Z',roll);o.location=loc;o.rotation_euler=q;c.dof.focus_distance=(Vector(foc)-Vector(loc)).length
        o.keyframe_insert('location',frame=f);o.keyframe_insert('rotation_euler',frame=f);c.dof.keyframe_insert('focus_distance',frame=f)
def desk(m=None):
    bpy.ops.mesh.primitive_plane_add(size=30);o=C.object;o.data.materials.append(m or wood('desk',(.012,.006,.004),(.05,.024,.013),.32,(.5,5,1)));return o
def stack(m,n,x,y,rz,z=0):
    for i in range(n):o=sheet('u',m,curl=.02);o.location=(x+R.uniform(-.02,.02),y+R.uniform(-.02,.02),z+.004+i*.012);o.rotation_euler=(0,0,rz+R.uniform(-.02,.02))
w=D.worlds.new('w');S.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(.01,.012,.016,1);w.node_tree.nodes['Background'].inputs[1].default_value=1
def shake(f,f0,a):s=f-f0;return 0 if s<0 else a*math.exp(-s*.35)*math.sin(s*2.3)
if SHOT=='press':
    steel=mat('steel',(.42,.42,.44),.28,1);dk=mat('dk',(.03,.03,.035),.5,.8)
    for i in range(18):
        o=lathe('r',[(.11,-1.25),(.11,1.25)],steel,40);o.location=(0,-3+i*.42,-.13);b=(lambda f:dict(rotation_euler=(0,math.pi/2,0)));o.rotation_euler=(0,math.pi/2,0)
    for x in(-1.3,1.3):bpy.ops.mesh.primitive_cube_add(size=1,location=(x,1,-.1));q=C.object;q.scale=(.1,12,.36);q.data.materials.append(dk)
    ms=[paper(p) for p in('p5','p1','p6')];n=26;gap=.62;v=.075
    for i in range(n):
        o=sheet('n',ms[i%3],curl=.02,nx=14,ny=20);dx,dr=R.uniform(-.03,.03),R.uniform(-.03,.03);y0=-3.4+i*gap
        def fn(f,y0=y0,dx=dx,dr=dr,i=i):y=(y0-f*v+3.4)%(n*gap)-3.4;return dict(location=(dx,y,.05+.012*math.sin(f*1.7+i)),rotation_euler=(.10,0,dr))
        bake(o,fn)
    area((-2.6,1.5,2.6),(0,1,0),1.2,170,(1,.95,.88));area((2.8,4.5,1.6),(0,1.5,0),1.,170,(.75,.86,1));area((0,9,2.5),(0,2,0),2,300)
    camera(lambda f:((-.75+.3*f/N,-2.7+.3*f/N,1.75-.2*f/N),(.05,-.15,0),(0,-.7,.05),-.07),30,.45)
elif SHOT=='desk':
    desk();b2=int(A[3]);STILL=STILL[1:];stack(paper('p5'),4,-2.05,.95,.32);stack(paper('p6'),3,2.02,-.35,-.2)
    g=gavel(.62);g.location=(1.25,1.62,.13);g.rotation_euler=(math.pi/2,0,2.3)
    o1=sheet('A',paper('p2',(16,52)));drop(o1,-3,0,0,.075,-.05);o2=sheet('B',paper('p4',(b2+13,b2+58)));drop(o2,b2,.13,-.03,.10,.07,8,-1.1,2.6,1.2)
    area((-2.4,2.6,2.6),(0,.4,0),.9,150,(1,.93,.84));area((3.2,1.5,1.4),(0,.2,0),1.6,45,(.7,.83,1));area((0,-3,3.5),(0,0,0),3,26)
    def cam(f):
        s=shake(f,6,.035)+shake(f,b2+8,.05);u=f/N
        if f<b2:p=sm(f/b2);return (.75-.55*p,-1.95+.75*p,2.05-.35*p+s),(.02,.34+.04*p,.06),(0,.42,.08),-.06+.04*p
        p=(f-b2)/(N-b2);return (-.5+.45*p,-1.55+.35*ez(p),2.15-.38*ez(p)+s),(.12,.30+.04*p,.08),(.12,.4,.1),.07-.05*p
    camera(cam,44,.42)
elif SHOT=='spin':
    o=sheet('A',paper('p1',(26,58)),curl=.02);k=20
    def fn(f):
        e=sm(min(f/k,1))**.8;s=max(f-k,0);z=-26+24.75*e+.004*s
        return dict(location=(.0,-.40*e,z),rotation_euler=(.55*(1-e),-.5*(1-e),(1-e)*math.pi*5+.05-.0006*s),bent=.35*(1-e))
    bake(o,fn);
    for rot,e,c in(((.5,-.5,0),2.6,(1,.95,.88)),((-.3,.8,0),.8,(.75,.86,1))):
        l=D.lights.new('s','SUN');l.energy=e;l.color=c;q=D.objects.new('s',l);q.rotation_euler=rot;S.collection.objects.link(q)
    camera(lambda f:((0,0,1.25+shake(f,k,.05)),(0,.0,-1),(0,0,-1.25 if f>k-3 else -26+24.75*sm(f/k)**.8),0),40,1.4)
elif SHOT=='glide':
    desk();stack(paper('p2'),4,-1.75,.4,.3);stack(paper('p5'),4,1.8,.2,-.25);g=gavel(.62);g.location=(.95,1.5,.13);g.rotation_euler=(math.pi/2,0,2.5)
    o=sheet('A',paper('p3',(int(A[3]),int(A[3])+34)));o.location=(0,0,.01);STILL=STILL[1:]
    area((-2.4,2.6,2.2),(0,.4,0),.9,150,(1,.93,.84));area((3.2,1.5,1.4),(0,.2,0),1.6,60,(.7,.83,1));area((0,-3,3.5),(0,0,0),3,26)
    def cam(f):p=sm(f/N);x=-.42+.42*p;return (x-.25*(1-p),-1.05-.35*p,.62+1.0*p),(x+.05,.42,.02),(x,.42,.02),.10*(1-p)
    camera(cam,42,.35)
elif SHOT=='heads':
    desk();P=[('p6',-.95,.62,.10),('p4',.98,.52,-.08),('p3',-.88,-.75,-.07),('p5',.93,-.82,.09)];st=int(A[3]);STILL=STILL[1:]
    for i,(p,x,y,r) in enumerate(P):f0=-4+i*st;o=sheet(p,paper(p,(f0+11,f0+30)));drop(o,f0,x,y+.0,.01+i*.02,r,9,(-1)**i*2.4,3.0,(-1)**i*1.2)
    area((-2.8,2.8,3.2),(0,.4,0),1.2,300,(1,.94,.86));area((3.5,1,2.4),(0,0,0),1.6,90,(.7,.83,1));area((0,-3.5,4),(0,0,0),3,60)
    camera(lambda f:((.25-.35*f/N,-1.05,3.75+.3*ez(f/N)+sum(shake(f,5+i*st,.045) for i in range(4))),(0,.33,0),(0,.4,.05),.05-.05*f/N),40,1.2)
elif SHOT in('gavel','end'):
    desk(wood('d2',(.014,.006,.004),(.05,.02,.011),.18,(.5,5,1)));b=block();g=gavel(1.);hit=int(A[3]) if SHOT=='gavel' else -99;STILL=STILL[1:] if SHOT=='gavel' else STILL
    for i in range(3):o=sheet('u',paper('p5'),curl=.03);o.location=(-1.75,2.0,.005+i*.013);o.rotation_euler=(0,0,.45+.03*i)
    # the head faces down; it swings about the end of the handle
    def fn(f):
        if SHOT=='end':a=.0
        else:
            p=f/hit;a=(.26+.24*sm(p/.68) if p<.72 else .50*(1-((p-.72)/.28)**2.2)) if f<hit else .035*math.exp(-(f-hit)*.16)*abs(math.sin((f-hit)*.42))
        L=1.75;return dict(location=(L-L*math.cos(a),0,.18+.42+L*math.sin(a)),rotation_euler=(0,a,0))
    bake(g,fn)
    area((-2.2,-1.2,2.8),(0,0,.4),.7,130,(1,.9,.78));area((2.6,2.2,2.6),(0,0,.4),1.,110,(.72,.85,1));area((-3,3,1),(0,0,.3),1.4,40)
    if SHOT=='gavel':camera(lambda f:((-1.9+.3*f/N,-2.35+.2*f/N,.75+.1*f/N+shake(f,hit,.05)),(.12,0,.42+shake(f,hit,.03)),(-.1,-.15,.4),-.05),50,.3)
    else:camera(lambda f:((-1.5+.55*f/N,-3.1+.25*f/N,1.0),(1.15,0,.40),(-.05,-.18,.5),0),42,.3)
S.render.engine='BLENDER_EEVEE';e=S.eevee;e.taa_render_samples=40;e.use_raytracing=True;e.use_shadows=True
S.render.use_motion_blur=True;S.render.motion_blur_shutter=.5
S.render.resolution_x,S.render.resolution_y=1920,1080;S.render.fps=30;S.view_settings.view_transform='AgX';S.view_settings.look='AgX - Medium High Contrast'
S.render.image_settings.file_format='JPEG';S.render.image_settings.quality=95
if STILL:
    S.render.resolution_percentage=50
    for f in STILL:S.frame_set(f);S.render.filepath=f'{ROOT}/out/3d_{SHOT}_{f}.jpg';bpy.ops.render.render(write_still=True)
else:S.frame_start,S.frame_end=0,N-1;S.render.filepath=f'{ROOT}/shots/{OUT}/';os.makedirs(S.render.filepath,exist_ok=True);bpy.ops.render.render(animation=True)
