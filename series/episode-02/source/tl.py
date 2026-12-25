import wave,contextlib
FPS=30;TOTAL=90.0
def vl(i):
    with contextlib.closing(wave.open(f'vo_us/{i}.wav')) as w:return w.getnframes()/w.getframerate()
SC=[];VO=[];BITE=[];t=0.
def add(name,dur,vo=None,lead=.12,bite=None):
    global t
    if vo:VO.append((t+lead,vo));dur=dur+lead+vl(vo)
    if bite:BITE.append((t,bite[0],bite[1]-bite[0]));dur=dur+bite[1]-bite[0]
    dur=round(dur*FPS)/FPS;SC.append((name,round(t,4),dur));t+=dur
add('flash',2.2);add('black',.4);add('title',3.8)
add('open',.15,1);add('news1',.2,2);add('moves',.1,3);add('biteA',.05,bite=(2678.9,2682.7));add('slam',.7)
add('video',.2,4);add('setup',.25,5);add('biteB',.05,bite=(7526.85,7530.35));add('biteC',.1,bite=(7950.8,7958.5))
add('biteT',.0,bite=(7999.1,8000.8));add('biteU',.05,bite=(8004.55,8007.05));add('biteD',.05,bite=(8012.85,8017.7));add('biteE',.1,bite=(8024.75,8028.2))
add('tally',.2,6);add('job',.25,7);add('who',.15,8);add('who2',.75,9,.2);add('score',.25,10);add('next',0,11)
s=SC[-1];SC[-1]=(s[0],s[1],round(TOTAL-s[1],4))
ST={n:(a,d) for n,a,d in SC}
if __name__=='__main__':
    for x in SC:print(x)
