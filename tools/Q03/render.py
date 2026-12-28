"""Desktop OpenGL review images from emitted caches. Only the chart uses vertical exaggeration."""
import base64,io,sys
from PIL import Image,ImageDraw,ImageFont
import moderngl as gl
from check import decode,rows
from survey import *
out=Path(sys.argv[1]);out.mkdir(exist_ok=True)
ctx=gl.create_standalone_context()
data=[]
for group,k,c,t in decode():
    v=t.reshape(-1,6).copy()
    v[:,:3]-=origin
    data.append(np.column_stack([v,np.tile(np.array(c)/255,(len(v),1))]))
buf=ctx.buffer(np.concatenate(data).astype('f4').tobytes())
def unit(a):return a/np.linalg.norm(a)
def view(eye,az,tilt):
    h,v=np.radians([az,tilt])
    f=np.array([np.sin(h)*np.cos(v),np.sin(v),-np.cos(h)*np.cos(v)])
    r=np.array([np.cos(h),0,np.sin(h)])
    up=np.cross(r,f)
    m=np.eye(4);m[:3,:3]=[r,up,-f];m[:3,3]=-m[:3,:3]@eye
    return m
def ortho(w,h):return np.diag([2/w,2/h,-.002,1])
def fbytes(m):return m.T.astype('f4').tobytes()
sun=ortho(446,446)@view(np.array([0,0,0]),37,-42)
depth=ctx.depth_texture((4096,4096));depth.compare_func=''
depth.repeat_x=depth.repeat_y=False
target=ctx.framebuffer(depth_attachment=depth)
shadow=ctx.program(vertex_shader="""#version 330
in vec3 pos;uniform mat4 sun;void main(){gl_Position=sun*vec4(pos,1);}""",fragment_shader="""#version 330
void main(){}""")
shadow['sun'].write(fbytes(sun))
ctx.enable(gl.DEPTH_TEST)
target.use();target.clear(depth=1)
ctx.vertex_array(shadow,[(buf,'3f 24x','pos')]).render()
program=ctx.program(vertex_shader="""#version 330
in vec3 pos,n,col;uniform mat4 proj,sun;out vec3 N,C,P,S;
void main(){gl_Position=proj*vec4(pos,1);N=n;C=col;P=pos;S=(sun*vec4(pos,1)).xyz*.5+.5;}""",
fragment_shader="""#version 330
uniform sampler2D dep;in vec3 N,C,P,S;out vec4 color;
void main(){
 float light=max(0,dot(N,normalize(vec3(-.447,.669,.594))));
 float occlusion=0.;
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
 float z=texture(dep,S.xy+vec2(i,j)/4096.).r;
 occlusion+=smoothstep(.00007,.00036,S.z-z)/9.;
 }
 float grain=fract(sin(dot(floor(P.xz*12.),vec2(12.9898,78.233)))*43758.5453);
 vec3 c=C*(vec3(.65,.69,.76)+vec3(.65,.59,.48)*light*(1.-occlusion))*(.96+.08*grain);
 color=vec4(mix(c,vec3(.79,.85,.88),smoothstep(45.,350.,gl_FragCoord.w>1.001e-3?1./gl_FragCoord.w:0.)*.55),1.);
}""")
vao=ctx.vertex_array(program,[(buf,'3f 3f 3f','pos','n','col')])
program['sun'].write(fbytes(sun));depth.use(0);program['dep']=0
ctx.enable(gl.CULL_FACE)
shots=[];cams=[]
def render(name,title,eye,az,tilt,w=1440,h=810,extent=0,fov=65):
    if extent:M=ortho(extent,extent*h/w)
    else:
        d=1/math.tan(math.radians(fov/2))
        M=np.array([[d*h/w,0,0,0],[0,d,0,0],[0,0,-1.00032,-.16003],[0,0,-1,0]])
    mat=M@view(np.array(eye)-origin,az,tilt)
    program['proj'].write(fbytes(mat))
    fbo=ctx.simple_framebuffer((2*w,2*h));fbo.use();fbo.clear(.76,.84,.89,1,depth=1)
    depth.use(0);vao.render()
    img=Image.frombytes('RGB',fbo.size,fbo.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((w,h),Image.Resampling.LANCZOS)
    fbo.release()
    cams.append([name,*eye,az,tilt,w,h,extent,fov if not extent else ''])
    img.save(out/(name+'.webp'),quality=92)
    shots.append((name,title))
def eye(name,title,k,b,az=None):
    l=lines[k];x,z=l.interpolate(b).coords[0];u,v=l.interpolate(b+.6).coords[0]
    render(name,title,[x,Y(x,z)+1.65,z],math.degrees(math.atan2(u-x,z-v))%360 if az is None else az,-4,fov=59)
render('district','Kirova looking northeast  /  orthographic',origin,25,-51,1600,1100,468)
eye('east','East toward Proletarskaya  /  1.65 m',132737938,108)
eye('west','West toward SKhT  /  1.65 m',132733471,111)
eye('walk','Median walk  /  1.65 m',128818929,201,106.78)
eye('south','Proletarskaya looking south  /  1.65 m',46033695,34)
render('plan','North up  /  300 m square',origin,0,-90,1200,1200,300)
for i in range(3):
    for j in range(3):
        x=x0+50+j*100;z=z0+50+i*100;sec=sector(x,z)
        render(sec+'-map',sec+'  /  100 m square',np.array([x,37,z]),0,-90,720,720,100)
        box=s.box(x-48,z-48,x+48,z+48)
        key=max((k for k in lines if k!=274483442),key=lambda k:lines[k].intersection(box).length)
        cut=lines[key].intersection(box)
        p=cut.interpolate(.21,normalized=True)
        eye(sec+'-eye',sec+'  /  '+names[key]+'  /  1.65 m',key,lines[key].project(p))
table('cameras.csv','file,X,Y,Z,azimuth,pitch,width_px,height_px,ortho_width_m,vertical_fov_deg',cams)
fontdir=Path('C:/Windows/Fonts')
def text(d,xy,st,n,col='#233b3d',bold=False):
    d.text(xy,st,fill=col,font=ImageFont.truetype(str(fontdir/('segoeuib.ttf' if bold else 'segoeui.ttf')),n))
def equal_profiles():
    image=Image.new('RGB',(1500,870),'#f7f6ef');d=ImageDraw.Draw(image)
    text(d,(60,35),'Q03    /    Equal-scale side profiles',42,bold=True)
    text(d,(60,100),'One metre = four pixels on both axes. Terrarium preview along road centre lines. Heights H in metres.',22)
    for i,k in enumerate([132737938,132733471,46033695]):
        z=193+i*200
        text(d,(61,z),names[k]+'    /    '+['from west edge','from east edge','from north edge'][i],24,bold=True)
        for h in [75,85]:
            y=z+52+(85-h)*4
            d.line((116,y,1370,y),'#b4c8bc',1);text(d,(68,y-12),str(h),17)
        for b in range(0,301,50):text(d,(115+b*4,z+105),str(b)+' m',16)
        pts=[(116+4*float(r['chainage_m']),z+52+4*(85-float(r['preview_H']))) for r in rows(doc/'profiles.csv') if int(r['way'])==k]
        d.line(pts,'#1a6159',3,joint='curve')
    text(d,(60,778),'Model geometry only. The narrow elevation range is shown at true aspect ratio.',22,bold=True)
    image.save(out/'side.webp',lossless=True);shots.insert(1,('side','Side profiles  /  1:1'))
def charts():
    image=Image.new('RGB',(1500,1110),'#f7f6ef');d=ImageDraw.Draw(image)
    text(d,(60,35),'Q03    /    Street grades',46,bold=True)
    text(d,(60,105),'Height H in metres    •    Vertical scale ×8    •    1 m sampling along the line    •    No datum adjustment',23)
    colors=['#1a6159','#c35435','#6967ab']
    for i,title in enumerate(['Terrarium preview','Copernicus DSM','GEDTM30 terrain estimate']):
        x=65+385*i;d.line((x,175,x+45,175),colors[i],6);text(d,(x+57,156),title,23,colors[i],True)
    for i,k in enumerate([132737938,132733471,46033695]):
        z=225+i*274
        text(d,(61,z),names[k]+'    /    '+['from west edge','from east edge','from north edge'][i],24,bold=True)
        for h in [79,80,81,82,83,84]:
            y=z+52+(84-h)*32
            d.line((116,y,1370,y),'#d6dbd7',1);text(d,(68,y-12),str(h),17)
        for b in range(0,301,50):text(d,(115+b*4,z+219),str(b)+' m',16)
        for j in [1,2,0]:
            pts=[(116+4*float(r['chainage_m']),z+52+32*(84-float(r[['preview_H','cop_H','ged_H'][j]]))) for r in rows(doc/'profiles.csv') if int(r['way'])==k]
            d.line(pts,colors[j],4,joint='curve')
    text(d,(60,1050),'10 m spikes are interpolated. Survey the crossings and shoulders before changing the collider.',22,bold=True)
    image.save(out/'grades.webp',lossless=True);shots.insert(1,('grades','Profiles   /   diagnostic ×8'))
charts();equal_profiles()
page="""<!doctype html><html lang=en><meta charset=utf-8><title>Tavda • Q03</title>
<style>body{background:#142427;color:#edf0e8;margin:0;font:16px Segoe UI,sans-serif}main{display:grid;grid-template-columns:285px 1fr;height:100vh}nav{padding:22px;overflow:auto;background:#1d3234}h1{margin:0 0 8px;font-size:25px}small,a{color:#b6cecb}button{border:none;background:none;color:inherit;text-align:left;padding:9px;font:inherit;display:block;width:100%;cursor:pointer}button:hover,button.on{background:#dfb870;color:#192625;border-radius:4px}article{display:flex;flex-direction:column;min-width:0;align-items:center;justify-content:center;gap:12px}img{max-width:97%;max-height:78vh}footer{font-size:14px;color:#bed3c7;max-width:90%}p{line-height:1.48}</style>
<main><nav><h1>Tavda &nbsp; / &nbsp; Q03</h1><small>KIROVA EAST &nbsp; • &nbsp; 300 × 300 m</small>
<p>Desktop model review<br>Use ← and → to browse.</p><div id=menu></div></nav><article><strong id=caption></strong><img id=view alt="Q03 model view"><footer>OpenGL cache renders • 1:1 geometry • Estimated details and entrances • No survey control<br>© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> / ODbL &nbsp; • &nbsp; Terrain Tiles / Mapzen &nbsp; • &nbsp; See accompanying source credits.</footer></article></main>
<script>const data=REPLACE;let i=0;function show(j){i=(j+data.length)%data.length;view.src=data[i][1];caption.innerText=data[i][0];[...menu.children].forEach((b,k)=>b.className=k==i?'on':'');menu.children[i].scrollIntoView({block:'nearest'})}
data.forEach(([t],j)=>{let b=document.createElement('button');b.textContent=t;b.onclick=()=>show(j);menu.append(b)});document.onkeydown=e=>{if(e.key=='ArrowLeft')show(i-1);if(e.key=='ArrowRight')show(i+1)};show(0)</script></html>"""
data=[[t,'data:image/webp;base64,'+base64.b64encode((out/(k+'.webp')).read_bytes()).decode()] for k,t in shots]
(out/'Q03.html').write_text(page.replace('REPLACE',json.dumps(data)),encoding='utf8')
print(len(data),'views')
