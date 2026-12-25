import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from render import C1,C2,C3,C4,C5,C6,V
W,H=1500,2000;INK=(24,22,20);M=64
fn=lambda k,s:ImageFont.truetype({'bl':'font/black.ttf','h':'font/serif.ttf','b':'C:/Windows/Fonts/times.ttf','bb':'C:/Windows/Fonts/timesbd.ttf','i':'C:/Windows/Fonts/timesi.ttf'}[k],s)
BODY=("The Senate convened as an impeachment court on Monday, July 6, for the trial of Vice President Sara Duterte. Senators took their seats in maroon robes and sat as judges. "
"The Vice President was not in the session hall. Her lawyers appeared for her, which the trial rules allow. She denies all four charges. "
"The first question of the day was who should preside. It began with a point of order a little after two in the afternoon and ended with a vote. Twelve senators voted for Senator Francis Escudero to preside, and eight voted against. "
"Once in the chair, Escudero told the court that sixteen votes were needed to convict, two-thirds of all twenty-four senators. "
"The articles cover alleged threats, alleged misuse of confidential funds, alleged bribery and alleged unexplained wealth. "
"Representative Gerville Luistro opened for the prosecution. She said the four articles were four chapters of the same story. "
"Attorney Sheila Sison opened for the defense. She told the court that the burden of proof never shifts. "
"No witness testified on the first day. The first was due to take the stand on July 7. "
"Hours before the trial opened, Senator Rodante Marcoleta was arrested on a plunder charge. ")
def wrap(f,s,w):
    L=[];c=''
    for q in s.split():
        if f.getlength((c+' '+q).strip())>w:L.append(c);c=q
        else:c=(c+' '+q).strip()
    return L+[c]
def cols(d,x,y,w,h,n,start=0,size=25):
    f=fn('b',size);g=30;cw=(w-g*(n-1))/n;words=(BODY*9).split();words=words[start:];L=wrap(f,' '.join(words[:2600]),cw);lh=int(size*1.16);k=0
    for c in range(n):
        cx=x+c*(cw+g)
        if c:d.line((cx-g/2,y,cx-g/2,y+h),fill=(120,114,104),width=1)
        for r in range(int(h//lh)):
            ws=L[k].split();k+=1;sp=(cw-sum(f.getlength(q) for q in ws))/max(len(ws)-1,1);xx=cx
            for q in ws:d.text((xx,y+r*lh),q,font=f,fill=INK);xx+=f.getlength(q)+sp
def halftone(t,w,h,z=(0,0,1,1)):
    f=V.at(t);ih,iw=f.shape[:2];f=f[int(z[1]*ih):int(z[3]*ih),int(z[0]*iw):int(z[2]*iw)];s=max(w/f.shape[1],h/f.shape[0]);f=cv2.resize(f,None,fx=s,fy=s);y=(f.shape[0]-h)//2;x=(f.shape[1]-w)//2
    g=cv2.cvtColor(f[y:y+h,x:x+w],cv2.COLOR_BGR2GRAY).astype(np.float32)/255;g=cv2.createCLAHE(2.,(8,8)).apply((g*255).astype(np.uint8)).astype(np.float32)/255
    yy,xx=np.mgrid[0:h,0:w];a=.785;p=5.;u=(xx*np.cos(a)+yy*np.sin(a))/p;v=(-xx*np.sin(a)+yy*np.cos(a))/p;dot=(np.cos(2*np.pi*u)+np.cos(2*np.pi*v))/4+.5
    return np.clip((g-dot*.75-.1)*3+.75,0,1)
def page(name,C,pic,z,capt,side,day,start,size=128):
    outlet,_,head=C;im=Image.new('RGB',(W,H),(226,218,200));d=ImageDraw.Draw(im)
    f=fn('bl',143);t='The Impeachment Times';d.text((W/2-f.getlength(t)/2,34),t,font=f,fill=INK)
    d.rectangle((M,212,W-M,217),fill=INK);d.rectangle((M,258,W-M,260),fill=INK);f=fn('b',28)
    d.text((M,222),day,font=f,fill=INK);s='Recreated page for this series';d.text((W/2-f.getlength(s)/2,222),s,font=f,fill=INK);s='Day 1';d.text((W-M-f.getlength(s),222),s,font=f,fill=INK)
    f=fn('h',size);L=wrap(f,head,W-2*M);y=272;lh=int(size*1.13);R=[]
    for l in L:w=f.getlength(l);x=W/2-w/2;d.text((x,y),l,font=f,fill=INK);R.append((x,y,w));y+=lh
    f=fn('i',38);s='Headline as published by '+outlet;d.text((W/2-f.getlength(s)/2,y+30),s,font=f,fill=INK);y+=88;d.rectangle((M,y,W-M,y+2),fill=INK);y+=20
    pw,ph=930,560;g=halftone(pic,pw,ph,z);a=np.array(im);a[y:y+ph,M:M+pw]=np.array(INK)+(np.array((226,218,200))-np.array(INK))*g[...,None];im=Image.fromarray(a);d=ImageDraw.Draw(im)
    d.text((M,y+ph+8),capt,font=fn('i',27),fill=INK);sx=M+pw+34;sw=W-M-sx;f=fn('bb',50);yy=y
    for l in wrap(f,side,sw):d.text((sx,yy),l,font=f,fill=INK);yy+=52
    cols(d,sx,yy+14,sw,y+ph+30-yy,1,start+40);y+=ph+58;d.rectangle((M,y,W-M,y+2),fill=INK);cols(d,M,y+18,W-2*M,H-y-70,4,start)
    a=np.array(im).astype(np.float32);rg=np.random.RandomState(start+1);a*=1+cv2.GaussianBlur(rg.normal(0,1,(H,W)).astype(np.float32),(0,0),1.2)[...,None]*.05+cv2.GaussianBlur(rg.normal(0,1,(H,W)).astype(np.float32),(0,0),60)[...,None]*2.2
    a*=1-.10*np.exp(-((np.arange(H)-H/2)/10)**2)[:,None,None]
    cv2.imwrite(f'pages/{name}.png',np.clip(a,0,255).astype(np.uint8)[...,::-1])
    m=np.full((H,W),255,np.uint8)
    for i,(x,yy,w) in enumerate(R):
        x0,x1=int(x-12),int(x+w+12);m[yy+int(size*.2):yy+int(size*1.22),x0:x1]=(240*(i+np.linspace(0,1,x1-x0))/len(R)).astype(np.uint8)
    cv2.imwrite(f'pages/{name}_m.png',m)
hall=(0,.04,1,1)
page('p1',C1,546,hall,'The Senate session hall as the court opens, July 6.','Trial opens hours later','Monday, July 6, 2026',0)
page('p2',C2,6897,(0,.05,.21,.62),'The Senate seal beside the rostrum, July 6.','Twelve to eight: Escudero presides','July 2026',63,112)
page('p3',C3,4846,(0,.03,1,.9),'Sen. Francis Escudero addresses the court.','Two-thirds of 24 is sixteen','Monday, July 6, 2026',90)
page('p4',C4,8701,(0,.03,1,1),'The defense table and the lectern on Day 1.','No witnesses until Day 2','Tuesday, July 7, 2026',140,150)
page('p5',C5,2705,hall,'Senators raise their hands in the vote on who presides.','Vote settles first question','Tuesday, July 7, 2026',180,136)
page('p6',C6,200,hall,'Senator-judges in their robes, July 6.','Both sides make their openings','Monday, July 6, 2026',210,136)
