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
add('shout',.15,bite=[(2662.55,2664.15),(2914.6,2916.1),(2999.1,3001.0)])
add('title',3.1)
add('open',.15,1);add('absent',.1,2);add('news1',.1,3);add('first',.05,4)
add('poo',.1,bite=[(559.75,561.9)]);add('notquick',.3,5,.3)
add('higher',.1,bite=[(1844.25,1848.95)]);add('pang',.15,bite=[(2028.5,2031.3),(2064.35,2070.6)])
add('schools',.05,20);add('ateneo',.05,bite=[(2091.0,2094.0),(2102.6,2107.4)]);add('volley',.35,bite=[(2141.2,2146.45)])
add('vote',.1,bite=[(2599.7,2603.95),(2604.5,2607.8),(2608.5,2612.35)]);add('object',.1,bite=[(2662.55,2667.55)])
add('later',.15,6);add('tally',.2,7)
add('explain',.05,21);add('blurt',.2,bite=[(2912.1,2916.1)])
add('steps',.05,22);add('strike',.2,bite=[(2998.0,3004.1),(3004.4,3010.4),(3017.2,3019.9),(3023.0,3029.4)])
add('seek',.15,bite=[(4845.0,4848.5)]);add('sixteen',.15,8);add('charges',.2,9)
add('pros',.15,bite=[(7292.65,7297.1),(7456.6,7461.6)]);add('defn',.2,bite=[(8750.3,8753.7),(8757.8,8761.35)])
add('box',.05,23);add('bir',.15,bite=[(11409.9,11413.4),(11416.2,11417.2),(11425.3,11428.7)])
add('leave',.3,24,.3);add('adj',.6,bite=[(11543.8,11545.5),(11546.7,11548.4)]);add('cards',5.2)
TOTAL=round(t,4);ST={n:(a,d) for n,a,d in SC}
if __name__=='__main__':
    print(' | '.join(f'{n} {round(s*30)}' for n,s,d in SC),TOTAL)
