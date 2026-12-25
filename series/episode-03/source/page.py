import cv2,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from render import C1,C2,C3,C5,C6,V
W,H=1500,2000;INK=(24,22,20);M=64
fn=lambda k,s:ImageFont.truetype({'bl':'font/black.ttf','h':'font/serif.ttf','b':'C:/Windows/Fonts/times.ttf','bb':'C:/Windows/Fonts/timesbd.ttf','i':'C:/Windows/Fonts/timesi.ttf'}[k],s)
BODY=("The impeachment court returned to its first witness on Wednesday, July 8, the third day of the trial of Vice President Sara Duterte. "
"Defense counsel Carlo Joaquin Narvasa questioned John Mark Calilung, a senior agent of the National Bureau of Investigation, for about eighty minutes. "
"The agent said the President, the First Lady and the former Speaker did not appear before the bureau during its investigation. "
"He said he had no personal knowledge of the alleged assassin. The prosecution said other witnesses would speak to that point. "
"The agent told the court that prosecutors later certified the evidence as sufficient for preliminary investigation. "
"Private prosecutor Amando Virgil Ligutan objected often. The defense said the statement in the video must be read in context. "
"The Vice President denies the charges. Presiding officer Francis Escudero asked counsel on both sides to settle down. "
"Senator-judges asked how the video was checked and whether the threat was conditional. The agent said it was absolute. "
"The prosecution chose not to conduct a redirect. The court adjourned until Monday, July 13. ")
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
    d.text((M,222),day,font=f,fill=INK);s='Recreated page for this series';d.text((W/2-f.getlength(s)/2,222),s,font=f,fill=INK);s='Day 3';d.text((W-M-f.getlength(s),222),s,font=f,fill=INK)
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
W3='Wednesday, July 8, 2026'
page('p1',C1,3738,(0,.05,1,1),'Narvasa questions the witness, July 8.','Three names, no affidavits',W3,0,96)
page('p2',C2,4277,(0,.05,1,1),'The witness and defense counsel, July 8.','Other witnesses to follow',W3,60,122)
page('p3',C3,6070,(0,.05,1,1),'NBI agent John Mark Calilung, July 8.','Evidence called sufficient',W3,110,108)
page('p5',C5,10130,(0,.05,1,1),'Defense counsel Mark Vinluan, July 8.','The defense speaks','Thursday, July 9, 2026',150,128)
page('p6',C6,4224,(0,.05,1,1),'The rostrum, July 8.','Order in the court',W3,190,92)
