import wave,contextlib
FPS=30
def vl(i):
    with contextlib.closing(wave.open(f'vo_us/{i}.wav')) as w:return w.getnframes()/w.getframerate()
SC=[];VO=[];BITE=[];t=0.
def add(name,dur,vo=None,lead=.12,bite=None):
    """scene = optional narration OR a list of real-audio cuts [(src0,src1),...], then dur seconds of air"""
    global t
    if vo:VO.append((t+lead,vo));dur+=lead+vl(vo)
    CUTS[name]=[];u=0.
    for a,b in bite or []:b=a+round((b-a)*FPS)/FPS;BITE.append((t+u,a,b-a));CUTS[name].append((u,a,b-a));u+=b-a
    dur=round((dur+u)*FPS)/FPS;SC.append((name,round(t,4),dur));t+=dur
CUTS={}
add('fiasco',0,bite=[(875.45,878.75),(879.9,883.1)])
add('shout',.1,bite=[(1479.1,1480.15),(3905.35,3906.0),(6014.5,6015.56),(6019.5,6020.55)])
add('title',3.1)
add('open',.15,1);add('train',.1,2);add('whop',.05,bite=[(5375.7,5377.5)])
add('improper',.05,bite=[(1479.1,1484.75)]);add('patient',.15,bite=[(3031.3,3033.0),(3036.35,3037.9)])
add('three',.1,3);add('appear',.1,bite=[(3619.95,3624.2),(3625.6,3626.75)]);add('really',.05,bite=[(3735.0,3741.2)])
add('news1',.15,4);add('latin',.15,5)
add('motu',.2,bite=[(3871.8,3873.8),(3876.9,3880.3),(3890.3,3892.5),(3896.95,3899.6),(3900.8,3905.95)])
add('logic',.05,13);add('happened',.1,bite=[(4219.05,4220.9),(4222.1,4224.75)])
add('news2',.1,6);add('lopez',.1,7);add('didyou',.1,bite=[(5024.9,5026.1),(5027.6,5029.6)])
add('done',.1,8);add('clash',.15,bite=[(5971.0,5974.2),(5986.9,5995.1),(5997.4,5999.0),(6007.1,6020.55)])
add('cond',.05,10);add('absol',.15,bite=[(8905.6,8907.1)])
add('vin',.15,bite=[(10128.85,10132.75),(10273.1,10277.2)])
add('aquino',.1,bite=[(10354.1,10359.95),(10400.1,10403.7)])
add('leave',.3,12,.35);add('adj',.5,bite=[(10909.3,10910.1),(10914.95,10916.3)]);add('cards',5.2)
TOTAL=round(t,4);ST={n:(a,d) for n,a,d in SC}
if __name__=='__main__':
    for x in SC:print(x)
    print(TOTAL)
