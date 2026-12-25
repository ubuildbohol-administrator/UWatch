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
        P=[fit(IM['house'],1.1),fit(IM['oath'],1.1,.5,.4),fit(V.at(1846)[60:],1.15,.5,.42),fit(V.at(2604)[60:],1.15,.5,.42)];fh=950;gap=44;s=np.full((len(P)*(fh+gap)+gap+500,W,3),9,np.float32);m=np.zeros((fh,W-90),np.uint8)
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
    q=clamp((t-2.5)/.4);put(o,txt('Twenty votes. One chair.','e',34),W/2,782,alpha=q)
    f=font('a',52);w1=f.getlength('EPISODE 1  ');x0=W/2-(w1+f.getlength('POINT OF ORDER'))/2
    put(o,txt('EPISODE 1','a',52,RED),x0,880,'l',clamp((t-2.8)/.2));put(o,txt('POINT OF ORDER','a',52),x0+w1,880,'l',clamp((t-3.0)/.2))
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

shout=real('shout',[(0,'“Objection, Mr. President!”','Cayetano, off camera'),(2914,'“…then let’s just blurt it out.”','Cayetano'),(2999,'“Your statements are already out of order.”','Gatchalian, Senate President')],red=False)
open_=roll([(0,190,.5,.5,'hall',1.05),(3.0,470,.45,.5,True,1.)],[(.12,'July 6, 2026.'),(2.2,'The Senate puts on its robes, and lawmakers become judges.')])
_op=open_
def open_(t,n,d):o=_op(t,n,d);typed(o,t-.2,'Monday, July 6, 2026',110,130);typed(o,t-1.1,'Senate of the Philippines, Pasay City',110,185);return o
def absent(t,n,d):
    if t<3.0:
        o=dim(grade(cv2.GaussianBlur(fit(IM['por'],1.3,.5,.3),(0,0),30),False),.3);w=int(690*(1+.012*t));p=IM['por'];p=cv2.resize(p,(w,int(w*p.shape[0]/p.shape[1])),interpolation=cv2.INTER_AREA)[:int(880*(1+.012*t))];put(o,np.dstack([grade(p,False),np.ones(p.shape[:2],np.float32)]),W/2,470,'c');o=film(o*(1-BOT*.8),n)
    elif t<4.7:o=film(look(2690+t-3.0,t-3,1.05,1.1,4,red='hall')*(1-BOT),n)
    else:o=film(look(8701+t-4.7,t-4.7,1.08,1.14,3)*(1-BOT),n)
    capT(o,t,[(.12,'On trial: Vice President Sara Duterte.'),(3.0,'She isn’t in the room.'),(4.7,'Her lawyers are, which the rules allow.')]);return o
news1=paper_([(0,'press',0,47),(1.0,'desk',12,188)],[(.12,'That same morning, Senator Rodante Marcoleta is arrested on a plunder charge.'),(4.5,'The court is down a judge before it even begins.')])
first=roll([(0,520,.5,.42,True,1.25)],[(.12,'First order of business: pick who presides.'),(2.4,'Should be quick.')],(.2,'SHERWIN GATCHALIAN','Senate President'))
poo=real('poo',[(0,'“Point of order, Mr. Presiding Officer.”','Cayetano, off camera')])
notquick=roll([(0,561.95,.5,.45,'hall',1.15)],[(.3,'It was not quick.')])
higher=real('higher',[(0,'“A higher point of order than the point of order in the rules…','Cayetano'),(1847.5,'…is a point of order in the Constitution.”','Cayetano')],[(1844.3,1849,'SEN. ALAN PETER CAYETANO','Senator-judge')],(1.05,1.16),red=True)
pang=real('pang',[(0,'“If there is anyone who is out of order, with due respect…”','Pangilinan'),(2060,'“The debate on this matter, here in the impeachment court, is out of order.”','Pangilinan')],[(2028.5,2031.4,'SEN. KIKO PANGILINAN','Senator-judge')],red=True)
schools=roll([(0,2118,.5,.45,'hall',1.05)],[(.12,'Then, the law schools get involved.')])
ateneo=real('ateneo',[(0,'“Before I rebut, I’m from Ateneo Law School…”','Cayetano',True),(2093.13,'“Before I rebut, I’m from Ateneo Law School…”','Cayetano'),(2102,'“…let’s call someone from UP Law, to see whether they were taught the same thing.”','Cayetano')])
volley=real('volley',[(0,'“Since it is Senator Kiko, my schoolmate…','Pia Cayetano'),(2143.45,'…my teammate, actually, in the UP volleyball varsity team…”','Pia Cayetano')],[(2141.2,2143.6,'SEN. PIA CAYETANO','Senator-judge')],red=True)
vote=real('vote',[(0,'“I can explain why I’m calling for a vote first, so that I can convince them to vote for me.”','Cayetano'),(2604.5,'“No. Under the rules, if there’s an objection…','Gatchalian',True),(2608.5,'…the vote will proceed without any explanation.”','Gatchalian, Senate President')])
object=real('object',[(0,'“Objection, Mr. President. I’m allowed to object, and I’m allowed to explain my objection!”','Cayetano',True),(2665.75,'“You are allowed to object. But we will proceed.”','Gatchalian',True)])
later=roll([(0,2703,.5,.45,'hall',1.02)],[(.12,'Thirty-seven minutes later, they vote.')])
tally=roll([(0,2705.5,.68,.5,False,1.5),(1.45,4838,.51,.42,True,1.35)],[(.12,'Twelve to eight.'),(1.45,'Francis Escudero gets the gavel.')])
explain=roll([(0,2900,.5,.42,True,1.05)],[(.12,'The losing side gets two minutes to explain.')])
blurt=real('blurt',[(0,'“If we’re going to say [we just want to convict], then let’s just blurt it out.”','Cayetano, partly in Filipino')],z=(1.05,1.14),red=True)
steps=roll([(0,2978,.5,.42,True,1.08)],[(.12,'When Cayetano suggests that Escudero has a conflict, the chair steps in.')])
strike=real('strike',[(0,'“With all due respect, your statements are already out of order.','Gatchalian'),(3001.6,'It has nothing to do with the topic on hand.”','Gatchalian'),(3004.3,'“No, Mr. President.”','Cayetano',True),(3005.3,'“The presiding officer will strike off…”','Gatchalian'),(3007.9,'“It has all to do with this!”','Cayetano',True),(3009.7,'“…will strike off.”','Gatchalian'),(3017,'“I direct the stenographers to strike off these statements.”','Gatchalian'),(3022,'“I’m not doubting he will be fair.”','Cayetano',True),(3025.2,'“We will suspend the session for a few minutes.”','Gatchalian')],z=(1.12,1.4),cx=.55,cy=.4)
seek=real('seek',[(0,'“I did not seek, nor did I ask for, this responsibility.”','Escudero')],[(4845.0,4849,'SEN. FRANCIS ESCUDERO','Presiding officer')],(1.4,1.52),.51,.4,red=True)
sixteen=paper_([(0,'heads',6,91)],[(.12,'His first big ruling: sixteen votes to convict.')])
def charges(t,n,d):
    o=dim(look(200+t,t,1.12,1.18,8),.24)
    for i,(s,tt) in enumerate((('Alleged threats',1.1),('Confidential funds',1.95),('Bribery',3.0),('Unexplained wealth',3.6))):put(o,txt(s,'s',84),W/2,250+i*135,'c',clamp((t-tt)/.25))
    o=film(o,n);capT(o,t,[(.12,'Four charges: alleged threats, confidential funds, bribery, and unexplained wealth.'),(d-1.5,'She denies them all.')]);return o
pros=real('pros',[(0,'“These are not four separate stories. These are four chapters of the same story.”','Luistro'),(7450,'“If numbers truly add up, then why do they refuse to reconcile?”','Luistro')],[(7292.7,7297.1,'REP. GERVILLE LUISTRO','Lead prosecutor')],red=False)
defn=real('defn',[(0,'“The burden of proof never shifts.”','Sison'),(8757,'“He who accuses must prove his allegations…”','Sison')],[(8750.3,8753.9,'SHEILA SISON','Defense counsel')])
box=roll([(0,11404.5,.5,.42,True,1.05)],[(.12,'And one last question, about a sealed box from the tax bureau.')])
bir=real('bir',[(0,'“…with regard to the mahiwagang [magical] BIR box, Mr. President…”','Villanueva'),(11416,'“Where is it now?”','Villanueva'),(11425,'“It is with the clerk of court.”','Escudero',True)],[(11409.95,11413.4,'SEN. JOEL VILLANUEVA','Senator-judge')],red=True)
leave=real('leave',[(0,'','')],col=lambda t,d:E(t/3.5))
def leave(t,n,d):
    c=E(max(t-.4,0)/3);o=film(look(11536.6+t,t,1.04,1.07,5,col=c)*(1-BOT),n,1-c);capT(o,t,[(.3,'Court rises at 5:12 in the afternoon.'),(2.75,'The first witness is due tomorrow.')]);return o
adj=real('adj',[(0,'“There being no other business to discuss…','Escudero'),(11546,'…the trial is hereby adjourned.”','Escudero')],z=(1.07,1.09),col=lambda t,d:1.)
def cards(t,n,d):
    o=np.zeros((H,W,3),np.float32)+8;h=2.4
    if t<h:
        q=clamp(t/.35)*clamp((h-t)/.25)
        for i,l in enumerate(('The trial resumed the next day, Tuesday, July 7, 2026.', 'Vice President Sara Duterte denies the charges against her.')):put(o,txt(l,'b',52),W/2,500+i*82,'c',q)
    else:
        q=clamp((t-h)/.3)*clamp((d-t)/.4);put(o,txt('IMPEACHMENT, EPISODE 1','b',44),W/2,400,'c',q)
        for i,l in enumerate(('Footage and courtroom sound: Senate of the Philippines, July 6, 2026', 'Headlines: Interaksyon, Khaleej Times, Philstar, The Star, The Freeman', 'Newspaper pages are recreated. Narration is an AI voice.', 'Photos: public domain (Office of the Vice President, Senate, House)')):put(o,txt(l,'b',34,(206,196,178)),W/2,490+i*56,'c',q)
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
