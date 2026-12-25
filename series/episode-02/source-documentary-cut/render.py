import cv2,numpy as np,sys,subprocess,math,random,textwrap
from PIL import Image,ImageDraw,ImageFont
from tl import *
W,H=1920,1080;SRC='src/sen1080.mp4'
F={'a':'font/anton.ttf','b':'font/barlow.ttf','e':'font/elite.ttf','s':'font/serif.ttf'}
RED=(200,30,44);WHITE=(244,240,232);INK=(18,17,16);PAPER=(236,229,213)
_f={};_t={}
def font(k,s):
    if (k,s) not in _f:_f[k,s]=ImageFont.truetype(F[k],s)
    return _f[k,s]
def txt(s,k,size,col=WHITE,shadow=True):
    key=(s,k,size,col,shadow)
    if key in _t:return _t[key]
    f=font(k,size);b=f.getbbox(s);w,h=b[2]-b[0]+40,b[3]-b[1]+40
    im=Image.new('RGBA',(w,h),col+(0,));
    if shadow:
        sh=Image.new('L',(w,h),0);ImageDraw.Draw(sh).text((20-b[0],22-b[1]),s,font=f,fill=210)
        a=cv2.GaussianBlur(np.array(sh),(0,0),7)
    else:a=np.zeros((h,w),np.uint8)
    m=Image.new('L',(w,h),0);ImageDraw.Draw(m).text((20-b[0],20-b[1]),s,font=f,fill=255);m=np.array(m).astype(np.float32)/255
    a=a.astype(np.float32)/255;out=np.zeros((h,w,4),np.float32);al=m+a*(1-m)
    for c in range(3):out[...,c]=col[2-c]*m/np.maximum(al,1e-4)
    out[...,3]=al;_t[key]=out;return out
def put(img,sp,x,y,anchor='c',alpha=1.,scale=1.,rot=0.):
    if alpha<=0:return
    if scale!=1 or rot:
        h,w=sp.shape[:2];M=cv2.getRotationMatrix2D((w/2,h/2),rot,scale);c,s=abs(M[0,0]),abs(M[0,1]);nw,nh=int(h*s+w*c)+2,int(h*c+w*s)+2
        M[0,2]+=nw/2-w/2;M[1,2]+=nh/2-h/2;p=sp.copy();p[...,:3]*=p[...,3:]
        p=cv2.warpAffine(p,M,(nw,nh),flags=cv2.INTER_LINEAR);p[...,:3]/=np.maximum(p[...,3:],1e-4);sp=p
    h,w=sp.shape[:2];x=int(x-(w/2 if anchor[0]=='c' else 20 if anchor[0]=='l' else w-20));y=int(y-h/2)
    x0,y0,x1,y1=max(x,0),max(y,0),min(x+w,W),min(y+h,H)
    if x1<=x0 or y1<=y0:return
    s=sp[y0-y:y1-y,x0-x:x1-x];a=s[...,3:]*alpha;r=img[y0:y1,x0:x1];r[:]=r*(1-a)+s[...,:3]*a
def rect(img,x,y,w,h,col,a=1.):
    x0,y0,x1,y1=[int(v) for v in (max(x,0),max(y,0),min(x+w,W),min(y+h,H))]
    if x1>x0 and y1>y0:r=img[y0:y1,x0:x1];r[:]=r*(1-a)+np.array(col[::-1],np.float32)*a
E=lambda p:1-(1-min(max(p,0),1))**3
clamp=lambda p:min(max(p,0),1)
class Src:
    def __init__(s):s.c=cv2.VideoCapture(SRC);s.i=-99;s.f=None
    def at(s,t):
        n=int(round(t*30))
        if n==s.i:return s.f
        if not 0<n-s.i<40:s.c.set(cv2.CAP_PROP_POS_MSEC,max(n-1,0)/30*1000);s.i=n-1
        while s.i<n:ok,f=s.c.read();s.i+=1
        s.f=f;return f
V=Src();IM={k:cv2.imread(f'img/{f}') for k,f in dict(por='portrait.jpg',hag='hague.png',oath='oath.png',house='house.jpg').items()}
def fit(f,z=1.,cx=.5,cy=.5,w=W,h=H):
    ih,iw=f.shape[:2];s=max(w/iw,h/ih)*z;cw,ch=w/s,h/s;x=clamp(cx-cw/iw/2)*iw;y=clamp(cy-ch/ih/2)*ih;x=min(x,iw-cw);y=min(y,ih-ch)
    return cv2.warpAffine(f,np.array([[s,0,-x*s],[0,s,-y*s]],np.float32),(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
def grade(f,red=True,gain=1.,sepia=1.):
    f=f.astype(np.float32);g=f[...,0]*.114+f[...,1]*.587+f[...,2]*.299
    c=np.clip((g/255-.47)*1.22+.44,0,1)*255*gain
    o=np.stack([c*(1-.10*sepia),c*(1-.03*sepia),c],2)
    if red:
        # keep strongly red cloth (the robes), leave skin and wood grey
        m=np.clip((f[...,2]-1.75*np.maximum(f[...,0],f[...,1])-6)/30,0,1)*np.clip((f[...,0]*1.15-f[...,1]+8)/10,0,1)
        if red!='all':m*=np.clip((150-f[...,2])/25,0,1)
        if red=='hall':m[:int(H*.47),int(W*.3):int(W*.7)]=0  # keeps the flag neutral
        m=cv2.GaussianBlur(m,(0,0),2)[...,None];k=np.stack([f[...,0]*.7,f[...,1]*.55,np.clip(f[...,2]*1.25+12,0,255)],2)*gain;o=o*(1-m)+k*m
    return o
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);VIG=(1-.55*np.clip((((xx/W-.5)*1.25)**2+((yy/H-.5)*1.2)**2)*1.7,0,1))[...,None]
_r=np.random.RandomState(4);GR=[cv2.resize(_r.normal(0,1,(H//2+40,W//2+40)).astype(np.float32),None,fx=2,fy=2)*7 for _ in range(4)]
BOT=np.clip((yy-H*.62)/(H*.38),0,1)[...,None]*.62
def film(o,n,scr=1.,vig=True):
    r=random.Random(n)
    if vig:o*=VIG
    ox,oy=r.randrange(70),r.randrange(70);o+=GR[n%4][oy:oy+H,ox:ox+W,None]
    if scr:
        q=random.Random(n//5)
        for _ in range(q.randrange(0,3)):
            x=q.randrange(W)+r.randrange(-2,3)
            if 0<=x<W-2:o[:,x:x+q.choice([1,2])]+=26*scr
        for _ in range(r.randrange(0,4)):cv2.circle(o,(r.randrange(W),r.randrange(H)),r.choice([1,2,3]),(190*scr,)*3,-1)
        o*=1+r.uniform(-.018,.018)
    return o
def cap(o,s,p=1.):
    ls=textwrap.wrap(s,78)
    for i,l in enumerate(ls):put(o,txt(l,'b',50),W/2,985-(len(ls)-1-i)*60,alpha=clamp(p))
def capvo(o,t,parts):
    """parts: caption chunks shown in proportion to their length across the spoken line"""
    i=[k for k in range(len(VO)) if SCN[0]<=VO[k][0]<SCN[0]+SCN[1]][0];d=vl(VO[i][1]);x=(t-(VO[i][0]-SCN[0]))/d
    if x<-.02:return
    L=[len(p)+6 for p in parts];c=0
    for p,l in zip(parts,L):
        if x<(c+l)/sum(L) or p is parts[-1]:cap(o,p);return
        c+=l
def name(o,t,n,role):
    p=E(t/.35);rect(o,90,760,8,96*p,RED);put(o,txt(n,'a',54),118-30*(1-p),785,'l',p);put(o,txt(role,'b',34,(214,206,192)),118-30*(1-p),838,'l',p)
def stamp(o,t,s,x,y,rot=-7,size=110,col=RED):
    if t<0:return
    key=('st',s,size,col)
    if key not in _t:
        k=txt(s,'a',size,col,False);h,w=k.shape[:2];b=np.zeros((h+44,w+44,4),np.float32);b[22:-22,22:-22]=k;b[...,:3]=np.array(col[::-1],np.float32)
        a=b[...,3].copy();cv2.rectangle(a,(8,8),(w+35,h+35),1.,9);rg=np.random.RandomState(3);nz=cv2.GaussianBlur(rg.normal(0,1,a.shape).astype(np.float32),(0,0),2.2);a*=np.clip(1.05+nz*2.2,.35,1);b[...,3]=a;_t[key]=b
    p=clamp(t/.13);put(o,_t[key],x,y,'c',clamp(t/.07),1+1.1*(1-p)**2,rot)
def scramble(s,p,n):
    k=int(len(s)*p);r=random.Random(n//2);return s[:k]+''.join(r.choice('ABDEHKMNRSTVXZ') if c!=' ' else ' ' for c in s[k:k+2])
_c={};CUT=3.06
C1=('Manila Bulletin','','‘Did you really investigate this case?’ NBI agent grilled over affidavits in VP Sara Duterte impeachment trial')
C2=('The Star','','Sara Duterte trial: Witness admits no direct knowledge of alleged hitman')
C3=('PTV News','','Prosecution’s witness Calilung holds his ground in cross-examination of Duterte’s defense')
C5=('Inquirer.net','','Defense argument: Sara Duterte’s threat not a high crime')
C6=('Gulf News','','Day 3: ‘Stick to the evidence’ — Senate judge slams both sides as Sara Duterte impeachment trial enters crucial stage')
def shot(s,i,gain=1.12):
    f=cv2.imread(f'shots/{s}/{max(int(i),0):04d}.jpg').astype(np.float32);m=(np.clip((f[...,2]-1.35*np.maximum(f[...,0],f[...,1])-10)/25,0,1)*np.clip((f[...,0]-.78*f[...,1])/6,0,1))[...,None]  # marker red only; brown wood has far less blue
    g=np.clip(f@np.array([.114,.587,.299],np.float32)/255*gain,0,1);g=np.clip(g+.16*(g-.45)*(1-abs(2*g-1)),0,1)*255;o=np.stack([g*.89,g*.965,g],2);return o*(1-m)+f*np.array([.85,.8,1.12],np.float32)*m
def press_page(k,u):
    f=cv2.imread(f'pages/{k}.png');M=cv2.getRotationMatrix2D((750,560),(-1)**int(k[1])*(5+8*u),1.18+.9*u);M[:,2]+=(W/2-750,H/2-430);return cv2.warpAffine(f,M,(W,H),flags=cv2.INTER_AREA,borderValue=(16,17,18))
def bg(o=26):return np.full((H,W,3),o,np.float32)*np.array([.92,.96,1],np.float32)
def dim(f,k):return f*k
def vid(t0,t,z0=1.07,z1=1.12,d=5,cx=.5,cy=.5,**k):return grade(fit(V.at(t0+t),z0+(z1-z0)*t/d,cx,cy),**k)
# ---- scenes: (t local, frame n, duration)
def black(t,n,d):return np.zeros((H,W,3),np.float32)
_strip=[None]
def title(t,n,d):
    t*=3.8/d;d=3.8
    if _strip[0] is None:
        P=[fit(IM['house'],1.1),fit(IM['oath'],1.1,.5,.4),fit(V.at(7530.5)[60:],1.15,.5,.42),fit(V.at(7956)[60:],1.15,.5,.42)];fh=950;gap=44;s=np.full((len(P)*(fh+gap)+gap+500,W,3),9,np.float32);m=np.zeros((fh,W-90),np.uint8)
        r=46;cv2.rectangle(m,(r,0),(W-90-r,fh),255,-1);cv2.rectangle(m,(0,r),(W-90,fh-r),255,-1)
        for a,b in((r,r),(W-90-r,r),(r,fh-r),(W-90-r,fh-r)):cv2.circle(m,(a,b),r,255,-1)
        for i,p in enumerate(P+[P[0]]):
            y=gap+i*(fh+gap);hh=min(fh,s.shape[0]-y);g=grade(cv2.resize(p,(W-90,fh)),False,.86,2.2);mm=m[...,None]/255.;s[y:y+hh,45:W-45]=(g*mm+9*(1-mm))[:hh]
        _strip[0]=s
    s=_strip[0];end=44+3*994-65;p=E(t/1.35);y=end*p+4*math.sin(t*3);v=(E((t+.033)/1.35)-p)*end
    o=cv2.warpAffine(s,np.array([[1,0,0],[0,1,-y]],np.float32),(W,H),borderValue=(9,9,9)).astype(np.float32)
    if v>6:o=cv2.blur(o,(1,int(min(v,160))|1))
    z=1+.03*t/d;o=cv2.warpAffine(o,cv2.getRotationMatrix2D((W/2,H/2),.25*math.sin(t*2),z),(W,H))
    o*=1-.62*clamp((t-1.2)/.6)
    a=clamp((t-1.45)/.7);b=clamp((t-1.95)/.55);t1,t2='IMPEACHMENT',' OF VICE PRESIDENT';sz=142
    if a>0:
        f=font('a',sz);w1=f.getlength(t1+' ');wt=f.getlength(t1+t2);x0=W/2-wt/2
        put(o,txt(scramble(t1,a,n) or ' ','a',sz,RED),x0,520,'l')
        if a>.5:put(o,txt(scramble(t2.strip(),clamp(a*2-1),n) or ' ','a',sz),x0+w1,520,'l')
    if b>0:put(o,txt(scramble('SARA DUTERTE',b,n) or ' ','a',sz),W/2,680)
    q=clamp((t-2.5)/.4);put(o,txt('One witness. Many, many objections.','e',34),W/2,782,alpha=q)
    f=font('a',52);w1=f.getlength('EPISODE 2  ');x0=W/2-(w1+f.getlength('OBJECTION'))/2
    put(o,txt('EPISODE 2','a',52,RED),x0,880,'l',clamp((t-2.8)/.2));put(o,txt('OBJECTION','a',52),x0+w1,880,'l',clamp((t-3.0)/.2))
    if d-t<.12:o*=clamp((d-t)/.12)
    return film(o,n,1.6)
def typed(o,t,s,x,y,size=42,cps=26):
    k=int(max(t,0)*cps)
    if k>0:put(o,txt(s[:k] or ' ','e',size),x,y,'l')
def capT(o,t,L):
    s=[x for x in L if t>=x[0]]
    if s and s[-1][1]:cap(o,s[-1][1])
def counter(o,k,t):
    if k:rect(o,1500,90,340,150,INK,.82);rect(o,1500,90,10,150,RED);put(o,txt('OBJECTIONS','b',36,(214,206,192)),1532,126,'l');put(o,txt(f'x{k}' if isinstance(k,int) else k,'a',82),1532,190,'l',1,1+.35*(1-E(t/.2)))
def tick(o,x,y):cv2.line(o,(x-10,y),(x+4,y+16),(44,30,210),9,cv2.LINE_AA);cv2.line(o,(x+4,y+16),(x+40,y-34),(44,30,210),9,cv2.LINE_AA)
PIPR=[]
def look(s,t=0,z0=1.05,z1=1.1,d=5,cx=.5,cy=.45,col=0.,red=False,gain=1.):
    """frame of the stream at source second s; if the broadcast had the camera in a small window, enlarge that window over the document it was showing"""
    f=V.at(s);h,w=f.shape[:2];z=z0+(z1-z0)*min(t/d,1)
    if any(a<=s<b for a,b in PIPR):
        o=dim(grade(cv2.GaussianBlur(fit(f[int(.10*h):int(.66*h),int(.01*w):int(.62*w)],1.15),(0,0),5),False),.30)
        p=f[int(.262*h):int(.612*h),int(.645*w):int(.992*w)];iw=int(1500*z/z0);p=cv2.resize(p,(iw,int(iw*p.shape[0]/p.shape[1])),interpolation=cv2.INTER_CUBIC);p=np.clip(cv2.addWeighted(p,1.5,cv2.GaussianBlur(p,(0,0),3),-.5,0),0,255)
        g=grade(p,False,gain);put(o,np.dstack([g,np.ones(g.shape[:2],np.float32)]),W/2,455,'c');return o
    f=f[int(.05*h):,int(.025*w):int(.975*w)]  # drops the broadcast clock
    x=fit(f,z,cx,cy);g=grade(x,red,gain)
    return g*(1-col)+x.astype(np.float32)*.92*col if col else g
def screen(s,t,z0=1.,z1=1.05,d=5,x0=.012,x1=.62,y0=.12,y1=.66,gain=1.):
    f=V.at(s);h,w=f.shape[:2];return grade(fit(f[int(y0*h):int(y1*h),int(x0*w):int(x1*w)],z0+(z1-z0)*t/d),False,gain)
def at(nm,t):
    for u,a,l in CUTS[nm]:
        if t<u+l:return a+t-u,t-u
    u,a,l=CUTS[nm][-1];return a+t-u,t-u
def say_(o,s,L):
    """L: (source second, words, who, off camera)"""
    q=[x for x in L if s>=x[0]]
    if q and q[-1][1]:
        cap(o,q[-1][1]);w=q[-1][2]
        if w:put(o,txt(w+(', off camera' if len(q[-1])>3 and q[-1][3] else ''),'b',36,(206,196,178)),W/2,985-60*len(textwrap.wrap(q[-1][1],78))-2)
def real(nm,L,ppl=(),z=(1.05,1.11),cx=.5,cy=.45,col=None,red=False):
    def fn(t,n,d):
        s,u=at(nm,t);c=col(t,d) if col else 0.;o=look(s,t,*z,d,cx,cy,c,red);o=film(o*(1-BOT),n,1-c)
        for a,b,nn,role in ppl:
            if a<=s<b:name(o,s-a-.1,nn,role)
        say_(o,s,L);return o
    return fn
def capT(o,t,L):
    s=[x for x in L if t>=x[0]]
    if s and s[-1][1]:cap(o,s[-1][1])
def capT(o,t,L):
    s=[x for x in L if t>=x[0]]
    if s and s[-1][1]:cap(o,s[-1][1])
def roll(L,caps,nm=None,z=(1.05,1.11)):
    """narrated scene over real footage. L: (start in scene, source second, cx, cy, red, zoom)"""
    def fn(t,n,d):
        q=[x for x in L if t>=x[0]][-1];o=film(look(q[1]+t-q[0],t-q[0],z[0]*q[5],z[1]*q[5],5,q[2],q[3],0.,q[4])*(1-BOT),n)
        if nm and t>=nm[0]:name(o,t-nm[0]-.1,nm[1],nm[2])
        capT(o,t,caps);return o
    return fn
def paper_(L,caps):
    """newspaper scene. L: (start in scene, shot, first frame, last frame)"""
    def fn(t,n,d):
        q=[x for x in L if t>=x[0]][-1];o=film(shot(q[1],min(q[2]+(t-q[0])*30,q[3]))*(1-BOT*1.4),n,1,False);capT(o,t,caps);return o
    return fn

shout=real('shout',[(0,'“Objection, Your Honor!”','Narvasa, off camera'),(6216.85,'“Oh, wait, wait, wait!”','Ligutan, prosecution'),(7526,'“Are you done?”','Ligutan, prosecution'),(7528.3,'“Objection! Objection, Your Honor!”','Narvasa, off camera'),(7644,'“The whole nation is listening!”','Ligutan, prosecution')])
_op=roll([(0,238,.5,.45,'hall',1.08),(3.95,425,.55,.45,False,1.1)],[(.12,'July 7, 2026.'),(2.65,'Day two.'),(4.0,'The Vice President comes to the Senate,'),(5.85,'but not to the trial.')])
def open_(t,n,d):
    o=_op(t,n,d)
    if t<3.95:typed(o,t-.2,'Tuesday, July 7, 2026',110,130);typed(o,t-1.1,'Senate of the Philippines, Pasay City',110,185)
    return o
intro=roll([(0,1478,.5,.42,False,1.05),(3.35,1509,.5,.42,False,1.05)],[(.12,'But first, the prosecution tries to introduce its case.'),(3.35,'The defense calls it a story.')])
story=real('story',[(0,'“May I be allowed to finish my manifestation?','Defensor'),(1498.2,'I will not disrespect and interrupt the defense counsel once he has started.”','Defensor'),(1502.9,'“This is no disrespect, sir.”','Narvasa',True),(1503.9,'“This is no disrespect, sir.”','Narvasa'),(1510,'“This is, instead, them telling a story.”','Narvasa')],[(1495.6,1498,'REP. LORENZ DEFENSOR','Prosecutor'),(1515.2,1518.1,'CARLO JOAQUIN NARVASA','Defense counsel')])
def news1(t,n,d):
    if t<3.4:o=film(shot('spin',min(t*30+6,79))*(1-BOT*1.4),n,1,False)
    else:o=film(look(3000+t-3.4,t-3.4,1.1,1.2,5,.6,.5)*(1-BOT),n)
    capT(o,t,[(.12,'The prosecution calls its first witness:'),(2.1,'Senior Agent John Mark Calilung, digital forensics,'),(5.0,'National Bureau of Investigation.')]);return o
moves=roll([(0,2650,.5,.42,False,1.05)],[(.12,'The defense moves to keep him out, before he testifies.')])
denied=real('denied',[(0,'“The motion to exclude, by the counsel for respondent, is hereby denied.”','Escudero')],[(2678.7,2682.8,'SEN. FRANCIS ESCUDERO','Presiding officer')],(1.15,1.28),.55,.42)
speech=real('speech',[(0,'“Your Honor, may I object? Is this a speech, or an offer?”','Narvasa',True),(2364,'“No proper ground. This is offer of testimony. Please hold your horses.”','Ligutan',True),(2366.7,'“No proper ground. This is offer of testimony. Please hold your horses.”','Ligutan')],[(2366.75,2368.5,'AMANDO VIRGIL LIGUTAN','Private prosecutor')])
def video(t,n,d):
    if t<3.35:o=dim(look(3390+t,t,1.08,1.14,4),.9)
    else:
        u=t-3.35;f=V.at(8368+u);h,w=f.shape[:2];o=dim(grade(cv2.GaussianBlur(fit(f[int(.135*h):int(.70*h),int(.115*w):int(.47*w)],1.1),(0,0),14),False),.3);f=f[int(.135*h):int(.70*h),int(.115*w):int(.47*w)]
        f=grade(cv2.resize(f,(1180,int(1180*f.shape[0]/f.shape[1]))),False,1.25);put(o,np.dstack([f,np.ones(f.shape[:2],np.float32)]),W/2,450,'c',1,1.+.01*u);put(o,txt('Video played in court','b',36,(214,206,192)),90,90,'l',clamp(u/.3))
    o=film(o*(1-BOT),n);capT(o,t,[(.12,'The evidence is a video from November 2024.'),(3.4,'In it, Duterte says she has already told someone'),(5.7,'to kill the President, the First Lady, and the former Speaker,'),(8.85,'if she is killed first.'),(10.75,'She denies the charge.')]);return o
setup=roll([(0,6190.3,.5,.42,False,1.05)],[(.05,'Now, all the prosecution has to do is ask a question.')])
wait=real('wait',[(0,'“…to kill—”','Ligutan'),(6215.5,'“Objection, Your Honor!”','Narvasa',True),(6216.85,'“Oh, wait, wait, wait!”','Ligutan'),(6217.8,'“Allow the counsel to finish his question.”','Escudero',True),(6219.13,'“Allow the counsel to finish his question.”','Escudero'),(6222,'“Relax.”','Ligutan')])
done=real('done',[(0,'“Are you done?”','Ligutan'),(7528.3,'“Objection! Objection, Your Honor!”','Narvasa',True)])
nation=real('nation',[(0,'“Objection, Your Honor.”','Narvasa',True),(7619.55,'“Oh, please.”',''),(7620.8,'“What is the basis of the objection?”','Escudero'),(7621.93,'“What is the basis of the objection?”','Escudero',True),(7630,'“The record will bear me out.”','Ligutan'),(7644,'“The whole nation is listening!”','Ligutan')])
pauses=real('pauses',[(0,'“Objection, Your Honor.”','Narvasa',True),(7952.15,'“Wait, I’m not yet done!”','Ligutan',True),(7954.7,'“Your Honor, the pauses of the prosecution are very confusing.”','Narvasa'),(7956.1,'“Your Honor, the pauses of the prosecution are very confusing.”','Narvasa',True)],z=(1.05,1.14))
tone=real('tone',[(0,'“Maybe it’s the tone. I’ll be quick.”','Ligutan',True),(8004,'“Objection, Your Honor!”','Narvasa',True),(8012,'“Counsel for respondent, a bit of patience. Let the counsel finish.”','Escudero'),(8024,'“How is that leading?”','Ligutan'),(8025.8,'“Objection, Your Honor. Vague. Not leading.”','Narvasa',True),(8027.25,'“Objection, Your Honor. Vague. Not leading.”','Narvasa')])
tally=paper_([(0,'desk',14,88)],[(.05,'Rappler counted at least twenty-five objections in one day.')])
job=paper_([(0,'desk',92,206)],[(.05,'The defense says: when a question is improper, a lawyer must object.')])
who=paper_([(0,'glide',18,118)],[(.05,'And online, the public had one question.')])
who2=paper_([(0,'glide',90,118)],[(.05,'“Who’s counting?”')])
eight=roll([(0,10912,.5,.42,True,1.05),(2.95,10940,.5,.42,False,1.05)],[(.12,'Later, a senator asks the prosecution one question.'),(2.95,'The answer runs about eight minutes.')],None)
_e=eight
def eight(t,n,d):
    o=_e(t,n,d)
    if t<2.9:name(o,t-.2,'SEN. RISA HONTIVEROS','Senator-judge')
    return o
robe=real('robe',[(0,'“Your Honor, I’m a lawyer. But I’m willing…','Ligutan'),(10955,'…to take off my robe as a lawyer, and answer the question directly.”','Ligutan, partly in Filipino')],z=(1.05,1.18))
pia=real('pia',[(0,'“That was like a closing statement, Mr. President.”','Pia Cayetano'),(11254,'“Lawyers, don’t take advantage of the generosity of this impeachment court.”','Pia Cayetano'),(11315,'“I respectfully move that the statements of the prosecution be stricken off the record.”','Pia Cayetano')],[(11188,11190.2,'SEN. PIA CAYETANO','Senator-judge')],red=True)
remedy=roll([(0,11286,.62,.42,False,1.2)],[(.12,'The remedy: the defense gets the same amount of time.')])
last=roll([(0,15822,.5,.45,False,1.05)],[(.12,'At 6:21 in the evening, the last question of the day.')])
final=real('final',[(0,'“Instead of denying, she confirmed that she made those threats.”','Ligutan'),(15858.0,'“Objection. Leading.”','Narvasa',True),(15859.2,'“I will withdraw the question. That’s all for this witness, Your Honor, please.”','Ligutan')],z=(1.03,1.06),col=lambda t,d:E(max(t-3.6,0)/3.5))
def leave(t,n,d):
    o=film(look(15938.5+t,t,1.05,1.08,5,col=1.)*(1-BOT),n,0);capT(o,t,[(.3,'Court rises at 6:23.'),(2.3,'The cross-examination begins tomorrow.')]);return o
adj=real('adj',[(0,'“There being no other matters to be taken up by this court…','Escudero'),(15950,'…the trial is hereby adjourned.”','Escudero')],z=(1.08,1.1),col=lambda t,d:1.)
def cards(t,n,d):
    o=np.zeros((H,W,3),np.float32)+8;h=2.4
    if t<h:
        q=clamp(t/.35)*clamp((h-t)/.25)
        for i,l in enumerate(('The trial resumed the next day, Wednesday, July 8, 2026.', 'Vice President Sara Duterte denies the charges against her.')):put(o,txt(l,'b',52),W/2,500+i*82,'c',q)
    else:
        q=clamp((t-h)/.3)*clamp((d-t)/.4);put(o,txt('IMPEACHMENT, EPISODE 2','b',44),W/2,400,'c',q)
        for i,l in enumerate(('Footage and courtroom sound: Senate of the Philippines, July 7, 2026', 'Headlines: Inquirer.net, Rappler, PhilSTAR Life, Interaksyon', 'Newspaper pages are recreated. Narration is an AI voice.', 'Photos: public domain (Senate, House)')):put(o,txt(l,'b',34,(206,196,178)),W/2,490+i*56,'c',q)
    return o+GR[n%4][20:20+H,20:20+W,None]*.35
FN={k:globals()['open_' if k=='open' else k] for k in ST}
SCN=None
def frame(n):
    global SCN
    T=n/FPS;nm,a,d=[s for s in SC if s[1]<=T+1e-3][-1];SCN=(a,d);return np.clip(FN[nm](max(T-a,0),n,d),0,255).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='still':
        for a in sys.argv[2:]:
            nm,_,u=a.partition('@');s,d=ST[nm];cv2.imwrite(f'out/{nm}_{u or 5}.jpg',cv2.resize(frame(int((s+d*float(u or 5)/10)*FPS)),(960,540)))
    else:
        a,b=int(sys.argv[2]),int(sys.argv[3]);p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',sys.argv[1]],stdin=subprocess.PIPE)
        for n in range(a,b):p.stdin.write(frame(n).tobytes())
        p.stdin.close();sys.exit(p.wait())
