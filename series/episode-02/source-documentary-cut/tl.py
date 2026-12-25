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
add('shout',.15,bite=[(6215.6,6217.75),(7526.75,7530.4),(7644.35,7646.1)])
add('title',3.1)
add('open',.15,1);add('intro',.05,20);add('story',.15,bite=[(1495.5,1497.9),(1498.2,1504.15),(1515.2,1518.0)])
add('news1',.15,2);add('moves',.05,3);add('denied',.15,bite=[(2678.7,2682.7)])
add('speech',.2,bite=[(2351.4,2355.1),(2364.1,2368.45)])
add('video',.15,4);add('setup',.15,5)
add('wait',.15,bite=[(6214.4,6220.0),(6222.6,6223.7)]);add('done',.15,bite=[(7526.75,7530.4)])
add('nation',.2,bite=[(7618.0,7622.9),(7632.9,7634.35),(7644.35,7646.1)])
add('pauses',.1,bite=[(7950.8,7958.5)]);add('tone',.15,bite=[(7999.1,8000.8),(8004.55,8007.05),(8012.85,8017.7),(8024.75,8028.2)])
add('tally',.15,6);add('job',.2,7);add('who',.1,8);add('who2',.4,9,.15)
add('eight',.05,21);add('robe',.15,bite=[(10950.9,10954.9),(10955.6,10962.1)])
add('pia',.15,bite=[(11187.9,11190.1),(11254.9,11260.35),(11315.0,11321.2)]);add('remedy',.2,22)
add('last',.05,23);add('final',.3,bite=[(15854.3,15861.6)])
add('leave',.3,24,.3);add('adj',.6,bite=[(15946.4,15948.7),(15950.1,15952.2)]);add('cards',4.8)
TOTAL=round(t,4);ST={n:(a,d) for n,a,d in SC}
if __name__=='__main__':
    print(' | '.join(f'{n} {round(s*30)}' for n,s,d in SC),TOTAL)
