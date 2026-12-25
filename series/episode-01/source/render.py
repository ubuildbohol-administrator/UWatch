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
C1=('Interaksyon','July 6, 2026','Marcoleta arrested over plunder charge ahead of impeachment trial')
C2=('Khaleej Times','July 2026','Philippine senator Marcoleta arrested for plunder hours before Duterte impeachment trial')
C3=('Philstar.com','July 6, 2026','Chiz settles threshold question: 16 to convict Sara Duterte')
C4=('The Star (Malaysia)','July 7, 2026',"Duterte's impeachment trial begins")
C5=('Philstar.com','July 7, 2026','Chiz presides impeachment court: VP Sara trial begins')
C6=('The Freeman','July 6, 2026','Senate becomes a courtroom as Sara Duterte trial opens')
def shot(s,i,gain=1.12):
    f=cv2.imread(f'shots/{s}/{max(int(i),0):04d}.jpg').astype(np.float32);m=(np.clip((f[...,2]-1.35*np.maximum(f[...,0],f[...,1])-10)/25,0,1)*np.clip((f[...,0]-.78*f[...,1])/6,0,1))[...,None]  # marker red only; brown wood has far less blue
    g=np.clip(f@np.array([.114,.587,.299],np.float32)/255*gain,0,1);g=np.clip(g+.16*(g-.45)*(1-abs(2*g-1)),0,1)*255;o=np.stack([g*.89,g*.965,g],2);return o*(1-m)+f*np.array([.85,.8,1.12],np.float32)*m
def press_page(k,u):
    f=cv2.imread(f'pages/{k}.png');M=cv2.getRotationMatrix2D((750,560),(-1)**int(k[1])*(5+8*u),1.18+.9*u);M[:,2]+=(W/2-750,H/2-430);return cv2.warpAffine(f,M,(W,H),flags=cv2.INTER_AREA,borderValue=(16,17,18))
def bg(o=26):return np.full((H,W,3),o,np.float32)*np.array([.92,.96,1],np.float32)
def dim(f,k):return f*k
def vid(t0,t,z0=1.07,z1=1.12,d=5,cx=.5,cy=.5,**k):return grade(fit(V.at(t0+t),z0+(z1-z0)*t/d,cx,cy),**k)
# ---- scenes: (t local, frame n, duration)
FL=[('v',1.5,1.75,.12,.5),('i','oath',1.2,.5,.45),('c','p6'),('v',2705,1.4,.5,.42),('i','hag',1.0,.5,.35),('v',562,1.5,.42,.35),('s','press'),('v',4846,1.3,.5,.4),('v',7293,1.1,.5,.5),('v',8751,1.1,.55,.5),('v',50,1.7,.18,.45),('c','p3'),('i','por',1.0,.5,.4)]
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
        P=[fit(IM['house'],1.1),fit(IM['oath'],1.1,.5,.4),fit(V.at(2705),1.2,.5,.42),fit(IM['hag'],1.0,.5,.3)];fh=950;gap=44;s=np.full((len(P)*(fh+gap)+gap+500,W,3),9,np.float32);m=np.zeros((fh,W-90),np.uint8)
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
    q=clamp((t-2.5)/.4);put(o,txt('The charges are serious. The procedure is trying its best.','e',34),W/2,782,alpha=q)
    put(o,txt('EPISODE 1','a',52,RED),W/2-150,880,alpha=clamp((t-2.8)/.2));put(o,txt('POINT OF ORDER','a',52),W/2+130,880,alpha=clamp((t-3.0)/.2))
    if d-t<.12:o*=clamp((d-t)/.12)
    return film(o,n,1.6)
def typed(o,t,s,x,y,size=42,cps=26):
    k=int(max(t,0)*cps)
    if k>0:put(o,txt(s[:k] or ' ','e',size),x,y,'l')
def opening(t,n,d):
    if t<1.9:o=vid(51.0,t,2.4,2.55,2,.2,.45,red='all')
    elif t<3.7:o=vid(100.5,t-1.9,1.35,1.42,2,.47,.3,red=False)
    else:o=vid(199.5,t-3.7,1.07,1.15,2.5)
    o=film(o*(1-BOT*.8),n);typed(o,t-.2,'July 6, 2026. 2:01 PM',110,130);typed(o,t-1.1,'Senate of the Philippines, Pasay City',110,185)
    capvo(o,t,['July 6, 2026.','The Senate puts on its robes,','and lawmakers become judges.']);return o
def absent(t,n,d):
    if t<5.6:
        o=bg(24);p=E(t/.6);ph=grade(cv2.resize(IM['por'],(587,880)),False);sp=np.dstack([ph,np.ones(ph.shape[:2],np.float32)]);put(o,sp,560-60*(1-p),500,'c',p,1+.03*t,-2)
        put(o,txt('ATTENDANCE','a',92),960,250,'l',E((t-.5)/.3));rect(o,980,318,760*E((t-.6)/.5),5,RED)
        for i,(a,b,tt) in enumerate((('Vice President Sara Duterte','not in the room',3.2),('Her lawyers','present',4.85),)):
            y=410+i*150;q=E((t-.9-.25*i)/.3);put(o,txt(a,'b',58),1060,y,'l',q);cv2.rectangle(o,(982,y-26),(1034,y+26),tuple(c*float(q) for c in(232,240,244)),4)
            if t>tt:
                put(o,txt(b,'e',36,(214,206,192)),1060,y+52,'l',clamp((t-tt)/.15))
                if i:cv2.line(o,(992,y),(1006,y+16),(44,30,210),9,cv2.LINE_AA);cv2.line(o,(1006,y+16),(1042,y-34),(44,30,210),9,cv2.LINE_AA)
        o=film(o,n)
    else:
        u=t-5.6;o=film(vid(8701,u,1.08,1.14,3)*(1-BOT*.8),n);typed(o,u,'Allowed under the trial rules.',110,130,cps=40)
    capvo(o,t,['On trial: Vice President Sara Duterte.',"She isn't in the room.",'Her lawyers are, which the rules allow.']);return o
def news1(t,n,d):
    o=shot('press',t*30) if t<1. else shot('desk',min((t-1.)*30,188))
    o=film(o*(1-BOT*1.4),n,1,False)
    capvo(o,t,['That same morning, Sen. Rodante Marcoleta','is arrested on a plunder charge.','The court is down a judge before it even begins.']);return o
def first(t,n,d):
    o=film(vid(546,t,1.07,1.2,3.2,.55,.4,red='hall')*(1-BOT*.8),n);put(o,txt('STEP 1: PICK WHO PRESIDES','a',84),110-20,170,'l',E(t/.3))
    if t>2.45:put(o,txt('Our guess: five minutes.','e',46,(214,206,192)),92,262,'l',clamp((t-2.45)/.12))
    capvo(o,t,['First order of business: pick who presides.','Should be quick.']);return o
def counter(o,k,t):
    if k:rect(o,1500,90,340,150,INK,.82);rect(o,1500,90,10,150,RED);put(o,txt('POINTS OF ORDER','b',36,(214,206,192)),1532,126,'l');put(o,txt(f'x{k}','a',82),1532,190,'l',1,1+.35*(1-E(t/.2)))
def biteA(t,n,d):
    o=film(vid(559.75,t,1.3,1.42,2.3,.47,.35,red=False)*(1-BOT),n);counter(o,1 if t>.25 else 0,t-.25);cap(o,'“Point of order, Mr. Presiding Officer.”',t/.1)
    stamp(o,t-.35,'POINT OF ORDER',620,330);return o
def biteB(t,n,d):
    T=[1845.2,1846.3,1847.6];g=[x-1844.25 for x in T];k=sum(t>=x for x in g);o=film(vid(1844.25,t,1.07,1.22,4.8,.52,.4)*(1-BOT),n)
    counter(o,1+k,t-(g[k-1] if k else -9));name(o,t-.1,'SEN. ALAN PETER CAYETANO','Senator-judge')
    cap(o,'“A higher point of order than the point of order in the rules' if t<3.0 else 'is a point of order in the Constitution.”');return o
def notquick(t,n,d):
    p=clamp(t/d);o=film(grade(fit(V.at(600+int(p*24)*85),1.08),False)*.5,n);m=int(9+37*p);put(o,txt(f'2:{m:02d} PM','a',300),W/2,470);capvo(o,t,['It was not quick.']);return o
def biteC(t,n,d):
    o=film(vid(2662.55,t,1.07,1.12,5,red='hall' if t>CUT else True)*(1-BOT),n);x=t+2662.55
    if t<CUT:cap(o,'“I’m allowed to object, and I’m allowed to explain my objection.”');put(o,txt('CAYETANO','a',44),W/2,905)
    else:cap(o,'“You are allowed to object, but we will proceed.”');put(o,txt('GATCHALIAN, SENATE PRESIDENT','a',44),W/2,905)
    return o
def later(t,n,d):
    o=film(vid(2702,t*1.0,1.25,1.4,2.2,.5,.45,red='hall')*(1-BOT),n);put(o,txt('37 MINUTES LATER','a',120),W/2,190,'c',E(t/.2),1+.4*(1-E(t/.2)));capvo(o,t,['Thirty-seven minutes later, they vote.']);return o
def tally(t,n,d):
    if t>1.45:
        k=(t-1.45)*30;o=shot('gavel',min(k,65),1.2)
        if 48<=k<50:o=o*1.25+18
        o=film(o*(1-BOT*.6),n,1,False);cap(o,'Francis Escudero gets the gavel.');return o
    o=dim(grade(cv2.GaussianBlur(fit(V.at(2706+t),1.2),(0,0),10),False),.38)
    for i in range(12):
        q=E((t-.1-i*.045)/.18);rect(o,150+(i%4)*112,300+(i//4)*112,96*q,96*q,RED,q)
    for i in range(8):
        q=E((t-.45-i*.045)/.18);rect(o,1330+(i%4)*112,300+(i//4)*112,96*q,96*q,WHITE,q)
    put(o,txt('12','a',330),805,455,'c',E((t-.2)/.2));put(o,txt('8','a',330),1165,455,'c',E((t-.6)/.2));rect(o,985,445,70*E((t-.5)/.2),22,RED)
    put(o,txt('For Escudero to preside','b',46),366,700,'c',E((t-.4)/.3));put(o,txt('Against','b',46),1546,700,'c',E((t-.8)/.3))
    o=film(o*(1-BOT*.5),n);cap(o,'Twelve to eight.');return o
def biteD(t,n,d):
    o=film(vid(4845,t,1.45,1.6,3.6,.51,.4)*(1-BOT),n);name(o,t-.1,'SEN. FRANCIS ESCUDERO','Presiding officer');cap(o,'“I did not seek, nor did I ask for, this responsibility.”');return o
def sixteen(t,n,d):
    o=bg(22);put(o,txt('16','a',620),560,470,'c',E(t/.25),1+.25*(1-E(t/.25)));put(o,txt('votes to convict','b',72),560,815,'c',E((t-.3)/.3))
    for i in range(24):
        q=E((t-.35-i*.03)/.15);x,y=1080+(i%6)*118,250+(i//6)*118;on=i<16;cv2.circle(o,(x,y),int(42*q),(44,30,200) if on else (92,92,92),-1 if on else 4,cv2.LINE_AA)
    put(o,txt('Two-thirds of 24 senators.','b',46),1040,720,'l',E((t-1.1)/.3));put(o,txt('Remember this number.','e',42,RED),1040,785,'l',clamp((t-1.8)/.15))
    o=film(o,n);capvo(o,t,['His first big ruling: sixteen votes to convict.']);return o
CH=[('Threats','Alleged threats against the President and others',1.0),('Confidential funds','Alleged misuse, Vice President’s office and DepEd',2.05),('Bribery','Alleged payments to DepEd officials',3.25),('Unexplained wealth','Alleged wealth beyond declared assets',4.0)]
def charges(t,n,d):
    o=dim(grade(fit(V.at(200+t),1.15),False),.2);put(o,txt('FOUR CHARGES','a',92),110,140,'l',E(t/.25));rect(o,130,206,1660*E((t-.1)/.5),5,RED)
    for i,(a,b,tt) in enumerate(CH):
        q=E((t-tt)/.25);y=300+i*145;put(o,txt(a,'a',76),110-40*(1-q),y,'l',q);put(o,txt(b,'b',44,(214,206,192)),800,y+4,'l',q*(1-clamp((t-(d-1.5))/.15)))
    stamp(o,t-(d-1.35),'SHE DENIES THEM ALL',W/2+400,520,-6,112,WHITE);o=film(o,n)
    capvo(o,t,['Four charges: alleged threats,','confidential funds, bribery, and unexplained wealth.','She denies them all.']);return o
def side(which,t,n,d,talk):
    pr=which=='pros';t0=7292.65 if pr else 8749.55;off=0 if talk else -(d-t)
    o=film(grade(fit(V.at(t0+(t if talk else off)),1.07+.02*t,.5,.5),False)*(1-BOT),n)
    put(o,txt('PROSECUTION' if pr else 'DEFENSE','a',100),110 if pr else W-110,150,'l' if pr else 'r',1 if talk else E(t/.2))
    if talk:
        name(o,t-.05,'REP. GERVILLE LUISTRO' if pr else 'ATTY. SHEILA SISON','Lead prosecutor' if pr else 'Lead defense counsel')
        cap(o,'“These are four chapters of the same story.”' if pr else '“The burden of proof never shifts.”')
    else:cap(o,'The prosecution says:' if pr else 'The defense says:')
    return o
def news2(t,n,d):
    return cap2(film(shot('heads',min(t*30,91))*(1-BOT*1.4),n,1,False),'By the next day, it is all over the news.')
def cap2(o,s):cap(o,s);return o
def score(t,n,d):
    o=dim(grade(fit(V.at(6897+t),1.1),False),.24);put(o,txt('DAY 1: FINAL SCORE','a',104),W/2,150,'c',E(t/.25));rect(o,W/2-520*E(t/.4),226,1040*E(t/.4),5,RED)
    dv=vl(12);R=[('Opening statements','2',1.5),('Witnesses','0',2.8),('Points of order','?',4.05)]
    for i,(a,b,tt) in enumerate(R):
        q=t-tt;y=345+i*175;put(o,txt(a,'b',84),420,y,'l',E(q/.2))
        s=b
        if b=='?' and .1<q<1.45:s=str(random.Random(n//2).randrange(4,99))
        put(o,txt(s,'a',150,RED if b=='?' else WHITE),1500,y,'r',clamp((q-.1)/.08),1+.5*(1-E((q-.1)/.18)))
    o=film(o,n);capvo(o,t,['Day one’s final score:','two opening statements,','zero witnesses, and so many','points of order, we lost count.']);return o
def nxt(t,n,d):
    o=shot('end',min(t*30,141),1.15);x=1010;put(o,txt('NEXT EPISODE','a',58,RED),x,250,'l',E(t/.25));put(o,txt('THE FIRST','a',170),x,385,'l',E((t-.15)/.25));put(o,txt('WITNESS','a',170),x,570,'l',E((t-.3)/.25))
    put(o,txt('July 7, 2026','e',42),x,700,'l',clamp((t-.7)/.2))
    q=clamp((t-.9)/.3)
    for i,l in enumerate(('Footage: Senate of the Philippines. Photos: public domain (OVP, Senate, House).','News pages recreated. Headlines: Interaksyon, Khaleej Times, Philstar, The Freeman, The Star. Narration: AI voice.')):put(o,txt(l,'b',27,(190,182,168)),W/2,1010+i*34-10,'c',q)
    o=film(o,n)
    i=vl(13)
    if t<i+.4:put(o,txt('Next: the first witness takes the stand.' if t<2.65 else 'Bring snacks.','b',50),W/2,925)
    return o*clamp((d-t)/.5)
FN=dict(flash=flash,black=black,title=title,open=opening,absent=absent,news1=news1,first=first,biteA=biteA,biteB=biteB,notquick=notquick,biteC=biteC,later=later,tally=tally,biteD=biteD,sixteen=sixteen,charges=charges,
 pros=lambda t,n,d:side('pros',t,n,d,0),biteE=lambda t,n,d:side('pros',t,n,d,1),defn=lambda t,n,d:side('def',t,n,d,0),biteF=lambda t,n,d:side('def',t,n,d,1),news2=news2,score=score,next=nxt)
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
