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
add('flash',2.3);add('black',.4);add('title',4.1)
add('open',.15,1);add('absent',.2,2);add('news1',.2,3)
add('first',.1,4);add('biteA',.1,bite=(559.75,561.9));add('biteB',.1,bite=(1844.25,1848.95))
add('notquick',.45,5,.35);add('biteC',.05,bite=(2662.55,2667.55));add('later',.25,6);add('tally',.2,7)
add('biteD',.1,bite=(4845.0,4848.5));add('sixteen',.45,8);add('charges',.25,9)
add('pros',.05,10,.08);add('biteE',.15,bite=(7292.65,7297.1))
add('defn',.05,11,.08);add('biteF',.15,bite=(8749.55,8753.9))
add('news2',.75,14,.2);add('score',.25,12);add('next',0,13)
s=SC[-1];SC[-1]=(s[0],s[1],round(TOTAL-s[1],4))
ST={n:(a,d) for n,a,d in SC}
if __name__=='__main__':
    for x in SC:print(x)
