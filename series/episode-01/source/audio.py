import numpy as np,wave
from scipy.signal import butter,sosfilt
from tl import *
SR=48000;N=int(TOTAL*SR);rg=np.random.RandomState(2)
def rd(p):
    w=wave.open(p);a=np.frombuffer(w.readframes(w.getnframes()),np.int16).astype(np.float32)/32768;a=a.reshape(-1,w.getnchannels());return np.repeat(a,2,1) if a.shape[1]==1 else a
def flt(x,f,k='low',o=2):return sosfilt(butter(o,f,k,fs=SR,output='sos'),x,axis=0)
mus,fx,vox=[np.zeros((N,2),np.float32) for _ in range(3)]
def add(b,t,s,g=1.,pan=0.):
    i=int(t*SR);s=s if s.ndim==2 else np.stack([s*(1-max(pan,0)),s*(1+min(pan,0))],1)
    if i<0 or i>=N:return
    n=min(len(s),N-i);b[i:i+n]+=s[:n]*g
T=lambda d:np.arange(int(d*SR))/SR
def boom(d=2.2,f=46):t=T(d);return np.tanh(2.2*np.sin(2*np.pi*(f*t+38*(1-np.exp(-t*16))/16*2.2))*np.exp(-t*2.3))*.8+flt(rg.normal(0,1,len(t)),900)*np.exp(-t*28)*.9
def thud():t=T(.35);return np.sin(2*np.pi*(80*t+5*(1-np.exp(-t*40))))*np.exp(-t*16)+flt(rg.normal(0,1,len(t)),1800)*np.exp(-t*60)*1.2
def click():t=T(.07);x=flt(rg.normal(0,1,len(t)),1800,'high');return x*np.exp(-t*90)+np.roll(x,int(.028*SR))*np.exp(-abs(t-.028)*150)*.6
def tick(f=1900):t=T(.05);return np.sin(2*np.pi*f*t)*np.exp(-t*110)
def key():t=T(.03);return flt(rg.normal(0,1,len(t)),2500,'high')*np.exp(-t*170)
def whoosh(d=.6):t=T(d);x=rg.normal(0,1,len(t));e=np.sin(np.pi*t/d)**3;return flt(flt(x,2400),300,'high')*e
def pluck(f,d=.32):t=T(d);return sum(np.sin(2*np.pi*f*k*t)*np.exp(-t*(11+6*k))/k**1.4 for k in range(1,6))
def note(f,d,a=.02):t=T(d);x=sum(np.sin(2*np.pi*f*(1+q)*k*t+k)/k for k in range(1,9) for q in(-.0025,.0025));e=np.minimum(t/a,1)*np.minimum((d-t)/min(.25,d/2),1);return x*e
def rise(d):t=T(d);return flt(rg.normal(0,1,len(t)),3500)*(t/d)**3+np.sin(2*np.pi*(120*t+160*t*t/d))*(t/d)**2*.4
def paper():t=T(.28);return flt(rg.normal(0,1,len(t)),1400,'high')*np.exp(-t*14)*np.clip(t*60,0,1)
mid=lambda m:440*2**((m-69)/12)
BT=60/132
a=lambda n:ST[n][0]
from scipy.signal import fftconvolve
# --- score: D minor, 132 bpm. Driving low strings, taiko, brass hits, high tremolo; it stops dead on the punchlines.
saw=lambda ph:2*(ph%1)-1
_n={}
def spic(m,ac=1.):
    if (m,ac) not in _n:
        t=T(.30);f=mid(m);x=sum(saw(f*(1+q)*t+k*.37) for k,q in enumerate((-.006,-.002,.003,.007)))/4;x+=flt(rg.normal(0,1,len(t)),2500,'high')*np.exp(-t*90)*.35
        b=flt(x,3200 if ac>1 else 1900);b=b+.5*flt(b,[250,900],'band');_n[m,ac]=b*np.clip(t/.004,0,1)*np.exp(-t*(11 if ac>1 else 15))*ac
    return _n[m,ac]
def pad(m,d,fc,trem=0.):
    t=T(d);f=mid(m);x=sum(saw(f*(1+q)*t+k*.31+.0006*np.sin(2*np.pi*(4.7+k*.3)*t)*f/50) for k,q in enumerate((-.005,-.002,.002,.005)))/4
    x=flt(x,fc);x=x*(1-trem*(.5+.5*np.sin(2*np.pi*13*t))) if trem else x;return x*np.clip(t/min(.5,d/3),0,1)*np.clip((d-t)/min(.3,d/3),0,1)
def braam(m=26,d=3.):
    t=T(d);x=sum(saw(mid(q)*(1+e)*t+k*.23) for k,(q,e) in enumerate(((m,-.004),(m,.004),(m+12,0),(m+12,.006),(m+19,0),(m+24,.003))))/3
    lo,hi=flt(x,260),flt(x,2200);e=np.exp(-t*1.9);return np.tanh((lo*(1-e*.5)+hi*e)*2.4)*np.clip(t/.03,0,1)*np.exp(-t*1.15)
def taiko(f=62,g=1.):t=T(.9);return np.tanh((np.sin(2*np.pi*(f*t+3.2*(1-np.exp(-t*30))))*np.exp(-t*6.5)+flt(rg.normal(0,1,len(t)),1200)*np.exp(-t*45)*1.1)*1.6)*g
TK=[taiko(62),taiko(88,.7),taiko(50,1.1)]
def hat():t=T(.06);return flt(rg.normal(0,1,len(t)),7000,'high')*np.exp(-t*85)
HT=[hat() for _ in range(6)]
CHD=[(38,(62,65,69)),(34,(58,62,65)),(31,(58,62,67)),(33,(57,61,64))]
PAT=[0,0,12,0,0,15,0,14,0,0,12,0,17,15,14,12]
def score_(t0,t1,lv=1.,big=False):
    """lv sets the energy; big adds the full drums and the brass"""
    S16=BT/4;n=int(round((t1-t0)/S16))
    for i in range(n):
        t=t0+i*S16;b=i%16;r,c=CHD[(i//32)%4];p=PAT[b]
        if r==33 and p in(15,17):p={15:16,17:19}[p]
        ac=1.5 if b in(0,6,10,12) else 1.;add(mus,t,spic(r+p,ac),.17*lv,.18*(-1)**i);add(mus,t,spic(r+12+p,ac),.09*lv,-.45)
        if i%32==0:
            L=min(32*S16,t1-t);add(mus,t,pad(r,L,420),.16*lv)
            for k,m in enumerate(c):add(mus,t,pad(m,L,1500),.040*lv,(k-1)*.6)
            add(mus,t,pad(c[2]+12,L,5200,.75),.026*lv*(1.6 if big else 1),.3);add(mus,t,pad(c[0]+24,L,6000,.75),.018*lv*(1.6 if big else 1),-.3)
            if big:add(mus,t,braam(r-12 if r>36 else r,2.6),.24)
        if b in((0,3,6,10,12,14) if big else (0,6,10)):add(mus,t,TK[(b//3)%3],(.42 if b in(0,10) else .27)*lv)
        if i%2==0:add(mus,t,HT[i//2%6],.05*lv*(1.5 if b%4==0 else 1),.4)
def stop(t):add(mus,t,braam(26,2.2),.30);add(mus,t,TK[2],.6)
def tension(t0,t1):
    t=t0;k=0
    add(mus,t0,pad(74,t1-t0,5000,.8),.05,.3);add(mus,t0,pad(75,t1-t0,5000,.8),.035,-.3);add(mus,t0,pad(26,t1-t0,300),.16)
    while t<t1-.05:add(mus,t,tick(1900 if k%2 else 1500),.12);add(mus,t,TK[0],.16*(k%4==0));t+=BT/2;k+=1
def riser(t1,d,g=.16):
    t=T(d);f=70*2**(3*t/d);x=saw(np.cumsum(f)/SR)*.5+saw(np.cumsum(f*1.006)/SR)*.5;add(mus,t1-d,flt(x,2600)*(t/d)**2.2,g);add(mus,t1-d,flt(rg.normal(0,1,len(t)),[900,6000],'band')*(t/d)**3,g*.8)
FLN=13
for k in range(FLN):add(fx,k*2.3/FLN,click(),.5,(-1)**k*.4);add(fx,k*2.3/FLN,thud(),.22)
add(fx,.1,rise(2.2),.20);add(fx,a('black'),boom(3),.75)
tt=a('title');add(fx,tt,whoosh(1.3),.7);add(fx,tt+1.35,boom(3),.8);add(fx,tt+2.5,thud(),.5)
for k in range(24):add(fx,tt+1.45+k*.045,key(),.30,(-1)**k*.2)
Q=a('first')+.12+2.35  # "Should be quick": the music cuts out here
score_(a('title')+1.25,a('news1')-.25,.9);score_(a('news1'),Q-.1,1.,True);riser(a('news1'),1.6);riser(a('news1')+4.86,1.1,.12)
tension(Q+.35,a('notquick'));score_(a('biteC'),a('tally')-.1,.85);riser(a('tally'),1.9)
score_(a('tally'),a('charges'),1.,True);score_(a('charges'),a('news2')-.1,1.02,True);riser(a('charges'),1.3);riser(a('news2'),1.8)
LC=a('score')+.12+5.30  # "we lost count"
score_(a('news2'),LC-.12,1.1,True);riser(a('next'),.9);score_(a('next'),a('next')+2.62,1.05,True)
stop(a('news1')+4.86);stop(a('tally')+3.04);stop(a('news2'))
stop(a('next')+3.72)
add(mus,a('title')+1.25,braam(26,4),.42)
for k in range(int(2.3/(BT/4))):add(mus,k*BT/4,spic(38+(12 if k%4==2 else 0),1.5),.10+.10*k/20)
riser(2.3,2.2,.2)
for k in range(9):add(fx,a('notquick')+.1+k*.17,tick(1500 if k%2 else 1900),.35)
wet=np.stack([fftconvolve(mus[:,c],np.random.RandomState(c+5).normal(0,1,int(1.7*SR))*np.exp(-T(1.7)*3.6)*np.clip(T(1.7)/.012,0,1))[:N] for c in(0,1)],1);wet=flt(flt(wet,4500),180,'high');mus+=wet.astype(np.float32)*.012
for n in('open','absent','news1','tally','sixteen','charges','news2'):add(fx,a(n),boom(1.6),.38);add(fx,a(n)-.25,whoosh(.5),.4)
for k in range(21):add(fx,a('open')+.2+k/26,key(),.22)
for x in(3.2,4.85):add(fx,a('absent')+x,thud(),.35)
for k in range(12):add(fx,a('news1')+k*.09,paper(),.22,(-1)**k*.4)
for x in(1.2,4.86):add(fx,a('news1')+x-.2,whoosh(.35),.6);add(fx,a('news1')+x,paper(),.9);add(fx,a('news1')+x,thud(),.9)
def marker(d=1.1):t=T(d);return flt(rg.normal(0,1,len(t)),[1500,5000],'band')*(.35+.65*np.abs(np.sin(2*np.pi*2.2*t)))*np.clip((d-t)/.05,0,1)
for x in(1.55,5.05):add(fx,a('news1')+x,marker(),.16)
add(fx,a('biteA')+.35,thud(),1.)
for x in(1845.2,1846.3,1847.6):add(fx,a('biteB')+x-1844.25,pluck(mid(81),.5),.28);add(fx,a('biteB')+x-1844.25,thud(),.35)
add(fx,a('later'),thud(),.8)
for i in range(12):add(fx,a('tally')+.1+i*.045,tick(700+i*40),.25)
for i in range(8):add(fx,a('tally')+.45+i*.045,tick(500+i*30),.2)
for i in range(16):add(fx,a('sixteen')+.35+i*.03,tick(900+i*30),.16)
for x in(1.1,2.1,3.3,4.1):add(fx,a('charges')+x,thud(),.4)
add(fx,a('charges')+ST['charges'][1]-1.35,thud(),1.)
for n in('pros','defn'):add(fx,a(n),thud(),.6)
for i in range(4):add(fx,a('news2')+.16+i*20/30,paper(),.8,(-1)**i*.4);add(fx,a('news2')+.16+i*20/30,thud(),.9);add(fx,a('news2')-.05+i*20/30,whoosh(.3),.4)
def knock():t=T(.6);return (np.sin(2*np.pi*310*t)*np.exp(-t*38)+.6*np.sin(2*np.pi*735*t)*np.exp(-t*60)+.5*np.sin(2*np.pi*120*t)*np.exp(-t*22)+flt(rg.normal(0,1,len(t)),3000)*np.exp(-t*160))
add(fx,a('tally')+3.04,knock(),1.6);add(fx,a('open')-.05,knock(),1.2)
dv=vl(12)
for x in(1.44,2.74,4.0):add(fx,a('score')+x+.12,thud(),.7)
for i in range(16):add(fx,a('score')+4.2+i*.07,tick(1200+60*(i%3)),.16)
add(fx,a('next')+.15,boom(2.5),.7)
end=a('next')+.12+vl(13);
for t,i in VO:
    x=flt(rd(f'vo_us/{i}.wav'),85,'high');x=x+.45*flt(x,[2300,5200],'band',1)+.18*flt(x,[110,220],'band',1)  # broadcast tone: clear consonants, a little chest
    e=np.sqrt(flt((x**2).mean(1),18)[:,None].clip(1e-9));x*=np.minimum(1,(.12/e))**.55;x*=.115/np.sqrt((x**2).mean());add(vox,t,x,1.)
sen=None
import subprocess
for k,(t,s,d) in enumerate(BITE):
    if s==2662.55:d-=.14
    raw=subprocess.run(['ffmpeg','-v','error','-ss',str(s),'-t',str(d+.05),'-i','src/sen360.mp4','-af','highpass=f=90,lowpass=f=9000,loudnorm=I=-16:TP=-2,aresample=48000','-ac','2','-f','s16le','-'],capture_output=True).stdout
    x=np.frombuffer(raw,np.int16).astype(np.float32).reshape(-1,2)/32768;x=x[:int((d+.05)*SR)].copy();q=int(.03*SR);r=np.linspace(0,1,q)[:,None];x[:q]*=r;x[-q:]*=r[::-1];add(vox,t,x,1.)
MG=.76;env=np.abs(vox).max(1);w=int(.18*SR);cs=np.cumsum(np.pad(env,(w,w)));env=(cs[2*w:]-cs[:-2*w])[:N]/(2*w);duck=1-.59*np.clip(env/.05,0,1)
mus=np.tanh(mus*1.3);m=vox*1.05+mus*duck[:,None]*MG+fx*(1-.45*np.clip(env/.05,0,1))[:,None]*.55
f=int(.6*SR);m[-f:]*=np.linspace(1,0,f)[:,None]
m=np.tanh(m*1.05);m/=max(1,np.abs(m).max()/.97)
o=wave.open('out/mix.wav','w');o.setnchannels(2);o.setsampwidth(2);o.setframerate(SR);o.writeframes((m*32767).astype(np.int16).tobytes());o.close()
for n,b in dict(vox=vox,mus=mus*duck[:,None]*MG,fx=fx*.55).items():print(n,'rms dB',round(20*np.log10(np.sqrt((b**2).mean())+1e-9),1))
