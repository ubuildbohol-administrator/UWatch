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
    ls=textwrap.wrap(s,68)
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
C1=('Inquirer.net','','Senior NBI agent first to testify against Sara Duterte')
C2=('Rappler','','Narvasa vs. Ligutan: Sara’s defense objections, Day 2 tally')
C3=('Interaksyon','','‘Sinong nagbibilang?’: Narvasa’s objections during VP Sara’s trial prompt questions, jokes online')
C4=('PhilSTAR Life','','Sara Duterte’s defense team on why they hurled multiple objections during 2nd day of impeachment trial')
C5=('Philstar.com','','Sara Duterte trial recap, July 7: Video of kill remarks, barrage of objections')
C6=('Philstar.com','','Impeachment trial: Escudero clears VP Sara’s absence')
def shot(s,i,gain=1.12):
    f=cv2.imread(f'shots/{s}/{max(int(i),0):04d}.jpg').astype(np.float32);m=(np.clip((f[...,2]-1.35*np.maximum(f[...,0],f[...,1])-10)/25,0,1)*np.clip((f[...,0]-.78*f[...,1])/6,0,1))[...,None]  # marker red only; brown wood has far less blue
    g=np.clip(f@np.array([.114,.587,.299],np.float32)/255*gain,0,1);g=np.clip(g+.16*(g-.45)*(1-abs(2*g-1)),0,1)*255;o=np.stack([g*.89,g*.965,g],2);return o*(1-m)+f*np.array([.85,.8,1.12],np.float32)*m
def press_page(k,u):
    f=cv2.imread(f'pages/{k}.png');M=cv2.getRotationMatrix2D((750,560),(-1)**int(k[1])*(5+8*u),1.18+.9*u);M[:,2]+=(W/2-750,H/2-430);return cv2.warpAffine(f,M,(W,H),flags=cv2.INTER_AREA,borderValue=(16,17,18))
def bg(o=26):return np.full((H,W,3),o,np.float32)*np.array([.92,.96,1],np.float32)
def dim(f,k):return f*k
def vid(t0,t,z0=1.07,z1=1.12,d=5,cx=.5,cy=.5,**k):return grade(fit(V.at(t0+t),z0+(z1-z0)*t/d,cx,cy),**k)
# ---- scenes: (t local, frame n, duration)
FL=[('v',2505,1.6,.7,.5),('i','oath',1.2,.5,.45),('c','p5'),('v',7528,1.2,.65,.4),('v',2872,1.6,.4,.3),('v',900,1.3,.5,.4),('s','press'),('v',7950,1.3,.5,.4),('v',3400,1.1,.5,.45),('v',2660,1.2,.5,.4),('v',300,1.3,.6,.35),('c','p2'),('i','por',1.0,.5,.4)]
def flash(t,n,d):
    k=min(int(t/d*len(FL)),len(FL)-1);u=t-k*d/len(FL);x=FL[k];z=1+u*.5
    if x[0]=='c':o=grade(press_page(x[1],u),False,.95)
    elif x[0]=='s':o=shot(x[1],8+u*30)
    else:
        f=V.at(x[1]) if x[0]=='v' else IM[x[1]];o=grade(fit(f,x[2]*z,x[3],x[4]),False,1.05)
    if u<.034:o=o*.6+60
    return film(o,n)
def black(t,n,d):return np.zeros((H,W,3),np.float32)
_strip=[None]
def title(t,n,d):
    if _strip[0] is None:
        P=[fit(IM['house'],1.1),fit(IM['oath'],1.1,.5,.4),fit(V.at(2735),1.2,.5,.42),fit(V.at(2872),1.45,.42,.35)];fh=950;gap=44;s=np.full((len(P)*(fh+gap)+gap+500,W,3),9,np.float32);m=np.zeros((fh,W-90),np.uint8)
        r=46;cv2.rectangle(m,(r,0),(W-90-r,fh),255,-1);cv2.rectangle(m,(0,r),(W-90,fh-r),255,-1)
        for a,b in((r,r),(W-90-r,r),(r,fh-r),(W-90-r,fh-r)):cv2.circle(m,(a,b),r,255,-1)
        for i,p in enumerate(P+[P[0]]):
            y=gap+i*(fh+gap);hh=min(fh,s.shape[0]-y);g=grade(cv2.resize(p,(W-90,fh)),False,.86,2.2);mm=m[...,None]/255.;s[y:y+hh,45:W-45]=(g*mm+9*(1-mm))[:hh]
        _strip[0]=s
    s=_strip[0];end=44+3*994-65;p=E(t/1.35);y=end*p+4*math.sin(t*3);v=(E((t+.033)/1.35)-p)*end
    o=cv2.warpAffine(s,np.array([[1,0,0],[0,1,-y]],np.float32),(W,H),borderValue=(9,9,9)).astype(np.float32)
    if v>6:o=cv2.blur(o,(1,int(min(v,160))|1))
    z=1+.03*t/d;o=cv2.warpAffine(o,cv2.getRotationMatrix2D((W/2,H/2),.25*math.sin(t*2),z),(W,H))
    o*=1-.35*clamp((t-1.2)/.6)
    a=clamp((t-1.45)/.7);b=clamp((t-1.95)/.55);t1,t2='IMPEACHMENT',' OF VICE PRESIDENT';sz=142
    if a>0:
        f=font('a',sz);w1=f.getlength(t1+' ');wt=f.getlength(t1+t2);x0=W/2-wt/2
        put(o,txt(scramble(t1,a,n) or ' ','a',sz,RED),x0,520,'l')
        if a>.5:put(o,txt(scramble(t2.strip(),clamp(a*2-1),n) or ' ','a',sz),x0+w1,520,'l')
    if b>0:put(o,txt(scramble('SARA DUTERTE',b,n) or ' ','a',sz),W/2,680)
    q=clamp((t-2.5)/.4);put(o,txt('One witness. Many, many objections.','e',34),W/2,782,alpha=q)
    put(o,txt('EPISODE 2','a',52,RED),W/2-120,880,alpha=clamp((t-2.8)/.2));put(o,txt('OBJECTION','a',52),W/2+100,880,alpha=clamp((t-3.0)/.2))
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
def opening(t,n,d):
    if t<4.0:
        o=vid(300,t,1.09,1.2,2.4,.6,.35,red='hall') if t<2.3 else vid(230,t-2.3,1.12,1.2,2,.55,.45)
        o=film(o*(1-BOT*.8),n);typed(o,t-.2,'July 7, 2026. Day 2',110,130);typed(o,t-1.0,'Senate of the Philippines, Pasay City',110,185)
    else:
        u=t-4.0;o=bg(24);p=E(u/.35);ph=grade(cv2.resize(IM['por'],(587,880)),False);sp=np.dstack([ph,np.ones(ph.shape[:2],np.float32)]);put(o,sp,560-60*(1-p),500,'c',p,1+.03*u,-2)
        put(o,txt('ATTENDANCE','a',92),960,250,'l',E(u/.25));rect(o,980,318,760*E(u/.4),5,RED)
        for i,(a,b,tt) in enumerate((('The Senate','present',1.35),('The trial','not required, the court says',2.15))):
            y=410+i*150;q=E((u-.15-.1*i)/.25);put(o,txt(a,'b',58),1060,y,'l',q);cv2.rectangle(o,(982,y-26),(1034,y+26),tuple(c*float(q) for c in(232,240,244)),4)
            if u>tt:
                put(o,txt(b,'e',36,(214,206,192)),1060,y+52,'l',clamp((u-tt)/.15))
                if not i:tick(o,1002,y)
        o=film(o,n)
    capT(o,t,[(.12,'July 7, 2026.'),(2.65,'Day two.'),(4.0,'The Vice President comes to the Senate,'),(5.85,'but not to the trial.')]);return o
def news1(t,n,d):
    if t<2.2:o=film(shot('spin',min(t*30,79))*(1-BOT*1.4),n,1,False)
    else:
        u=t-2.2;o=film(vid(2866,u,1.25,1.5,5,.42,.35)*(1-BOT),n);name(o,u-.1,'JOHN MARK CALILUNG','NBI senior agent, digital forensics')
    capT(o,t,[(.12,'The prosecution calls its first witness:'),(2.2,'Senior Agent John Mark Calilung,'),(4.1,'digital forensics, National Bureau of Investigation.')]);return o
def moves(t,n,d):
    o=film(vid(2655,t,1.07,1.15,3,.55,.45)*(1-BOT),n);name(o,t-.05,'ATTY. CARLO NARVASA','Defense counsel');cap(o,'The defense moves to keep him out, before he testifies.');return o
def biteA(t,n,d):
    o=film(vid(2678.9,t,1.9,2.1,3.8,.70,.42,red=False)*(1-BOT),n);name(o,t-.1,'SEN. FRANCIS ESCUDERO','Presiding officer');cap(o,'“The motion to exclude … is hereby denied.”');return o
def slam(t,n,d):
    k=37+t*30;o=shot('gavel',min(k,65),1.2)
    if 48<=k<50:o=o*1.25+18
    return film(o,n,1,False)
def video(t,n,d):
    o=dim(grade(cv2.GaussianBlur(fit(V.at(2735+t*.3),1.2),(0,0),16),False),.26)
    if t<3.35:
        f=V.at(3565);h,w=f.shape[:2];f=f[int(.075*h):int(.80*h),int(.095*w):int(.705*w)];f=grade(cv2.resize(f,(820,int(820*f.shape[0]/f.shape[1]))),False,.8);f=cv2.GaussianBlur(f,(0,0),1.6);p=E(t/.4)
        put(o,np.dstack([f,np.ones(f.shape[:2],np.float32)]),560,470+60*(1-p),'c',p,1.0+.03*t,-3);put(o,txt('THE EVIDENCE','a',100),1040,330,'l',E((t-.1)/.25));typed(o,t-.6,'A video from an online',1040,440,46,34);typed(o,t-1.3,'press conference,',1040,500,46,34);typed(o,t-1.8,'November 2024',1040,560,46,34)
    else:
        u=t-3.35;f=V.at(8368+u);h,w=f.shape[:2];f=f[int(.135*h):int(.70*h),int(.115*w):int(.47*w)];k=1.06+.012*u;f=grade(cv2.resize(f,(1080,int(1080*f.shape[0]/f.shape[1]))),False,1.25);p=E(u/.3)
        put(o,np.dstack([f,np.ones(f.shape[:2],np.float32)]),W/2,440,'c',p,k);rect(o,W/2-590,58,8,64,RED,p);put(o,txt('PLAYED IN COURT, JULY 7','a',46),W/2-575,90,'l',p)
        stamp(o,t-10.75,'SHE DENIES THE CHARGE',W/2,815,-4,112,WHITE)
    o=film(o*(1-BOT*.8),n);capT(o,t,[(.12,'The evidence is a video from November 2024.'),(3.4,'In it, Duterte says she has already told someone'),(5.7,'to kill the President, the First Lady, and the former Speaker,'),(8.85,'if she is killed first.'),(10.75,'She denies the charge.')]);return o
def setup(t,n,d):
    o=film(vid(3390,t,1.07,1.14,3,.5,.45,red=False)*(1-BOT),n);put(o,txt('STEP 1: ASK A QUESTION','a',84),90,150,'l',E(t/.25))
    if t>2.1:put(o,txt('Should be quick.','e',46,(214,206,192)),92,242,'l',clamp((t-2.1)/.12))
    capT(o,t,[(.05,'Now, all the prosecution has to do is ask a question.')]);return o
LG=('AMANDO LIGUTAN','Prosecutor');NV=('CARLO NARVASA','Defense counsel')
def who_(o,p,off=False):put(o,txt(p+(' (OFF CAMERA)' if off else ''),'a',44),W/2,905)
def biteB(t,n,d):
    o=film(vid(7526.85,t,1.07,1.22,3.6,.6,.45,red=False)*(1-BOT),n);k=(t>1.75)+(t>2.4);counter(o,int(k),t-(2.4 if k>1 else 1.75))
    if t<1.7:cap(o,'“Are you done?”')
    else:cap(o,'“Objection! Objection, Your Honor.”');who_(o,'NARVASA, DEFENSE',True)
    if t<1.7:who_(o,'LIGUTAN, PROSECUTION')
    return o
def biteC(t,n,d):
    o=film(vid(7950.8,t,1.07,1.18,7.7,.5,.45,red=False)*(1-BOT),n);counter(o,3 if t>.3 else 2,t-.3)
    for a,s,p in((3.9,'“Your Honor, the pauses of the prosecution are very confusing.”','NARVASA, DEFENSE'),(1.45,'“Wait, I’m not yet done.”','LIGUTAN, PROSECUTION'),(0,'“Objection, Your Honor.”','NARVASA, DEFENSE')):
        if t>=a:cap(o,s);who_(o,p,a<3);break
    return o
def biteT(t,n,d):
    o=film(vid(7999.1,t,1.1,1.16,1.8,.5,.45,red=False)*(1-BOT),n);counter(o,3,9);cap(o,'“Maybe it’s the tone. I’ll be quick.”');who_(o,'LIGUTAN, PROSECUTION',t<1.4);return o
def biteU(t,n,d):
    o=vid(8004.55,t,1.25,1.32,2.6,.5,.42,red=False)
    if t<.07:o=o*.5+110
    o=film(o*(1-BOT),n);q=t>1.6;counter(o,4 if q else 3,t-1.6);cap(o,'“Objection, Your Honor.”' if q else '“…did you investigate?”');who_(o,'NARVASA, DEFENSE' if q else 'LIGUTAN, PROSECUTION',q);return o
def biteD(t,n,d):
    o=film((vid(8012.85,t,1.1,1.15,5,red=False) if t<.9 else vid(8012.85,t,1.9,2.15,5,.70,.42,red=False))*(1-BOT),n);name(o,t-.95,'SEN. FRANCIS ESCUDERO','Presiding officer');cap(o,'“Counsel for respondent, a bit of patience. Let the counsel finish.”');return o
def biteE(t,n,d):
    o=film(vid(8024.75,t,1.1,1.2,3.6,.5,.42,red=False)*(1-BOT),n);q=t>1.0;counter(o,5 if q else 4,t-1.0);cap(o,('“Objection, Your Honor. Vague.”' if t<2.75 else '“Not leading.”') if q else '“How is that leading?”');who_(o,'NARVASA, DEFENSE' if q else 'LIGUTAN, PROSECUTION',q and t<2.5);return o
def tally(t,n,d):
    o=film(shot('desk',t*30)*(1-BOT*1.4),n,1,False)
    if t>1.0:counter(o,'25+' if t>1.75 else str(min(25,5+int((t-1.0)*27))),t-1.75 if t>1.75 else 9)
    cap(o,'Rappler counted at least twenty-five objections in one day.');return o
def job(t,n,d):
    o=film(shot('desk',min(89+t*30,206))*(1-BOT*1.4),n,1,False);cap(o,'The defense says: when a question is improper, a lawyer must object.');return o
def who(t,n,d,s=0,c='And online, the public had one question.'):
    o=film(shot('glide',min(s+t*30,118))*(1-BOT*1.4),n,1,False);cap(o,c);return o
def score(t,n,d):
    o=dim(grade(fit(V.at(9225+t),1.1),False),.24);put(o,txt('DAY 2: FINAL SCORE','a',104),W/2,150,'c',E(t/.25));rect(o,W/2-520*E(t/.4),226,1040*E(t/.4),5,RED)
    for i,(a,b,tt) in enumerate((('Witnesses','1',2.05),('Videos','1',3.6),('Objections','25+',5.1))):
        q=t-tt;y=345+i*175;put(o,txt(a,'b',84),420,y,'l',E(q/.2));s=b
        if i==2 and .1<q<.8:s=str(random.Random(n//2).randrange(4,99))
        put(o,txt(s,'a',150,RED if i==2 else WHITE),1500,y,'r',clamp((q-.1)/.08),1+.5*(1-E((q-.1)/.18)))
    o=film(o,n);capT(o,t,[(.12,'Day two’s final score.'),(2.05,'One witness.'),(3.6,'One video.'),(5.1,'Twenty-five objections, at least.')]);return o
def nxt(t,n,d):
    o=shot('end',min(t*30,141),1.15);x=1010;put(o,txt('NEXT EPISODE','a',58,RED),x,250,'l',E(t/.25));put(o,txt('THE DEFENSE','a',150),x,385,'l',E((t-.15)/.25));put(o,txt('ASKS','a',150),x,555,'l',E((t-.3)/.25))
    put(o,txt('July 8, 2026','e',42),x,690,'l',clamp((t-.7)/.2));q=clamp((t-.9)/.3)
    for i,l in enumerate(('Footage: Senate of the Philippines. Photos: public domain (OVP, Senate, House).','News pages recreated. Headlines: Inquirer, Rappler, Interaksyon, PhilSTAR Life, Philstar. Narration: AI voice.')):put(o,txt(l,'b',27,(190,182,168)),W/2,1010+i*34-10,'c',q)
    o=film(o,n);put(o,txt('Next: the defense asks the questions.' if t<2.75 else 'Bring more snacks.','b',50),W/2,925);return o*clamp((d-t)/.4)
FN=dict(flash=flash,black=black,title=title,open=opening,news1=news1,moves=moves,biteA=biteA,slam=slam,video=video,setup=setup,biteB=biteB,biteC=biteC,biteT=biteT,biteU=biteU,biteD=biteD,biteE=biteE,tally=tally,job=job,who=who,who2=lambda t,n,d:who(t,n,d,ST['who'][1]*30,'“Who’s counting?”'),score=score,next=nxt)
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
